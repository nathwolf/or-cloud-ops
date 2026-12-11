# Quick start

From the repository root, using Python 3.12+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-revision.txt
python scripts/check_release.py
python scripts/verify_revision.py artifacts/ember2025_2026_12_11/main --carbon-data data/public/carbon_2025.csv
```

These checks read saved results without optimizing. The current manuscript uses the OVH Ember 2025 results. The historical 2024 archives remain available.

For the full current rerun, with a suitable active Gurobi license:

```sh
python scripts/run_carbon_update.py --carbon-data data/public/carbon_2025.csv --output-dir results/ember2025/local
```

The runner includes the main study, audit, commitment revisions, diagnostics, 40 controls and 600 process rows. Use a fresh output directory. See [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) for cross-platform comparison and figure/table export commands, including the documented annual-factor alternative optima.
