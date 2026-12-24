"""Plot recovery counts over the 256 messages for each pair of flipped bits."""
from collections import Counter
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

try:
    from diagram_style import set_theme
except ImportError:
    pass  # Standalone rendering without the Draw Diagram style package.
else:
    set_theme('academic_clean')

root = Path(__file__).resolve().parents[2]
words = [int(x, 16) for x in (root/'tb/output.txt').read_text().split()]
seen = set()
hits = Counter()
for row in (root/'tb/error_vectors.txt').read_text().splitlines():
    msg, received, decoded = (int(x, 16) for x in row.split())
    delta = words[msg] ^ received
    bits = tuple(i for i in range(15, -1, -1) if delta >> i & 1)
    assert len(bits) in (1, 2) and (msg, bits) not in seen
    seen.add((msg, bits))
    hits[bits] += int(msg == decoded)
assert len(seen) == 256 * 136
pairs = {k: v for k, v in hits.items() if len(k) == 2}
assert len(pairs) == 120 and sum(pairs.values()) == 22784
print('Single', [hits[i,] for i in range(15,-1,-1)])
print('Pairs', Counter(pairs.values()))
for n in (0,1,2):
    block = [v for k,v in pairs.items() if sum(i < 2 for i in k)==n]
    print(n, len(block), sum(block), 256*len(block))
print('Lowest', [k for k,v in pairs.items() if v==min(pairs.values())])
plt.rcParams.update({'font.family':'DejaVu Sans', 'text.usetex':False})
fig, ax = plt.subplots(figsize=(6,4.95))
ax.set(xlim=(-1.8,15.2),ylim=(15.2,-1.8))
ax.axis('off')
for i in range(15):
    ax.text(i+.5,-.41,str(14-i),ha='center',va='center',fontsize=9)
    ax.text(-.48,i+.5,str(15-i),ha='center',va='center',fontsize=9)
    for j in range(i,15):
        v = pairs[15-i,14-j]
        col=plt.cm.Greys(.08+.79*(1-v/256))
        ax.add_patch(Rectangle((j,i),1,1,facecolor=col,edgecolor='0.52',lw=.6))
        ax.text(j+.5,i+.5,str(v),ha='center',va='center',fontsize=8,color='white' if v<112 else 'black')
ax.text(7.5,-1.18,'Vị trí bit j',ha='center',fontsize=9,weight='bold')
ax.text(-1.22,7.5,'Vị trí bit i',rotation=90,va='center',fontsize=9,weight='bold')
ax.text(.35,10.6,'Số bản tin khôi phục đúng',fontsize=9,weight='bold')
ax.text(.35,11.42,'trên 256 bản tin, với i > j',fontsize=9)
for k,v in enumerate(sorted(set(pairs.values()))):
    x=.35+k*1.37
    ax.add_patch(Rectangle((x,12.15),1.37,.55,facecolor=plt.cm.Greys(.08+.79*(1-v/256)),edgecolor='0.52',lw=.6))
    ax.text(x+.685,13.42,str(v),ha='center',fontsize=8)
fig.savefig(root/'report/diagrams/fig_4_12_error_positions.png',bbox_inches='tight',pad_inches=.045,dpi=400)
