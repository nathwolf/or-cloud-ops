#!/usr/bin/env python3
"""Compare complete local/OVH carbon-update runs, including every scientific CSV."""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from verify_december_experiments import compare
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.models.hierarchical import instance_from_dict,solution_from_dict
from src.contract_audit import residuals
from src.analysis_hierarchical import economic_cost,solution_kpi_row

TABLES = {
 'main/accounting_experiments.csv': (['label'],8),
 'main/allocation_by_site_workload.csv': (['label','site','workload'],20),
 'main/binding_constraints.csv': (['label','constraint','period'],27),
 'main/cap_sweep.csv': (['label'],6),
 'main/commitment_review/commitment_review.csv': (['seed','case'],50),
 'main/compact_sensitivity.csv': (['sensitivity'],8),
 'main/data_construction.csv': (['parameter_group'],9),
 'main/eligibility_experiments.csv': (['label'],4),
 'main/handoff_audit.csv': (['experiment'],7),
 'main/handoff_diagnostics/diagnostics.csv': (['case'],5),
 'main/instance_summary.csv': (['component'],8),
 'main/kpi_summary.csv': (['label'],6),
 'main/planning_regime_comparison.csv': (['regime'],4),
 'main/seed_sensitivity.csv': (['seed'],10),
 'main/shadow_prices.csv': (['label','experiment','alpha','constraint','period','from_alpha','to_alpha'],27),
 'main/site_selection.csv': (['label','site'],48),
 'main/stress_tests.csv': (['plan','demand_multiplier'],8),
 'main/supplement/price_cap_equivalence.csv': (['alpha'],6),
 'main/supplement/price_sweep.csv': (['label'],49),
 'main/supplement/water_experiments.csv': (['label'],4),
 'main/verification.csv': (['solution'],75),
 'process_comparison/process_comparison.csv': (['family','instance','target','process'],600),
 'experiment_controls/experiment_controls.csv': (['targets','case'],40),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_difference(a,b):
    if isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(), 'input structure differs'
        return max((input_difference(a[k],b[k]) for k in a),default=0)
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b), 'input sequence differs'
        return max((input_difference(x,y) for x,y in zip(a,b)),default=0)
    if isinstance(a,(int,float)) and not isinstance(a,bool):
        assert isinstance(b,(int,float))
        return abs(a-b)
    assert a==b, 'categorical input differs'
    return 0


