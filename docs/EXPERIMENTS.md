# Experiment guide

## Current manuscript: Ember 2025 rerun (11 December 2026)

The current results are in `artifacts/ember2025_2026_12_11/`. The `main/`, `experiment_controls/` and `process_comparison/` directories are the **OVH** results used in the paper. `verification/local/` and `verification/ovh/` retain both complete runs, including saved decisions and environment metadata. The earlier September and December archives use Ember 2024 and remain unchanged.

Eight 2025 total-generation lifecycle intensities were retrieved from Ember on 11 December 2026. The former long-format download now redirects users through a migration notice; the current wide-format release contains `Emissions intensity (gCO2e/kWh)`. The exact selected source rows, original-download SHA-256, attribution and extraction code are included. See `data/public/carbon_2025_provenance.json` and `data/public/README.md`.

| Country | 2025 gCO2e/kWh |
| --- | ---: |
| Finland | 58.752 |
| France | 41.224 |
| Germany | 334.117 |
| Ireland | 261.386 |
| Netherlands | 253.645 |
| Poland | 590.814 |
| Spain | 154.064 |
| Sweden | 35.579 |

### Verify saved evidence without optimizing

```sh
python scripts/check_release.py --carbon-data data/public/carbon_2025.csv
python scripts/verify_revision.py artifacts/ember2025_2026_12_11/main --carbon-data data/public/carbon_2025.csv
python scripts/run_commitment_review.py --verify-only --output-dir artifacts/ember2025_2026_12_11/main/commitment_review
python scripts/run_handoff_diagnostics.py --verify-only --reference-dir artifacts/ember2025_2026_12_11/main --output-dir artifacts/ember2025_2026_12_11/main/handoff_diagnostics
```

The release check verifies every archive checksum, both input years, the experimental source hashes, the OVH provenance of all published scientific CSVs, and recomputes the 23-table cross-platform comparison. The main residual check verifies 78 feasible saved solutions; recorded infeasibility is reproduced by the full solver runs, not proved by reading a status code.

### Repeat the full current study

Use an active suitable Gurobi license. The pinned requirements use Gurobi 12.0.3. OVH used Python 3.13.12 / Gurobi 13.0.2; the independent macOS run used Python 3.12.16 / Gurobi 12.0.3. Both runs completed the entire main pipeline, 40 target controls and all 600 process rows (120 cases). The runner refuses a nonempty output directory and records versions, input/source hashes, start/end timestamps and exit codes. It does not record license credentials.

```sh
python scripts/run_carbon_update.py --carbon-data data/public/carbon_2025.csv --output-dir results/ember2025/local
```

Run the same command with a separate output directory on the second machine, copy its output to `results/ember2025/ovh/`, then compare:

```sh
python scripts/verify_carbon_update.py results/ember2025
```

Every status and categorical process outcome matches. All numerical CSV fields agree at absolute tolerance `1e-8`, with four explicitly documented secondary-impact exceptions for the **annual-factor alternative optimum**. Both annual solutions have the same optimal cost (4603.810758), sites, capacity and links, but different equally optimal allocations: seasonal re-evaluation gives carbon 213.442648 on OVH and 213.466281 locally, and water 532.177529 versus 532.153677. Both exceed the 212.454486 carbon cap by about 0.5%. The verifier independently checks these saved optima and recalculates those fields; it does not call their impacts identical. The OVH representative is reported in the paper. Instance generation differs by less than `1e-12` from platform floating-point arithmetic; structural and categorical inputs match.

The process comparison uses `IntFeasTol=1e-9`, one thread and zero relative MIP gap, preserving the original continuous-solver tolerances. Full metadata and the alternative-optimum evidence are in `cross_platform_verification.json`.

### Export current figures and tables

With the LaTeX/rendering dependencies installed:

```sh
python scripts/export_revision.py --results-dir artifacts/ember2025_2026_12_11/main --commitment-dir artifacts/ember2025_2026_12_11/main/commitment_review --diagnostic-dir artifacts/ember2025_2026_12_11/main/handoff_diagnostics --output-dir results/ember2025_figures
python scripts/make_scope_table.py artifacts/ember2025_2026_12_11/experiment_controls/experiment_controls.csv artifacts/ember2025_2026_12_11/main/commitment_review/commitment_review.csv artifacts/ember2025_2026_12_11/main/handoff_diagnostics/diagnostics.csv results/ember2025_figures/table_revision_scope.tex --allow-changed-summary
python scripts/make_process_table.py artifacts/ember2025_2026_12_11/process_comparison/process_comparison.csv results/ember2025_figures
```

