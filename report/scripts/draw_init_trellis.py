"""Draw the first two ACS steps for 16'hEF52 with INIT = 4."""
from math import hypot
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

scale = 3
im = Image.new('RGB', (900*scale, 304*scale), 'white')
draw = ImageDraw.Draw(im)
ink, gray = '#191919', '#707070'


def pt(x, y):
    return round(x*scale), round(y*scale)


def label(x, y, text, size=19, bold=False):
    font = ImageFont.truetype('LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf', size*scale)
    draw.text(pt(x,y), text, font=font, fill=ink, anchor='mm')


def edge(x, y, X, Y, valid):
    length = hypot(X-x, Y-y)
    u, v = (X-x)/length, (Y-y)/length
    color = ink if valid else gray
    if valid:
        draw.line([pt(x,y), pt(X,Y)], color, 3*scale)
    else:
        for i in range(0, int(length)-5, 13):
            j = min(i+8, length-5)
            draw.line([pt(x+i*u,y+i*v),pt(x+j*u,y+j*v)],color,2*scale)
    draw.polygon([pt(X,Y),pt(X-11*u+5*v,Y-11*v-5*u),pt(X-11*u-5*v,Y-11*v+5*u)],color)


xs = [110, 354, 598]
ys = [80, 143, 206, 269]
pm = [[0,4,4,4]]
for step, rx in enumerate([3,2]):
    costs = []
    for dst, codes in enumerate([(0,3),(2,1),(3,0),(1,2)]):
        a = 2*(dst%2)
        costs.append([pm[-1][a+k] + (rx^code).bit_count() for k,code in enumerate(codes)])
    pm.append([min(pair) for pair in costs])
assert pm == [[0,4,4,4],[2,5,0,5],[3,0,3,2]]
draw.line([pt(666,10),pt(666,292)], '#AAAAAA', scale)
label(778,29,'ACS tại t₂',20,True)
for row, (a,b) in enumerate(costs):
    label(778,ys[row],f'min({a}, {b}) = {min(a,b)}',21)
for step,x in enumerate(xs):
    label(x,29,['t₀','t₁','t₂'][step],22,True)
    if step < 2:
        label(x+122,29,['rx_pair = 11','rx_pair = 10'][step])
        for src in (3,2,1,0):
            valid = src == 0 or (step == 1 and src == 2)
            for dst in (src//2,src//2+2):
                edge(x+21, ys[src]+(-8 if dst<2 else 8), xs[step+1]-21, ys[dst]+(-8 if src%2==0 else 8), valid)
    for state,y in enumerate(ys):
        valid = step == 2 or state == 0 or (step == 1 and state == 2)
        draw.ellipse([pt(x-22,y-22),pt(x+22,y+22)], 'white' if valid else '#E6E6E6', 'black', 2*scale)
        label(x,y,str(pm[step][state]),22,True)
        if step == 0:
            label(34,y,f'S{state:02b}',20,True)
im.save(Path(__file__).resolve().parents[1]/'diagrams/fig_5_3_init_trellis.png',dpi=(300,300))
