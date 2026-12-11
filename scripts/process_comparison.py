#!/usr/bin/env python3
"""Compare planning processes for meeting environmental targets.

For each instance and target set, the reference is the cost-only plan P0
(sites x, capacity K, links g). Four processes are compared:

  sequential   P0 is approved; operations reallocates within it (status quo).
  redundancy   Cost-only planning with a generic slack rule, then the same
               operational check: >=2 activated links per region and workload
               (where eligible) and total capacity >= (1+h) x peak demand.
  contract     P0 is checked before approval. If infeasible, minimum excesses
               are returned and the owner reopens commitments by function:
               round 1 links (distribution) or capacity (production) alone,
               round 2 both, round 3 also sites (procurement). The first round
               with a feasible scope is approved (cheapest scope in that round).
  joint        Infrastructure and allocation planned together with the targets.

Targets are relative to each instance's P0: carbon -15% (expected), water
-10% in every season (expected), or both. All solves: one thread, zero MIP gap.
Every feasible solution is checked independently (demand, capacity, links,
impacts, fixed commitments and targets) before it is recorded.

Usage: python process_comparison.py <code_dir> <calibrated_instance_dir> <out_dir>
"""
import argparse
import csv
import json
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('code_dir', type=Path)
parser.add_argument('calibrated_instance_dir', type=Path)
parser.add_argument('out_dir', type=Path)
parser.add_argument('--solver-tolerance', type=float, default=None,
                    help='Set feasibility, integrality and optimality tolerances; also set absolute MIP gap to zero')
parser.add_argument('--integrality-tolerance', type=float, default=None,
                    help='Set only the integer feasibility tolerance, preserving continuous-solver settings')
args = parser.parse_args()
if args.solver_tolerance is not None and not 1e-9 <= args.solver_tolerance <= 1e-2:
    parser.error('--solver-tolerance must be between 1e-9 and 1e-2')
if args.integrality_tolerance is not None and not 1e-9 <= args.integrality_tolerance <= 1e-2:
    parser.error('--integrality-tolerance must be between 1e-9 and 1e-2')
CODE, CAL_DIR, OUT = args.code_dir, args.calibrated_instance_dir, args.out_dir
SOLVER_PARAMETERS = {'Threads': 1, 'MIPGap': 0.0}
if args.solver_tolerance is not None:
    SOLVER_PARAMETERS.update(FeasibilityTol=args.solver_tolerance,
                             OptimalityTol=args.solver_tolerance,
                             IntFeasTol=args.solver_tolerance, MIPGapAbs=0.0)
if args.integrality_tolerance is not None:
    SOLVER_PARAMETERS['IntFeasTol'] = args.integrality_tolerance
sys.path.insert(0, str(CODE))
import gurobipy as gp  # noqa: E402
from gurobipy import GRB  # noqa: E402
from src.models.hierarchical import (  # noqa: E402
    build_hierarchical_model, solve_and_extract, instance_from_dict,
    make_synthetic_hierarchical_instance, water_factor, emission_factor)
from src.analysis_hierarchical import economic_cost  # noqa: E402
from src.contract_audit import residuals  # noqa: E402

MODE = 'location_time'
TOL = 1e-5
TARGETS = {'carbon': (0.15, None), 'water': (None, 0.10), 'both': (0.15, 0.10)}
SCOPES = {  # decisions reopened in addition to allocation
    'links': ('g',), 'capacity': ('K',), 'capacity+links': ('K', 'g'), 'all': ('x', 'K', 'g')}
LADDER = [['links', 'capacity'], ['capacity+links'], ['all']]
FUNCTION = {'g': 'distribution', 'K': 'production', 'x': 'procurement'}


def build(inst, cc=None, wc=None):
    result = build_hierarchical_model(inst, accounting_mode=MODE, gamma_co2=cc, gamma_w_by_period=wc)
    for name, value in SOLVER_PARAMETERS.items():
        result[0].setParam(name, value)
    return result