`--allow-changed-summary` makes the scope exporter report the changed summary explicitly, while preserving its historical 2024 assertions by default. It still validates case counts, uniqueness and solver statuses. `latex/fig/` and the new artifact's `fig/` contain the current OVH exports. Earlier figures remain in the historical artifacts.

### Updated findings

The expected-target premium remains 2.729%, and the scenario-wise premium remains 26.428%. Carbon-only revision of links costs 2.6% (formerly 1.6%); reopening both capacity and links costs 0.8%. Joint 5–20% reductions cost 0.5–11.1% (formerly 0.7–11.1%). Links-only minimum target excess becomes 0.278 (formerly 0.281). Carbon-only plans change water use by −3.3% to +0.7% (formerly −3.6% to +0.7%). The annual-factor seasonal excess rounds to 0.5% (formerly 0.4%).

The two redundancy rules meet targets in 2 and 27 of 120 cases. Among the latter, premiums now range from 8.0% to 18.9% (formerly 17.4% maximum). The protocol still succeeds without reopening sites in 78 cases, with 58 at integrated cost and maximum extra cost 4.1%. Ten cases finish in round one, 68 in round two and 42 in round three. Only generated networks need site changes: 20 water-target and 22 combined-target cases. These are constructed planning results, not operator expenditure or organizational-performance estimates.

The commands below document the **historical 2024 study**. Defaults in older entry points remain 2024 for backward compatibility; always pass `--carbon-data data/public/carbon_2025.csv` or use the current runner for the current study.

## Historical Ember 2024 study


Run commands from the repository root. The frozen reference archive is `artifacts/revision_2026_09_21/`; new runs belong in `results/`.

## Workflow

| Step | Command | Main output |
| --- | --- | --- |
| Main experiment grid | `python scripts/run_hierarchical_experiments.py --require-public-data --output-dir results/revision_2026_09_21` | Regimes, price/cap sweeps, accounting comparisons and saved solutions |
| Contract and uncertainty audit | `python scripts/run_revision_audit.py --results-dir results/revision_2026_09_21` | Frozen-plan, scenario-wise, stress and seed tests |
| Independent checks | `python scripts/verify_revision.py results/revision_2026_09_21` | Fail-fast residual, objective and comparison assertions |
| Commitment revisions | `python scripts/run_commitment_review.py --reference-dir results/revision_2026_09_21 --output-dir results/commitment_review` | Five revision scopes across ten demand variants |
| Target-excess diagnostics | `python scripts/run_handoff_diagnostics.py --reference-dir results/revision_2026_09_21 --output-dir results/handoff_diagnostics` | Joint minimum-excess allocations for five reference scopes |
| Figure/table export | `python scripts/export_revision.py --results-dir results/revision_2026_09_21 --commitment-dir results/commitment_review --diagnostic-dir results/handoff_diagnostics --output-dir results/reproduced_figures` | Two main figures and one supplementary figure with plotted-value CSVs, five tables and numerical LaTeX macros |

`python scripts/run_all.py --figure-dir results/reproduced_figures` runs the complete pipeline. `--quick` uses a smaller instance and does not run the full audit or export figures. Its results do not support the manuscript's numerical claims.

## Reference results

| Quantity | Reference value |
| --- | ---: |
| Expected-target cost premium over cost-only | 2.729% |
| Frozen cost-only plan under expected targets | Infeasible |
| Expected-plan worst carbon / target | 1.248 |
| Expected-plan worst seasonal water / target | 1.259 |
| Scenario-wise cost premium | 26.428% |
| Frozen scenario-wise plan after 5% demand increase | Infeasible |
| Expected-target premium over seeds 11–20 | 2.495–2.729% |

These are rounded summaries of the archived CSV files. Costs are normalized planning units, not operator expenditures. The scenario-wise plan is certified only for the modeled scenarios. The saved internal-price pair `(0, 5)` meets the expected targets; finite price sampling is not a global equivalence or impossibility proof.

## Archive contents and verification

