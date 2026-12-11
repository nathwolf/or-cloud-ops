# Numerical verification history (11 December 2026)

The original process_comparison.csv in the parent archive remains unchanged.

- `default_tolerances/`: full macOS Gurobi 12.0.3 and OVH Gurobi 13.0.2 reproductions. Feasibility and all discrete outcomes agree. Five OVH cost entries derived from the generated-network-8 carbon joint solve exceed the 1e-8 comparison threshold, by at most 1.0164e-7 percentage points.
- `all_tolerances_tight/`: full runs with feasibility, integrality and optimality tolerances set to 1e-9 and both MIP gaps zero. Local and OVH costs agree within 3.6e-13 percentage points. Six generated-network-7 redundancy cost entries differ from the archive by up to 1.73e-8 percentage points. All rounded tables and quoted summary numbers remain identical.
- `numerical_probes/`: OVH probes of the affected solves. Tightening integer feasibility alone eliminates network 8's 1.6175e-6 integer residual while preserving network 7's original continuous-tolerance behavior. The original independent physical-residual acceptance threshold is 1e-5; the numerical comparison threshold is 1e-8.
- `local/` and `ovh/`: final full reruns with only IntFeasTol tightened to 1e-9, retaining original continuous tolerances, one thread and zero relative MIP gap. Their comparison is the parent archive's cross_platform_verification.json.

Failed historical comparisons are intentionally retained. They must not be read as the final verification result. Solver parameters and source hashes are recorded in the corresponding reports. No licence credentials or solver logs are included.
