#!/usr/bin/env python3
"""Extract eight country-level annual lifecycle intensities from Ember's wide release."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

COUNTRIES = ['Finland', 'France', 'Germany', 'Ireland', 'Netherlands', 'Poland', 'Spain', 'Sweden']
URL = 'https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--year', required=True, type=int)
    p.add_argument('--retrieved', required=True)
    p.add_argument('--output-dir', type=Path, default=Path('data/public'))
    a = p.parse_args()
    with a.source.open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['Area'] in COUNTRIES
                and r['Year'] == str(a.year) and r['Electricity source'] == 'Total generation']
    if len(rows) != 8 or {r['Area'] for r in rows} != set(COUNTRIES):
        raise SystemExit('Expected exactly one total-generation observation for each of the eight countries')
    rows.sort(key=lambda r: r['Area'])
    for r in rows:
        value = float(r['Emissions intensity (gCO2e/kWh)'])
        if not math.isfinite(value) or value < 0:
            raise SystemExit('Missing or invalid emissions intensity')
    a.output_dir.mkdir(parents=True, exist_ok=True)
    output = a.output_dir / f'carbon_{a.year}.csv'
    raw = a.output_dir / f'carbon_{a.year}_source_rows.csv'
    if output.exists() or raw.exists():
        raise SystemExit('Refusing to overwrite an existing data extraction')
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['country','year','value','unit','source','source_url','retrieved'])
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(country=r['Area'], year=a.year, value=r['Emissions intensity (gCO2e/kWh)'],
                                 unit='gCO2e/kWh', source='Ember yearly electricity data',
                                 source_url=URL, retrieved=a.retrieved))
    with raw.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    meta = dict(year=a.year, source_url=URL, retrieved=a.retrieved,
                download_sha256=hashlib.sha256(a.source.read_bytes()).hexdigest(),
                selection="Year == requested year; Electricity source == 'Total generation'; eight named countries",
                value_column='Emissions intensity (gCO2e/kWh)', unit='gCO2e/kWh',
                extracted_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                source_rows_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),
                transformation='Select and reformat without rounding; divide by 1000 in the model; 1 kWh facility electricity per service unit',
                boundary='Lifecycle electricity-generation intensity, not site-level Scope 2',
                attribution='Ember, Yearly Electricity Data, CC BY 4.0',
                license_url='https://creativecommons.org/licenses/by/4.0/')
    (a.output_dir/f'carbon_{a.year}_provenance.json').write_text(json.dumps(meta, indent=2)+'\n')
    print(json.dumps(meta, indent=2))


if __name__ == '__main__':
    main()