- `instance.json` stores all input values and scenario probabilities.
- `solutions/` stores decisions, impacts, objectives, solver statuses and bound/gap metadata. There are 78 feasible saved solutions and two recorded infeasible solutions.
- `planning_regime_comparison.csv`, `cap_sweep.csv` and `supplement/` contain the primary comparisons.
- `handoff_audit.csv`, `stress_tests.csv` and `seed_sensitivity.csv` contain contract and uncertainty tests.
- `audit_manifest.json` records the reference environment, solver settings and source/data checksums. In the public copy, the machine hostname is omitted and the audit-script path is repository-relative. The original manifest's checksum records this publication transformation. No numerical values were changed.
- `SHA256SUMS.json` checks the integrity of every other file in the reference archive.

The original audit source hashes identify the files used for the September 2026 run. Release tooling and documentation can evolve without changing those original hashes. To compare a new run, prioritize objectives, feasibility and impacts rather than timestamps, runtime or a particular alternative optimum. Verification of saved infeasible statuses is not an independent proof of infeasibility; rerun the solver to reproduce that result.

## Scope

The experiment contains eight site zones, six demand regions, four equal-duration seasonal periods, three scenarios and two workload classes. First-stage sites, capacity and link activation are shared across scenarios. Recourse has perfect information within each scenario. Links use distance-based eligibility, and no interperiod workload deferral or endogenous network topology is modeled.

Carbon factors come from Ember; operational inputs are constructed. Water is assumed direct water use. Procurement discounts are hypothetical. The experiment tests how infrastructure choices constrain workload allocation. It does not reconstruct OVHcloud operations or measure organizational effectiveness.

## Reading the figures

1. **Supplementary Figure S1, infrastructure and allocation:** paired points compare cost-only and expected-target capacity commitments and training allocations by city. Capacity is per period; training allocation is the expected total across four periods. The selected sites and inference allocations are unchanged.
2. **Main Figure 1, cost and target interpretation:** four rows compare cost-only, expected-target, internal-price and scenario-wise plans. Cost excludes internal impact charges. Target-use points show expected and worst-scenario ratios; water additionally takes the maximum over seasons. Connecting lines are comparisons, not statistical uncertainty intervals.
3. **Main Figure 2, carbon and water trade-offs:** the carbon-only sweep and joint expected-target plan are plotted against achieved carbon reduction. Water use can rise under a carbon-only limit. Lines between solved plans do not establish feasibility at intermediate values.

The exporter writes `figure_commitments.csv`, `figure_target_use.csv` and `figure_tradeoffs.csv` with the plotted values. It recomputes scenario-water ratios from saved flows and checks the target ratios against the archived audit. Figures retain the same filenames so manuscript builds remain reproducible.

## Which commitments need revision?

`python scripts/run_commitment_review.py --output-dir results/commitment_review` solves five cases for each of seeds 11–20: allocation only; capacity plus allocation; links plus allocation; capacity and links plus allocation with sites fixed; and unrestricted planning. Every case retains the same service obligations and expected carbon/seasonal-water targets. The cost-only solution supplies all fixed values. Costs are pre-approval planning costs, not retrofit costs; sunk and conversion costs are excluded.

The reference is `artifacts/commitment_review_2026_09_21/`. Local Gurobi 12.0.3 and OVH Gurobi 13.0.2 agree on all 50 statuses and on feasible objective values within 1e-8. Neither capacity nor links alone restores feasibility in any seed. Reopening both reaches the unrestricted optimum without changing sites. In the reference solution, four links are added and three removed; the net link count masks this revision.

Verify saved cases with `python scripts/run_commitment_review.py --verify-only --output-dir artifacts/commitment_review_2026_09_21`. This recomputes residuals and targets, checks fixed decisions and the objective ordering under nested revision scopes, and verifies checksums. Infeasible statuses still require solving to reproduce. The full `run_all.py` pipeline includes these tests; `export_revision.py --commitment-dir PATH` selects their outputs for the main table. The original September experiment archive is unchanged.

## Interpreting the commitment table

“Runs meeting targets” counts feasible planning problems, not successful software executions. A seed selects a reproducible demand perturbation of at most 1.5%; it is not a separate observed network. For each seed, the cost-only solution supplies the fixed commitments and the reference impacts. Every revision case must serve the same demand while reducing expected carbon by 15% and expected water by 10% in each season. These reductions are illustrative stress-test levels, not policy or operator targets.

