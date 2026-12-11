#!/usr/bin/env python3
"""Write fig/table_revision_scope.tex: cost increase by revision scope and target.

Inputs (saved results; nothing is solved here):
  experiment_controls.csv  revision/diagnostics/ (reference instance, seed 11)
  commitment_review.csv    artifacts/commitment_review_2026_09_21/ (ten demand variants)
  diagnostics.csv          artifacts/handoff_diagnostics_2026_09_21/ (reference instance)
The last two are only checked here, so the text's claims (same scope in all ten
variants; minimum excess 0.621 and 0.281) stay consistent with the table.

Usage: python make_scope_table.py <controls.csv> <commitment_review.csv> <diagnostics.csv> <out.tex>
"""
import sys
from pathlib import Path

import pandas as pd

controls, review, diag, out = sys.argv[1:5]
c = pd.read_csv(controls)
r = pd.read_csv(review)
d = pd.read_csv(diag).set_index('case')

ROWS = [  # label, responsible function, controls case, review case
    ('Allocation only', 'Operations', 'allocation', 'allocation_only'),
    ('Links', 'Distribution', 'links', 'links_only'),
    ('Capacity', 'Production', 'capacity', 'capacity_only'),
    ('Capacity and links', 'Production, distribution', 'capacity+links', 'capacity_and_links'),
    ('Sites, capacity and links', 'All three', 'all', 'all_decisions'),
]
TARGETS = ['Carbon only: 15%', 'Water only: 10%', 'Carbon 15%, water 10%']

# Consistency checks for statements made in the text.
both_feasible = {rc: int((r[r.case == rc].status == 2).sum()) for _, _, _, rc in ROWS}
assert both_feasible == {'allocation_only': 0, 'links_only': 0, 'capacity_only': 0,
                         'capacity_and_links': 10, 'all_decisions': 10}, both_feasible
assert round(d.loc['allocation_only', 'minimum_sum'], 3) == 0.621
assert round(d.loc['links_only', 'minimum_sum'], 3) == 0.281


def cell(target, case):
    row = c[(c.targets == target) & (c.case == case)]
    assert len(row) == 1, (target, case)
    row = row.iloc[0]
    if row.status == 3:
        return r'\textit{infeasible}'
    assert row.status == 2
    return f'{row.cost_increase_pct:.1f}'


lines = [
    r'\begin{table}[H]', r'\centering\small',
    r'\caption{Cost increase (\%) by revision scope and target.}\label{tab:revision-scope}',
    r'\begin{tabular}{@{}llccc@{}}', r'\toprule',
    r'Decisions reopened & Responsible function & Carbon & Water & Both \\', r'\midrule']
for label, func, cc, _ in ROWS:
    lines.append(f'{label} & {func} & ' + ' & '.join(cell(t, cc) for t in TARGETS) + r' \\')
lines += [r'\bottomrule', r'\end{tabular}', r'\end{table}', '']
Path(out).write_text('\n'.join(lines))
print(Path(out).read_text())
