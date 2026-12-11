#!/usr/bin/env python3
"""Write fig/table_process_comparison.tex and summary numbers from process_comparison.csv.

One row per process, pooled over all networks and target sets, plus a row for the
contract cases solved without reopening sites. Extra cost is relative
to integrated planning and is computed over the cases in which the process meets the
targets.

Usage: python make_process_table.py <process_comparison.csv> <out_dir>
"""
import sys
from pathlib import Path

import pandas as pd

src, out = Path(sys.argv[1]), Path(sys.argv[2])
d = pd.read_csv(src)
joint = d[d.process == 'joint']
assert joint.feasible.all(), 'integrated plan infeasible somewhere'
n = len(joint)

LABELS = [
    ('sequential', 'Approve the least-cost plan'),
    ('redundancy_h0', 'Two links per region and workload'),
    ('redundancy_h10', '\\quad plus 10\\% spare capacity'),
    ('contract', 'Contract protocol'),
]

lines = [r'\begin{table}[H]', r'\centering\small',
         rf'\caption{{Planning processes over {n} cases.}}\label{{tab:process-comparison}}',
         r'\begin{tabular}{@{}lccc@{}}', r'\toprule',
         r' & & \multicolumn{2}{c}{Extra cost (\%)} \\', r'\cmidrule(l){3-4}',
         r'Process & Targets met & Mean & Max \\', r'\midrule']
for proc, lab in LABELS:
    s = d[d.process == proc]
    assert len(s) == n, proc
    f = s[s.feasible]
    met = f'{len(f)}/{n}'
    if f.empty:
        cells = ['--', '--']
    else:
        cells = [f'{max(f.cost_vs_joint_pct.mean(), 0):.1f}', f'{f.cost_vs_joint_pct.max():.1f}']
    lines.append(f'{lab} & {met} & ' + ' & '.join(cells) + r' \\')
# The protocol's last round reopens every commitment (integrated planning), so its
# full success rate holds by construction; the informative row is the cases solved
# without reopening sites.
early = d[(d.process == 'contract') & d.feasible & (d.rounds < 3)]
lines.append(rf'\quad without reopening sites & {len(early)}/{n} & '
             f'{max(early.cost_vs_joint_pct.mean(), 0):.1f} & {early.cost_vs_joint_pct.max():.1f}' + r' \\')
lines += [r'\midrule', rf'Integrated planning & {n}/{n} & \multicolumn{{2}}{{c}}{{reference}} \\',
          r'\bottomrule', r'\end{tabular}', r'\end{table}', '']
(out / 'table_process_comparison.tex').write_text('\n'.join(lines))

# Numbers quoted in the text.
c = d[d.process == 'contract']
s = d[d.process == 'sequential']
h10 = d[(d.process == 'redundancy_h10') & d.feasible]
nums = {
    'cases': n,
    'contract_met': int(c.feasible.sum()),
    'contract_at_integrated': int((c.cost_vs_joint_pct < 1e-6).sum()),
    'contract_premium_max': round(c.cost_vs_joint_pct.max(), 1),
    'contract_rounds': c.rounds.value_counts().sort_index().to_dict(),
    'contract_scope': c.scope.value_counts().to_dict(),
    'contract_sites_reopened_by_family_target': c[c.scope == 'all'].groupby(['family', 'target']).size().to_dict(),
    'contract_without_sites': int(((c.rounds < 3) & c.feasible).sum()),
    'contract_without_sites_at_integrated': int(((c.rounds < 3) & (c.cost_vs_joint_pct < 1e-6)).sum()),
    'contract_rounds3_by_family_target': c[c.rounds == 3].groupby(['family', 'target']).size().to_dict(),
    'sequential_met': int(s.feasible.sum()),
    'sequential_excess_mean': round(s.min_excess.mean(), 3),
    'single_link_share_calibrated': round(d[d.family == 'calibrated'].drop_duplicates('instance').single_link_share.mean(), 3),
    'single_link_share_generated': round(d[d.family == 'generated'].drop_duplicates('instance').single_link_share.mean(), 3),
    'redundancy_h0_met': int(d[d.process == 'redundancy_h0'].feasible.sum()),
    'redundancy_h10_met': len(h10),
    'redundancy_h10_prem_min': round(h10.cost_vs_joint_pct.min(), 1),
    'redundancy_h10_prem_max': round(h10.cost_vs_joint_pct.max(), 1),
}
(out / 'process_comparison_numbers.txt').write_text('\n'.join(f'{k}: {v}' for k, v in nums.items()) + '\n')
print((out / 'table_process_comparison.tex').read_text())
