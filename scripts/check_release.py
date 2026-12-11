#!/usr/bin/env python3
"""Verify release completeness, reference checksums and public input integrity."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from verify_december_experiments import SPECS, compare

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'artifacts/revision_2026_09_21'


def main():
    required = [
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
            if p.is_file() and p.name != 'SHA256SUMS.json'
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
    print(f'PASS: {total} reference files, eight source observations, '
          'cross-platform CSV comparisons, required release files and tracked-file exclusions')


if __name__ == '__main__':
    main()
