#!/usr/bin/env python3
"""Run the complete experiment suite for an explicit carbon input into a new folder."""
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
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--carbon-data', required=True, type=Path)
    p.add_argument('--output-dir', required=True, type=Path)
    a = p.parse_args()
    carbon = a.carbon_data if a.carbon_data.is_absolute() else ROOT/a.carbon_data
    out = a.output_dir.resolve()
    if out.exists() and any(out.iterdir()):
        p.error('Choose an empty output folder; previous runs are never overwritten')
    if not carbon.is_file():
        p.error(f'Missing carbon data: {carbon}')
    out.mkdir(parents=True, exist_ok=True)
    import gurobipy as gp
    with gp.Env(empty=True) as env:
        env.setParam('OutputFlag', 0); env.start()
    scripts = ['run_carbon_update.py','run_all.py','run_hierarchical_experiments.py',
               'run_revision_audit.py','verify_revision.py','run_commitment_review.py',
               'run_handoff_diagnostics.py','check_experiment_controls.py','process_comparison.py']
    sources = list((ROOT/'src').rglob('*.py'))+[ROOT/'scripts'/name for name in scripts]
    meta = dict(started_at_utc=now(), success=False, python=sys.version.split()[0],
                platform=platform.platform(), gurobi='.'.join(map(str,gp.gurobi.version())),
                carbon_data=carbon.name, carbon_data_sha256=hashlib.sha256(carbon.read_bytes()).hexdigest(),
                source_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(sources)},
                exit_codes={})
    metadata = out/'run_metadata.json'
    metadata.write_text(json.dumps(meta,indent=2)+'\n')
    commands = {
        'main': ['scripts/run_all.py','--carbon-data',str(carbon),'--output-dir',str(out/'main'),'--skip-export'],
        'experiment_controls': ['scripts/check_experiment_controls.py','--reference-dir',str(out/'main/commitment_review/seed_11'),'--output-dir',str(out/'experiment_controls')],
        'process_comparison': ['scripts/process_comparison.py','.',str(out/'main/commitment_review'),str(out/'process_comparison'),'--integrality-tolerance','1e-9'],
    }
    try:
        for name,command in commands.items():
            print(f'Running {name}; log: {out/(name+".log")}',flush=True)
            with (out/(name+'.log')).open('w') as stream:
                r = subprocess.run([sys.executable,*command],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            meta['exit_codes'][name] = r.returncode
            print(f'{name}: exit {r.returncode}',flush=True)
            if r.returncode:
                raise SystemExit(r.returncode)
        meta['success'] = True
    finally:
        meta['finished_at_utc'] = now()
        metadata.write_text(json.dumps(meta,indent=2)+'\n')


if __name__ == '__main__':
    main()