def fix(inst, x, cap, g, plan, reopened):
    if 'x' not in reopened:
        for i in inst.I:
            x[i].LB = x[i].UB = round(plan.x[i])
    if 'K' not in reopened:
        for i in inst.I:
            cap[i].LB = cap[i].UB = plan.capacity[i]
    if 'g' not in reopened:
        for k in g:
            g[k].LB = g[k].UB = round(plan.g[k])


def add_redundancy(m, inst, x, cap, g, headroom):
    for r in inst.R:
        for k in inst.K:
            cand = [i for i in inst.I if inst.eligible.get((i, r, k), False)]
            if len(cand) >= 2:
                m.addConstr(gp.quicksum(g[i, r, k] for i in cand) >= 2)
    peak = max(sum(inst.demand[r, t, k, w] for r in inst.R for k in inst.K)
               for t in inst.T for w in inst.Omega)
    m.addConstr(gp.quicksum(cap[i] for i in inst.I) >= (1 + headroom) * peak)


def solve(inst, cc=None, wc=None, plan=None, reopened=('x', 'K', 'g'), headroom=None):
    m, x, cap, g, y, _ = build(inst, cc, wc)
    if plan is not None:
        fix(inst, x, cap, g, plan, reopened)
    if headroom is not None:
        add_redundancy(m, inst, x, cap, g, headroom)
    sol = solve_and_extract(inst, m, x, cap, g, y, accounting_mode=MODE, mip_gap=0.0)
    m.dispose()
    if sol.status not in (GRB.OPTIMAL, GRB.INFEASIBLE):
        raise RuntimeError(f'unexpected status {sol.status}')
    if sol.status == GRB.OPTIMAL:
        check(inst, sol, cc, wc, plan, reopened)
    return sol


def check(inst, sol, cc, wc, plan, reopened):
    res = residuals(inst, sol)
    bad = {k: v for k, v in res.items() if k not in ('status', 'has_solution') and v > TOL}
    assert not bad, bad
    if cc is not None:
        assert sol.expected_co2 <= cc + TOL
    if wc is not None:
        assert all(sol.period_water[t] <= wc[t] + TOL for t in inst.T)
    if plan is not None:
        if 'x' not in reopened:
            assert all(abs(sol.x[i] - plan.x[i]) < TOL for i in inst.I)
        if 'K' not in reopened:
            assert all(abs(sol.capacity[i] - plan.capacity[i]) < TOL for i in inst.I)
        if 'g' not in reopened:
            assert all(abs(sol.g[k] - plan.g[k]) < TOL for k in sol.g)


def min_excess(inst, plan, cc, wc):
    """Minimum sum of relative target excesses with all commitments of plan fixed."""
    m, x, cap, g, y, cons = build(inst)
    fix(inst, x, cap, g, plan, ())
    flows = inst.active_flows()
    dc = m.addVar(lb=0.0)
    terms = [dc] if cc is not None else []
    if cc is not None:
        m.addConstr(cons['expressions']['expected_co2'] <= cc * (1 + dc))
    if wc is not None:
        for t in inst.T:
            dw = m.addVar(lb=0.0)
            terms.append(dw)
            expr = gp.quicksum(inst.prob[w] * water_factor(inst, i, tt, w) * y[i, r, tt, k, w]
                               for (i, r, tt, k, w) in flows if tt == t)
            m.addConstr(expr <= wc[t] * (1 + dw))
    m.setObjective(gp.quicksum(terms), GRB.MINIMIZE)
    m.Params.MIPGap = 0.0
    m.optimize()
    assert m.Status == GRB.OPTIMAL
    val = m.ObjVal
    m.dispose()
    return val


def changes(inst, plan, sol):
    links = sum(abs(round(sol.g[k]) - round(plan.g[k])) for k in sol.g)
    moved = sum(abs(sol.capacity[i] - plan.capacity[i]) for i in inst.I)
    sites = sum(abs(round(sol.x[i]) - round(plan.x[i])) for i in inst.I)
    return links, moved / sum(plan.capacity.values()), sites


