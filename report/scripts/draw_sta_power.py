"""Render Figure 6.18 (fig_6_14_sta_power.png) from verified V1-V5 & V5_Final/Clean 9T data."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

root = Path(__file__).resolve().parents[2]


def label(value, digits=3):
    return f'{value:.{digits}f}'.replace('.', ',')


fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.7), layout='constrained')
for ax in (a, b):
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_axisbelow(True)

# Verified slack values (ps) on sky130_scl_9T (200 MHz, 5.0 ns)
slack_labels = ['V1: Setup SS\n(Genus)', 'V5: Setup SS\n(Genus)',
                'V5 Sau layout\nSetup SS', 'V5 Sau layout\nHold FF']
slack = [9.7, 513.0, 118.0, 177.0]
bars = a.barh(slack_labels, slack,
              color=['#8b969f', '#73a9d4', '#318361', '#486e91'],
              edgecolor='#354350', height=.52)
a.invert_yaxis()
a.bar_label(bars, labels=['+' + label(v, 1) for v in slack], padding=4, fontsize=10.5)
a.set(xlim=(0, 620), xlabel='Slack (ps)', title='(a) Setup và hold tại 200 MHz')
a.grid(axis='x', ls=':', alpha=.45)

# Verified post-layout continuous VCD power (mW) from V5_Final/Clean
p_zero = [1.10624, 1.41937, 1.74293]
p_sdf = [1.23870, 1.57811, 1.94367]
for values, offset, name, color in [(p_zero, -.18, 'Không SDF', '#517ba0'),
                                    (p_sdf, .18, 'Có SDF', '#dd8539')]:
    bars = b.bar([x + offset for x in range(3)], values, .34, label=name,
                 color=color, edgecolor='#354350')
    b.bar_label(bars, labels=[label(v, 3) for v in values], label_type='center',
                rotation=90, fontsize=11, color='white', weight='bold')

b.set_xticks(range(3), ['SS', 'TT', 'FF'])
b.axhline(1.5, color='#b32b33', lw=1.5, ls='--', label='1,5 mW')
b.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: label(x, 1)))
b.set(ylim=(0, 2.3), yticks=[0, .5, 1, 1.5, 2], ylabel='Công suất (mW)',
      title='(b) Công suất sau layout V5 theo VCD')
b.grid(axis='y', ls=':', alpha=.45)
b.legend(ncols=3, loc='upper center', frameon=False, columnspacing=1, handlelength=1.5)
fig.savefig(root / 'report/diagrams/fig_6_14_sta_power.png', dpi=280, bbox_inches='tight')
print('SAVED fig_6_14_sta_power.png')
