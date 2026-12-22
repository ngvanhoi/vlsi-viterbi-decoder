"""Generate Fig. 2.2 as SVG and a 3x PNG for the Word builder."""
from math import hypot
from pathlib import Path
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

out = Path(__file__).resolve().parents[1] / "diagrams/fig_2_2_trellis_diagram"
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="410" viewBox="0 0 900 410">',
       '<rect width="900" height="410" fill="white"/>',
       '<g font-family="Liberation Sans,Arial,sans-serif" font-size="20" text-anchor="middle" fill="#191919">']
labels = []


def text(x, y, s, bold=False):
    weight = 'bold' if bold else 'normal'
    labels.append(f'<text x="{x}" y="{y+7}" font-weight="{weight}">{s}</text>')


def arrow(x, y, X, Y, bit):
    length = hypot(X-x, Y-y)
    u, v = (X-x)/length, (Y-y)/length
    color = '#191919' if bit else '#626262'
    dash = '' if bit else ' stroke-dasharray="8 5"'
    svg.append(f'<line x1="{x}" y1="{y}" x2="{X-7*u}" y2="{Y-7*v}" stroke="{color}" stroke-width="2.3"{dash}/>')
    svg.append(f'<path d="M{X} {Y} l{-11*u+5*v} {-11*v-5*u} l{-10*v} {10*u} Z" fill="{color}"/>')


def transition(state, bit):
    s0, s1 = divmod(state, 2)
    return 2*bit+s0, f'{bit^s0^s1}{bit^s1}'


for row in range(4):
    text(31, 65+89*row, f'S{row:02b}', True)
for t in range(5):
    x = 83+196*t
    text(x, 21, 't'+'₀₁₂₃₄'[t], True)
    for state in range(4):
        y = 65+89*state
        active = t >= 2 or state == 0 or (t == 1 and state == 2)
        fill = 'white' if active else '#e6e6e6'
        svg.append(f'<circle cx="{x}" cy="{y}" r="13" stroke="black" stroke-width="2" fill="{fill}"/>')
        if active and t < 4:
            for bit in (0, 1):
                dst, code = transition(state, bit)
                dy = 89*(dst-state)
                u = 196/hypot(196, dy)
                v = dy/hypot(196, dy)
                arrow(x+14*u, y+14*v, x+196-15*u, y+dy-15*v, bit)
                lx, ly = x+41, y+dy*41/196
                labels.append(f'<rect x="{lx-13}" y="{ly-10}" width="26" height="20" fill="white"/>')
                text(lx, ly, code)
arrow(90, 387, 151, 387, 0)
text(221, 387, 'Bit vào 0')
arrow(329, 387, 390, 387, 1)
text(460, 387, 'Bit vào 1')
text(698, 387, 'Nhãn nhánh: cặp bit đầu ra')
out.with_suffix('.svg').write_text('\n'.join(svg + labels + ['</g></svg>']) + '\n')
image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(out.with_suffix('.svg')), 2700, 1230, True)
image.savev(str(out.with_suffix('.png')), 'png', [], [])