- **Allocation only:** sites, capacity and links remain fixed. No compliant allocation exists in any of the ten runs.
- **Capacity and allocation:** links remain fixed, so more capacity cannot create access to another site. All ten cases are infeasible.
- **Links and allocation:** site capacities remain fixed, so additional links cannot increase the receiving site's capacity. All ten cases are infeasible.
- **Capacity, links and allocation:** sites remain fixed. All ten cases meet the targets and attain the unrestricted planning cost.
- **All decisions:** all infrastructure choices can change. All ten cases meet the targets; allowing site changes brings no further cost reduction.

The saved infeasible cases have solver status 3 (`INFEASIBLE`), not a time-limit status. The result identifies a restricted revision scope that cannot meet the chosen targets. It does not establish that both types of revision are necessary for every network or target.

## Minimum-excess feedback

The diagnostic keeps service and physical constraints hard, retains commitments outside the permitted revision scope, and minimizes the sum of carbon and four seasonal-water excesses divided by their respective targets. All five terms have equal weight. Cost is not the diagnostic objective. Reported components belong to one joint optimum; they are not separately minimized lower bounds.

With allocation alone or capacity plus allocation, carbon exceeds its target by 17.65% and each water target by 11.11%; the dimensionless sum is 0.620915. Revising links plus allocation lowers the sum to 0.281460: carbon excess is 11.85%, and seasonal water excesses are 3.00%, 4.34%, 6.88% and 2.07%. Reopening capacity and links, or all decisions, gives zero. These reference-instance results supply feedback for a rejected handoff; they do not relax the acceptance targets.

```sh
python scripts/run_handoff_diagnostics.py --verify-only --output-dir artifacts/handoff_diagnostics_2026_09_21
python scripts/run_handoff_diagnostics.py --output-dir results/handoff_diagnostics
```

The five saved solutions, CSV, source/input hashes and checksums are in `artifacts/handoff_diagnostics_2026_09_21/`. Local Gurobi 12.0.3 and Linux Gurobi 13.0.2 agree on the joint objective and each excess component to within 1.3e-15. Verification reconstructs impacts, checks service residuals and retained commitments, and compares the excess sum with the recorded objective. It does not independently prove optimality without rerunning the solver. Use `export_revision.py --diagnostic-dir PATH` to select diagnostic outputs for the manuscript table.

## Assumed accounting-factor reductions

The accounting sensitivity multiplies each original site carbon factor by the factor below, in every season and scenario. For example, Paris uses 0.74 times its original factor, a 26% reduction. The table names the sites explicitly; no positional ordering is needed.

| Site ID | Representative city | Multiplier | Assumed reduction |
| --- | --- | ---: | ---: |
| C1 | Paris | 0.74 | 26% |
| C2 | Frankfurt | 0.78 | 22% |
| C3 | Amsterdam | 0.76 | 24% |
| C4 | Dublin | 0.72 | 28% |
| S1 | Stockholm | 0.42 | 58% |
| S2 | Warsaw | 0.70 | 30% |
| S3 | Madrid | 0.55 | 45% |
| S4 | Helsinki | 0.40 | 60% |

These exact multipliers are hard-coded illustrative assumptions in `make_public_calibrated_hierarchical_instance`; they are not estimated from Ember data, procurement contracts or OVHcloud records. No empirical interpretation attaches to their ordering or differences. They must not be interpreted as measured renewable-electricity shares or verified market-based Scope 2 factors.

The comparison asks whether changing the accounting coefficients changes the plan's apparent compliance under the same numerical carbon cap. It holds demand and physical constraints fixed, reoptimizes under the chosen coefficients, and then evaluates each solution with the original seasonal coefficients. The reduced-factor cases recover the cost-only plan. This illustrates dependence on accounting definitions; it does not demonstrate procurement effectiveness or measured emissions reductions. Seasonal versus annual averaging is a separate comparison using the original coefficients.

## Input values and scenario construction

The manuscript keeps the setup brief; the complete instance is archived in `artifacts/revision_2026_09_21/instance.json`. The generator is `make_public_calibrated_hierarchical_instance` in `src/models/hierarchical.py`. It stores assumed costs, demand, capacity, water coefficients and eligible links alongside the public carbon inputs.

The eight 2024 Ember observations, retrieved on 21 September 2026, are:

| Country | Representative city | Electricity factor (gCO2/kWh) |
| --- | --- | ---: |
| France | Paris | 40.49 |
| Germany | Frankfurt | 337.12 |
| Netherlands | Amsterdam | 250.72 |
| Ireland | Dublin | 270.91 |
| Sweden | Stockholm | 34.91 |
| Poland | Warsaw | 608.36 |
| Spain | Madrid | 146.22 |
| Finland | Helsinki | 66.75 |

These are electricity-generation lifecycle factors, not site measurements or consumption-adjusted grid factors. Divide by 1000 to obtain kg per assumed 1 kWh service unit. The same assumed facility electricity per service unit applies to every site and workload, including overheads; it is not a measured compute efficiency.

| Representative period | Raw carbon multiplier | Demand multiplier | Water multiplier |
| --- | ---: | ---: | ---: |
| Winter | 1.10 | 1.00 | 0.84 |
| Spring | 0.91 | 1.04 | 0.96 |
| Summer | 1.16 | 1.12 | 1.34 |
| Autumn | 0.96 | 0.98 | 1.00 |

Divide the raw carbon multipliers by their equal-period mean (1.0325). This preserves the public annual factor in the base scenario. Periods have equal duration; costs and impacts are summed over these four blocks without extrapolating annual operator totals.

| Scenario | Assumed probability | Demand multiplier | Carbon multiplier | Water multiplier |
| --- | ---: | ---: | ---: | ---: |
| Low | 0.25 | 0.90 | 0.965 | 1.00 |
| Base | 0.50 | 1.00 | 1.000 | 1.00 |
| High | 0.25 | 1.16 | 1.056 | 1.10 |

The scenario carbon multiplier is `1 + 0.35 * (demand_multiplier - 1)`. Multiply each site's base coefficient by both its period and scenario multipliers. Demand receives an independent uniform multiplicative perturbation between 0.985 and 1.015 for each region, period and scenario; inference and training share that region-period-scenario draw. Seed 11 defines the reference instance; seeds 11–20 define the ten commitment tests. All seasonal/scenario multipliers and probabilities are assumed, not fitted observations.

Inference links are admissible up to 900 km and training links up to 2200 km in great-circle distance. Activation is optimized within that fixed admissible set. No routing, congestion, bandwidth or endogenous network topology is represented. Capacity is service volume per period. Allocation has perfect information about the scenario, and training cannot move between periods.

Base direct-water inputs range from 0.21 to 0.58 litres per service unit (0.1764–0.85492 after period/scenario adjustment); water-stress indices are not converted into water use or permits. Water limits apply to the portfolio in each season, not to individual basins. Prices and costs are arbitrary planning units. These inputs cannot support estimates of operator expenditure, real-world water savings or legal compliance.

## Supporting comparisons and verification

The main text introduces each comparison alongside its results. The archive also retains water-only sweeps, interconnection-cost multipliers of 0.5, 1, 2 and 4, and a diagnostic that minimizes the sum of normalized carbon and seasonal-water excesses under the frozen cost-only plan. Its reference value, 0.621, is a dimensionless sum across constraints, not a percentage of total emissions.

The price grid uses all 49 pairs from `{0, 2, 5, 10, 20, 40, 80}` in planning-cost units per respective impact unit. The representative pair minimizes absolute relative carbon deviation plus mean absolute relative seasonal-water deviation from the targets; compliance is checked separately. Finite sampling does not establish equivalence over the continuous price space.

Primary solves request zero relative MIP gap and one solver thread. Independent checks reconstruct demand satisfaction, site/link feasibility, capacity use, costs and impacts from saved decisions. Source hashes, software versions, solver bounds and times accompany the reference archives. These small instances do not test computational scalability.

## Additions for the December 2026 revision

**Target controls** (Table 7 of the article). `scripts/check_experiment_controls.py` solves the reference instance (seed 11) for carbon-only, water-only and joint targets under each revision scope. The 40 archived controls are in `artifacts/experiment_controls_2026_12_10/experiment_controls.csv`; new runs default to `results/experiment_controls_check/`. Use `--reference-dir` to select a seed folder and `--output-dir` to select a new destination. Status 2 is optimal and 3 infeasible; every feasible solution is checked for residuals, fixed commitments and targets.

**Process comparison** (Table 8, Section 4.4). `scripts/process_comparison.py` compares sequential approval of the least-cost plan, two redundancy rules, the contract protocol and integrated planning on the ten archived European variants and 30 generated networks, for carbon, water and joint targets (120 cases):

