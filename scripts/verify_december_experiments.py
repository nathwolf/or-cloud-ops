#!/usr/bin/env python3
"""Compare December reruns by case key, with absolute tolerance and no relative tolerance.

Usage: python scripts/verify_december_experiments.py results/verification_2026_12_11
The run directory must contain local/ and ovh/ with both experiment outputs and
run_metadata.json. Reports are written there; frozen artifacts are never changed.
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    'process_comparison': (['family', 'instance', 'target', 'process'], 600),
    'experiment_controls': (['targets', 'case'], 40),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path, keys, count):
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        columns = set(reader.fieldnames)
        rows = list(reader)
    indexed = {tuple(row[k] for k in keys): row for row in rows}
    if len(rows) != count or len(indexed) != count:
        raise ValueError(f'{path}: expected {count} unique rows, got {len(rows)}/{len(indexed)}')
    return columns, indexed


def compare(left, right, keys, count, tolerance):
    lc, lr = read_rows(left, keys, count)
    rc, rr = read_rows(right, keys, count)
    if lc != rc or lr.keys() != rr.keys():
        raise ValueError(f'Schema or case keys differ: {left} / {right}')
    maxima, mismatches = {}, []
    categorical_equal = True
    for key in sorted(lr):
        for column in sorted(lc - set(keys)):
            a, b = lr[key][column], rr[key][column]
            try:
                av, bv = float(a), float(b)
            except ValueError:
                if a != b:
                    categorical_equal = False
                    mismatches.append({'key': key, 'column': column, 'left': a, 'right': b})
                continue
            if not (math.isfinite(av) and math.isfinite(bv)):
                raise ValueError(f'Non-finite value at {key}, {column}')
            difference = abs(av - bv)
            maxima[column] = max(maxima.get(column, 0), difference)
            allowed = 0 if column in {'status', 'rounds', 'links_changed', 'sites_changed'} else tolerance
            if difference > allowed:
                mismatches.append({'key': key, 'column': column, 'left': a, 'right': b})
    return {
        'rows': count, 'passed': not mismatches,
        'statuses_and_feasibility_equal': all(
            lr[k].get('status') == rr[k].get('status') and
            lr[k].get('feasible') == rr[k].get('feasible') for k in lr),
        'categorical_fields_equal': categorical_equal,
        'max_absolute_differences': maxima,
        'mismatch_count': len(mismatches), 'mismatch_examples': mismatches[:20],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path)
    parser.add_argument('--tolerance', type=float, default=1e-8)
    args = parser.parse_args()
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        parser.error('tolerance must be finite and nonnegative')
    environments = {name: json.loads((args.run_dir/name/'run_metadata.json').read_text())
                    for name in ('local', 'ovh')}
    sources_equal = environments['local']['source_sha256'] == environments['ovh']['source_sha256']
    if not sources_equal or not all(env.get('success') for env in environments.values()):
        raise SystemExit('Both runs must finish successfully with identical experiment sources')
    passed = True
    for experiment, (keys, count) in SPECS.items():
        solver_environments = {
            name: json.loads((args.run_dir/name/experiment/'environment.json').read_text())
            for name in ('local', 'ovh')}
        if (solver_environments['local'].get('solver_parameters') !=
                solver_environments['ovh'].get('solver_parameters')):
            raise SystemExit(f'{experiment}: solver parameters differ between platforms')
        paths = {'archive': ROOT/f'artifacts/{experiment}_2026_12_10/{experiment}.csv'}
        paths.update({name: args.run_dir/name/experiment/f'{experiment}.csv'
                      for name in ('local', 'ovh')})
        comparisons = {f'{a}_vs_{b}': compare(paths[a], paths[b], keys, count, args.tolerance)
                       for a, b in itertools.combinations(paths, 2)}
        ok = all(c['passed'] for c in comparisons.values())
        report = {
            'verified_at_utc': datetime.now(timezone.utc).isoformat(),
            'experiment': experiment, 'passed': ok, 'rows': count,
            'cases': 120 if experiment == 'process_comparison' else count,
            'absolute_tolerance': args.tolerance, 'relative_tolerance': 0,
            'verification_script_sha256': sha256(Path(__file__)),
            'local_gurobi': environments['local']['gurobi'],
            'remote_gurobi': environments['ovh']['gurobi'],
            'source_hashes_equal': sources_equal, 'environments': environments,
            'solver_environments': solver_environments,
            'csv_sha256': {name: sha256(path) for name, path in paths.items()},
            'comparisons': comparisons,
            'notes': ('Process statuses are restricted to OPTIMAL/INFEASIBLE by the runner; '
                      'the CSV records feasibility. Its cost fields are percentage ratios. '
                      'Controls record solver statuses and absolute economic costs. '
                      'All recorded fields are compared; runtimes are excluded.'),
        }
        (args.run_dir/f'{experiment}_verification.json').write_text(json.dumps(report, indent=2)+'\n')
        print(f'{experiment}: {"PASS" if ok else "FAIL"} ({count} rows)')
        for name, comparison in comparisons.items():
            print(f'  {name}: {comparison["mismatch_count"]} mismatches; '
                  f'max differences {comparison["max_absolute_differences"]}')
        passed &= ok
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
