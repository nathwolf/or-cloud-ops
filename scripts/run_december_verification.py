#!/usr/bin/env python3
"""Run both December experiments into a new folder, preserving source and environment metadata."""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--solver-tolerance', type=float, default=None)
    parser.add_argument('--integrality-tolerance', type=float, default=1e-9)
    parser.add_argument('--license-kind', choices=['academic-wls', 'other'], default='other',
                        help='Descriptive provenance only; licence credentials are read by Gurobi normally')
    args = parser.parse_args()
    for name in ('solver_tolerance', 'integrality_tolerance'):
        value = getattr(args, name)
        if value is not None and not 1e-9 <= value <= 1e-2:
            parser.error(f'--{name.replace("_", "-")} must be between 1e-9 and 1e-2')
    out = args.output_dir.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error('output directory is not empty; choose a new folder')
    out.mkdir(parents=True, exist_ok=True)
    import gurobipy as gp
    import pandas as pd
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag', 0)
        env.start()
    sources = list((ROOT/'src').rglob('*.py')) + [ROOT/'scripts'/name for name in (
        'process_comparison.py', 'check_experiment_controls.py', 'run_december_verification.py')]
    meta = {
        'python': sys.version.split()[0], 'platform': platform.platform(),
        'gurobi': '.'.join(map(str, gp.gurobi.version())), 'pandas': pd.__version__,
        'license': args.license_kind, 'license_initialization_verified': True,
        'started_at_utc': now(), 'success': False,
        'process_solver_tolerance': args.solver_tolerance,
        'process_integrality_tolerance': args.integrality_tolerance,
        'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(sources)},
        'exit_codes': {},
    }
    metadata = out/'run_metadata.json'
    metadata.write_text(json.dumps(meta, indent=2)+'\n')
    commands = {
        'process_comparison': [sys.executable, 'scripts/process_comparison.py', '.',
                               'artifacts/commitment_review_2026_09_21', str(out/'process_comparison'),
                               '--integrality-tolerance', str(args.integrality_tolerance)],
        'experiment_controls': [sys.executable, 'scripts/check_experiment_controls.py',
                                '--output-dir', str(out/'experiment_controls')],
    }
    if args.solver_tolerance is not None:
        commands['process_comparison'].extend(['--solver-tolerance', str(args.solver_tolerance)])
    try:
        for name, command in commands.items():
            print(f'Running {name}; log: {out/(name+".log")}', flush=True)
            with (out/(name+'.log')).open('w') as stream:
                result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
            meta['exit_codes'][name] = result.returncode
            print(f'{name}: exit {result.returncode}', flush=True)
            if result.returncode:
                raise SystemExit(result.returncode)
        meta['success'] = True
    finally:
        meta['finished_at_utc'] = now()
        metadata.write_text(json.dumps(meta, indent=2)+'\n')


if __name__ == '__main__':
    main()