def link_redundancy(inst, plan):
    """Share of region-workload pairs served by a single activated link."""
    pairs = [(r, k) for r in inst.R for k in inst.K]
    single = sum(1 for r, k in pairs
                 if sum(round(plan.g.get((i, r, k), 0)) for i in inst.I) == 1)
    return single / len(pairs)


def instances():
    for d in sorted(CAL_DIR.glob('seed_*')):
        yield 'calibrated', d.name, instance_from_dict(json.loads((d / 'instance.json').read_text()))
    for s in range(1, 31):
        yield 'generated', f'gen_{s:02d}', make_synthetic_hierarchical_instance(seed=s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gp.setParam('OutputFlag', 0)
    rows = []
    for family, name, inst in instances():
        p0 = solve(inst)
        c0 = economic_cost(p0)
        single = link_redundancy(inst, p0)
        for tname, (cr, wr) in TARGETS.items():
            cc = None if cr is None else (1 - cr) * p0.expected_co2
            wc = None if wr is None else {t: (1 - wr) * v for t, v in p0.period_water.items()}
            base = dict(family=family, instance=name, target=tname, single_link_share=single)
            joint = solve(inst, cc, wc)
            if joint.status != GRB.OPTIMAL:
                rows.append(dict(base, process='joint', feasible=False))
                continue
            cj = economic_cost(joint)

            def row(process, sol, plan_cost, **extra):
                feasible = sol is not None and sol.status == GRB.OPTIMAL
                r = dict(base, process=process, feasible=feasible, **extra)
                if feasible:
                    lk, mv, st = changes(inst, p0, sol)
                    r.update(cost_vs_joint_pct=100 * (economic_cost(sol) / cj - 1),
                             cost_vs_p0_pct=100 * (economic_cost(sol) / c0 - 1),
                             links_changed=lk, capacity_moved_share=mv, sites_changed=st)
                elif plan_cost is not None:
                    r.update(cost_vs_joint_pct=100 * (plan_cost / cj - 1),
                             cost_vs_p0_pct=100 * (plan_cost / c0 - 1))
                return r

            # sequential (status quo): P0 frozen
            frozen = solve(inst, cc, wc, plan=p0, reopened=())
            ex = None if frozen.status == GRB.OPTIMAL else min_excess(inst, p0, cc, wc)
            rows.append(row('sequential', frozen, c0, min_excess=ex))
            # redundancy rules: plan with slack, then frozen operational check
            for h in (0.0, 0.10):
                ph = solve(inst, headroom=h)
                fh = solve(inst, cc, wc, plan=ph, reopened=())
                exh = None if fh.status == GRB.OPTIMAL else min_excess(inst, ph, cc, wc)
                rows.append(row(f'redundancy_h{int(100*h)}', fh, economic_cost(ph), min_excess=exh))
            # contract protocol with escalation by planning function
            chosen, rounds = None, 0
            for rnd, scopes in enumerate(LADDER, start=1):
                rounds = rnd
                feas = []
                for sc in scopes:
                    s = solve(inst, cc, wc, plan=p0, reopened=SCOPES[sc])
                    if s.status == GRB.OPTIMAL:
                        feas.append((economic_cost(s), sc, s))
                if feas:
                    chosen = min(feas, key=lambda z: z[0])
                    break
            funcs = sorted({FUNCTION[v] for v in SCOPES[chosen[1]]}) if chosen else []
            rows.append(row('contract', chosen[2] if chosen else None, None, scope=chosen[1] if chosen else None,
                            rounds=rounds, functions='+'.join(funcs), min_excess=ex))
            rows.append(row('joint', joint, None))
        print(name, flush=True)
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in (
        'family', 'instance', 'target', 'process', 'feasible'), k))
    with (OUT / 'process_comparison.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (OUT / 'environment.json').write_text(json.dumps(dict(
        gurobi='.'.join(map(str, gp.gurobi.version())), python=sys.version.split()[0],
        solves='one thread, MIPGap 0', tolerance=TOL,
        solver_parameters=SOLVER_PARAMETERS), indent=1))


if __name__ == '__main__':
    main()
