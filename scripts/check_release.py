#!/usr/bin/env python3
"""Verify release completeness, reference checksums and public input integrity."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from verify_december_experiments import SPECS, compare
from verify_carbon_update import verify as verify_carbon_update, TABLES

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'artifacts/revision_2026_09_21'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--carbon-data', type=Path, default=ROOT / 'data/public/carbon_2025.csv',
                        help='Public input to check (both historical and current bundles are always checked)')
    args = parser.parse_args()
    required = [
        'scripts/import_ember_carbon.py', 'scripts/run_carbon_update.py',
        'scripts/verify_carbon_update.py', 'data/public/carbon_2025.csv',
        'data/public/carbon_2025_source_rows.csv', 'data/public/carbon_2025_provenance.json',
        'artifacts/ember2025_2026_12_11/SHA256SUMS.json',
        'LICENSE', 'CITATION.cff', 'THIRD_PARTY_NOTICES.md', 'README.md',
        'requirements-revision.txt', 'data/public/README.md',
        'data/public/carbon_2024.csv', 'data/public/provenance.json',
        'src/models/hierarchical.py', 'src/contract_audit.py',
        'scripts/run_all.py', 'scripts/verify_revision.py',
        'scripts/export_revision.py', 'scripts/run_commitment_review.py',
        'scripts/run_handoff_diagnostics.py',
        'scripts/check_experiment_controls.py', 'scripts/process_comparison.py',
        'scripts/make_process_table.py', 'scripts/make_scope_table.py',
        'scripts/verify_december_experiments.py',
        'scripts/run_december_verification.py',
        'latex/fig/table_process_comparison.tex', 'latex/fig/table_revision_scope.tex',
        'artifacts/experiment_controls_2026_12_10/SHA256SUMS.json',
        'artifacts/process_comparison_2026_12_10/SHA256SUMS.json',
        'artifacts/experiment_controls_2026_12_10/cross_platform_verification.json',
        'artifacts/process_comparison_2026_12_10/cross_platform_verification.json',
        'artifacts/handoff_diagnostics_2026_09_21/SHA256SUMS.json',
        'artifacts/commitment_review_2026_09_21/SHA256SUMS.json', '.github/workflows/reproducibility.yml',
    ]
    for name in required:
        if not (ROOT / name).is_file():
            raise SystemExit(f'Missing release file: {name}')
    total = 0
    for manifest in sorted((ROOT / 'artifacts').glob('*/SHA256SUMS.json')):
        archive = manifest.parent
        expected = json.loads(manifest.read_text())
        actual = {
            str(p.relative_to(archive)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in archive.rglob('*')
            if p.is_file() and p != manifest
        }
        if actual != expected:
            changed = sorted(k for k in actual.keys() | expected.keys()
                             if actual.get(k) != expected.get(k))
            raise SystemExit(f'{archive.name} differs from its manifest: {changed}')
        total += len(actual)
    for experiment, (keys, count) in SPECS.items():
        archive = ROOT / f'artifacts/{experiment}_2026_12_10'
        report = json.loads((archive / 'cross_platform_verification.json').read_text())
        if not report.get('passed') or report.get('absolute_tolerance') != 1e-8:
            raise SystemExit(f'{experiment}: final cross-platform verification did not pass at 1e-8')
        paths = {'archive': archive / f'{experiment}.csv'}
        paths.update({name: archive / 'verification' / name / f'{experiment}.csv'
                      for name in ('local', 'ovh')})
        for name, path in paths.items():
            if hashlib.sha256(path.read_bytes()).hexdigest() != report['csv_sha256'][name]:
                raise SystemExit(f'{experiment}: {name} CSV does not match verification provenance')
        for a, b in [('archive', 'local'), ('archive', 'ovh'), ('local', 'ovh')]:
            if not compare(paths[a], paths[b], keys, count, 1e-8)['passed']:
                raise SystemExit(f'{experiment}: saved {a}/{b} comparison failed')
    source = ROOT / 'data/public/carbon_2024.csv'
    audit = json.loads((ARCHIVE / 'audit_manifest.json').read_text())
    if hashlib.sha256(source.read_bytes()).hexdigest() != audit['public_data_sha256']:
        raise SystemExit('Carbon input differs from the source used in the archived run')
    with source.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 8 or any(row['year'] != '2024' or row['unit'] != 'gCO2/kWh' for row in rows):
        raise SystemExit('Unexpected public input dimensions or units')
    current = ROOT / 'artifacts/ember2025_2026_12_11'
    current_source = ROOT / 'data/public/carbon_2025.csv'
    current_audit = json.loads((current / 'main/audit_manifest.json').read_text())
    if hashlib.sha256(current_source.read_bytes()).hexdigest() != current_audit['public_data_sha256']:
        raise SystemExit('2025 carbon input differs from the archived OVH run')
    with current_source.open(newline='') as stream:
        current_rows = list(csv.DictReader(stream))
    if len(current_rows) != 8 or any(r['year'] != '2025' or r['unit'] != 'gCO2e/kWh' for r in current_rows):
        raise SystemExit('Unexpected 2025 public input dimensions or units')
    provenance = json.loads((ROOT / 'data/public/carbon_2025_provenance.json').read_text())
    for key, filename in [('extracted_sha256', 'carbon_2025.csv'), ('source_rows_sha256', 'carbon_2025_source_rows.csv')]:
        if hashlib.sha256((ROOT / 'data/public' / filename).read_bytes()).hexdigest() != provenance[key]:
            raise SystemExit(f'2025 provenance mismatch: {filename}')
    requested_hash = hashlib.sha256(args.carbon_data.read_bytes()).hexdigest()
    if requested_hash not in {audit['public_data_sha256'], current_audit['public_data_sha256']}:
        raise SystemExit('--carbon-data does not match an archived calibration input')
    verification = json.loads(json.dumps(verify_carbon_update(current / 'verification')))
    recorded = json.loads((current / 'cross_platform_verification.json').read_text())
    if not verification['passed'] or not recorded['passed'] or not recorded['complete']:
        raise SystemExit('2025 cross-platform verification failed')
    for field in ['csv_sha256', 'comparisons', 'inputs_verified', 'input_max_absolute_differences',
                  'annual_factor_alternative_optima', 'environments']:
        if verification[field] != recorded[field]:
            raise SystemExit(f'2025 verification report differs: {field}')
    for name in TABLES:
        if (current / name).read_bytes() != (current / 'verification/ovh' / name).read_bytes():
            raise SystemExit(f'Published CSV differs from the OVH run: {name}')
    for name, digest in recorded['environments']['ovh']['source_sha256'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f'Experiment source differs from the 2025 run: {name}')
    if (ROOT / '.git').exists():
        tracked = subprocess.check_output(
            ['git', 'ls-files', '-z'], cwd=ROOT, text=True).split('\0')
        forbidden = {'editor_email.md', 'response_to_reviewers_draft.md',
                     'EJDP_revision_blueprint.md'}
        leaked = [p for p in tracked if Path(p).name in forbidden
                  or Path(p).suffix in {'.lic', '.pem', '.key'}
                  or Path(p).name.startswith('.env')]
        if leaked:
            raise SystemExit(f'Private/local files are tracked: {leaked}')
    print(f'PASS: {total} reference files, 16 source observations, '
          'cross-platform CSV comparisons, required release files and tracked-file exclusions')


if __name__ == '__main__':
    main()
