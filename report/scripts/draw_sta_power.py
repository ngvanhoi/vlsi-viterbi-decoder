"""Render Figure 6.18 from the synthesis and post-route reports in the submission."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

root = Path(__file__).resolve().parents[2]
project = root / 'viterbi_project'


def records(path):
    with (project / path).open(encoding='utf-8-sig') as data:
        return {r['Variant']: r for r in csv.DictReader(data)}


def label(value, digits=3):
    return f'{value:.{digits}f}'.replace('.', ',')


syn = records('synthesis/reports/steps/synthesis.csv')
base = records('physical_design/reports/ppa/physical.csv')['base']
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.7), layout='constrained')
for ax in (a, b):
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_axisbelow(True)

slack = [float(syn[v]['WNS_ps']) for v in ('V0', 'V4')]
slack.extend(float(base[k]) for k in ('Setup_ps', 'Hold_ps'))
bars = a.barh(['V0 · Setup SS', 'V4 · Setup SS', 'Sau layout\nSetup SS',
               'Sau layout\nHold FF'], slack, color=['#8b969f','#73a9d4','#318361','#486e91'],
              edgecolor='#354350', height=.52)
a.invert_yaxis()
a.bar_label(bars, labels=['+' + label(v, 1) for v in slack], padding=4, fontsize=11)
a.set(xlim=(0, 510), xlabel='Slack (ps)', title='(a) Setup và hold tại 200 MHz')
a.grid(axis='x', ls=':', alpha=.45)
for key, offset, name, color in [('0delay', -.18, 'Không SDF', '#517ba0'),
                                  ('SDF', .18, 'Có SDF', '#dd8539')]:
    values = [float(base[f'{c}_{key}_mW']) for c in ('SS','TT','FF')]
    bars = b.bar([x+offset for x in range(3)], values, .34, label=name,
                 color=color, edgecolor='#354350')
    b.bar_label(bars, labels=[label(v,3) for v in values], label_type='center',
                rotation=90, fontsize=12, color='white', weight='bold')
b.set_xticks(range(3), ['SS', 'TT', 'FF'])
b.axhline(1.5, color='#b32b33', lw=1.5, ls='--', label='1,5 mW')
b.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: label(x, 1)))
b.set(ylim=(0, 2.2), yticks=[0, .5, 1, 1.5, 2], ylabel='Công suất (mW)',
      title='(b) Công suất sau layout theo VCD')
b.grid(axis='y', ls=':', alpha=.45)
b.legend(ncols=3, loc='upper center', frameon=False, columnspacing=1, handlelength=1.5)
fig.savefig(root/'report/diagrams/fig_6_14_sta_power.png', dpi=280, bbox_inches='tight')