```sh
python scripts/process_comparison.py . artifacts/commitment_review_2026_09_21 results/process_comparison_check --integrality-tolerance 1e-9
python scripts/make_process_table.py results/process_comparison_check/process_comparison.csv results/process_comparison_check
```

The archived run used Gurobi 14.0.0 (restricted licence; the instances are below its size limits), one thread and zero MIP gap; `environment.json` records this. It reproduces the archived seed-11 results.

**Revision-scope table**: `scripts/make_scope_table.py` formats Table 7 from the controls CSV and checks it against `commitment_review.csv` and `handoff_diagnostics_2026_09_21/diagnostics.csv`:

```sh
python scripts/make_scope_table.py artifacts/experiment_controls_2026_12_10/experiment_controls.csv artifacts/commitment_review_2026_09_21/commitment_review.csv artifacts/handoff_diagnostics_2026_09_21/diagnostics.csv latex/fig/table_revision_scope.tex
```

`scripts/export_revision.py` now writes rounded prose macros, short captions and the revised figures; plotted values are unchanged.

### Repeating the cross-platform verification

On 11 December 2026, full academic-WLS runs with Gurobi 12.0.3 on macOS and 13.0.2 on OVH passed all three comparisons against each other and the archive. All 600 process rows and 40 controls agree at the required absolute tolerance of `1e-8`; statuses, feasibility, scopes and discrete decisions match exactly. Maximum process cost-entry difference is `6.902e-10` percentage points, and maximum control economic-cost difference is `5.457e-12` planning units. Regenerated tables and quoted manuscript summary numbers are unchanged. Each December artifact folder contains the final `cross_platform_verification.json`, raw rerun CSVs and refreshed checksums.

Run the same source and input files on macOS and Linux, using a valid Gurobi licence on each machine. Keep new outputs under `results/`. The runner refuses a nonempty output folder, creates both experiment outputs and records the environment and source hashes:

```sh
python scripts/run_december_verification.py --output-dir results/verification/local --license-kind academic-wls
```

Use the corresponding `ovh/` folder for the Linux outputs. Each platform's `run_metadata.json` records Python, platform, Gurobi, licence type (never credentials), source SHA-256 hashes, UTC start/end times and successful completion. `scripts/verify_december_experiments.py results/verification` requires both metadata files and compares all three pairs: archive/local, archive/OVH and local/OVH. It checks all 600 process rows (120 cases, five processes) and all 40 controls, rejects missing or duplicate cases, requires identical statuses/feasibility and categorical decisions, and uses an absolute numerical tolerance of `1e-8` with no relative tolerance. Discrete counts must match exactly. Process cost columns are percentage ratios; controls also record absolute economic cost.

The runner sets the process comparison's integer feasibility tolerance to `1e-9`, while preserving the original continuous-solver tolerances, one thread and zero relative MIP gap. This addresses a numerical difference observed with Gurobi 13.0.2 on generated network 8 under the carbon target: default tolerances admitted an integer residual of `1.6175e-6`, shifting five derived cost entries by up to `1.0164e-7` percentage points. Tightening only integrality gives zero integer residual and recovers the archived objective. The independent physical-residual acceptance threshold remains `1e-5`, as in the original experiment; the cross-platform numerical comparison threshold remains `1e-8`.

A separate sensitivity run tightened feasibility, integrality and optimality tolerances to `1e-9` and set both MIP gaps to zero (`--solver-tolerance 1e-9`). Local and OVH process costs then agreed within `3.6e-13` percentage points, but removing a small continuous link residual in generated network 7 shifted six cost entries by up to `1.73e-8` percentage points relative to the archive. This is retained as a sensitivity check, not substituted for the original experiment's continuous-tolerance specification. None of the rounded tables or manuscript summary numbers changes. Initial outputs, both probes and the sensitivity comparison remain available under the process archive's `verification/` directory. The original process command without either tolerance option retains Gurobi's default feasibility/integrality/optimality tolerances.

The verification script writes reports into the run directory and exits unsuccessfully on any mismatch. After a successful review, retain the reports as `cross_platform_verification.json` in the respective artifact folders, include the two rerun CSVs under `verification/local/` and `verification/ovh/`, and refresh each folder's `SHA256SUMS.json`. `scripts/check_release.py` checks the integrity of all five artifact folders.