def verify(root, require_complete=True):
    comparisons = {}
    environments = {}
    if require_complete:
        environments = {name:json.loads((root/name/'run_metadata.json').read_text()) for name in ['local','ovh']}
        assert all(m['success'] for m in environments.values()), 'unfinished run'
        for field in ['source_sha256','carbon_data_sha256']:
            assert environments['local'][field]==environments['ovh'][field], field
    for name,(keys,count) in TABLES.items():
        if not require_complete and not name.startswith('main/'):
            continue
        comparisons[name] = compare(root/'local'/name,root/'ovh'/name,keys,count,1e-8)
    # Annual factors can leave seasonal allocation nonunique. Verify the saved
    # optima, rather than calling their unconstrained secondary impacts identical.
    annual = {}
    solutions = {}
    for platform_name in ['local','ovh']:
        main=root/platform_name/'main'
        inst=instance_from_dict(json.loads((main/'instance.json').read_text()))
        sol=solution_from_dict(json.loads((main/'solutions/accounting_location_annual_cap.json').read_text()),inst)
        res=residuals(inst,sol)
        assert sol.status==2 and sol.params['mip_gap']<1e-8
        assert all(v<1e-5 for k,v in res.items() if k.endswith(('error','excess')))
        assert sol.expected_co2<=sol.params['gamma_co2']+1e-8
        assert abs(economic_cost(sol)-sol.obj)<1e-8
        annual[platform_name]=dict(economic_cost=economic_cost(sol),objective_bound=sol.params['objective_bound'],
                                  expected_water=sol.expected_water,own_boundary_carbon=sol.expected_co2,
                                  common_boundary_carbon=sum(inst.prob[w]*inst.e_location[i,t,w]*v for (i,r,t,k,w),v in sol.y.items()),
                                  residuals=res)
        annual[platform_name]['water_intensity']=solution_kpi_row(inst,'annual',sol)['water_intensity']
        with (main/'accounting_experiments.csv').open(newline='') as stream:
            recorded=next(r for r in csv.DictReader(stream) if r['label']=='location_annual cap 85%')
        for field in ['common_boundary_carbon','expected_water','water_intensity']:
            assert abs(float(recorded[field])-annual[platform_name][field])<1e-8, ('unverified secondary impact',platform_name,field)
        with (main/'compact_sensitivity.csv').open(newline='') as stream:
            recorded=next(r for r in csv.DictReader(stream) if r['sensitivity']=='Accounting: location_annual')
        assert abs(float(recorded['expected_water'])-sol.expected_water)<1e-8
        solutions[platform_name]=sol
    left,right=solutions['local'],solutions['ovh']
    same_optimum=(abs(economic_cost(left)-economic_cost(right))<1e-8 and
                  all(abs(getattr(left,field)[k]-getattr(right,field)[k])<1e-8
                      for field in ['x','capacity','g'] for k in getattr(left,field)))
    allowed={
        'main/accounting_experiments.csv': {('location_annual cap 85%',column) for column in ['common_boundary_carbon','expected_water','water_intensity']},
        'main/compact_sensitivity.csv': {('Accounting: location_annual','expected_water')},
    }
    for name,result in comparisons.items():
        result['raw_values_equal_within_tolerance']=result['passed']
        if not result['passed'] and name in allowed:
            differences=result['mismatch_examples']
            accepted=(same_optimum and len(differences)==result['mismatch_count'] and
                      all((d['key'][0],d['column']) in allowed[name] for d in differences))
            result['verified_alternative_optimum']=accepted
            result['passed']=accepted
    instances = ['main/instance.json']+[f'main/commitment_review/seed_{s}/instance.json' for s in range(11,21)]
    equal = all(sha(root/'local'/name)==sha(root/'ovh'/name) for name in instances)
    input_differences={name:input_difference(json.loads((root/'local'/name).read_text()),json.loads((root/'ovh'/name).read_text())) for name in instances}
    inputs_verified=max(input_differences.values())<1e-12
    report = dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),
                  passed=inputs_verified and all(c['passed'] for c in comparisons.values()),
                  complete=require_complete, absolute_tolerance=1e-8,relative_tolerance=0,
                  input_instances_identical=equal,environments=environments,comparisons=comparisons,
                  inputs_verified=inputs_verified,input_absolute_tolerance=1e-12,input_max_absolute_differences=input_differences,
                  annual_factor_alternative_optima=dict(same_primary_optimum_and_infrastructure=same_optimum,solutions=annual,
                    note='Secondary water use and seasonal carbon re-evaluation are not unique under the annual-factor cost objective. OVH is the reported representative; the local value is retained explicitly.'),
                  csv_sha256={platform:{name:sha(root/platform/name) for name in comparisons} for platform in ['local','ovh']},
                  verification_script_sha256=sha(Path(__file__)))
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run_dir',type=Path);p.add_argument('--main-only',action='store_true');a=p.parse_args()
    report=verify(a.run_dir,not a.main_only)
    output=a.run_dir/('main_verification.json' if a.main_only else 'cross_platform_verification.json')
    output.write_text(json.dumps(report,indent=2)+'\n')
    for name,result in report['comparisons'].items():
        print(f'{name}: {"PASS" if result["passed"] else "FAIL"}; {result["mismatch_count"]} mismatches')
        if not result['passed']:print(json.dumps(result['mismatch_examples'],indent=2))
    if not report['passed']:raise SystemExit(1)
