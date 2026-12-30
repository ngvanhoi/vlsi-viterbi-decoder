"""Generate clean Fig. 3.9 (2 Butterfly Pairs mapped to 4 ACS Nodes) as a 3x PNG.

Minimalist style aligned with fig_2_2_trellis_diagram.png (dashed gray u=0,
solid dark u=1, bare 2-bit branch labels, white predecessor circles) and
fig_3_7_acsu_butterfly.png (dashed neutral containers, warm-gold ACS nodes).
"""
from math import hypot
from pathlib import Path
import tempfile
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
from PIL import Image

OUT_PNG = Path(__file__).resolve().parents[1] / "diagrams/fig_3_9_butterfly_pair.png"

W, H, SCALE = 900, 312, 3
INK = "#191919"
GRAY = "#626262"
BOX_FILL = "#F8F8F8"
BOX_STROKE = "#888888"
ACS_FILL = "#FFF2CC"
ACS_STROKE = "#C69F34"

svg: list[str] = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
    f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
    '<g font-family="Liberation Sans,Arial,sans-serif" fill="#191919">',
]


def add_text(x: float, y: float, text: str, size: float = 13.5, bold: bool = False,
             anchor: str = "middle", color: str = INK) -> None:
    weight = "bold" if bold else "normal"
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    svg.append(
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" dominant-baseline="central" fill="{color}">{esc}</text>'
    )


def add_arrow(x1: float, y1: float, x2: float, y2: float, bit: int,
              r_start: float = 21.0, r_end: float = 22.0) -> None:
    dx, dy = x2 - x1, y2 - y1
    length = hypot(dx, dy)
    ux, uy = dx / length, dy / length
    sx, sy = x1 + r_start * ux, y1 + r_start * uy
    ex, ey = x2 - r_end * ux, y2 - r_end * uy
    color = INK if bit else GRAY
    dash = "" if bit else ' stroke-dasharray="7 4.5"'
    lx2, ly2 = ex - 6.0 * ux, ey - 6.0 * uy
    svg.append(
        f'<line x1="{sx:.2f}" y1="{sy:.2f}" x2="{lx2:.2f}" y2="{ly2:.2f}" '
        f'stroke="{color}" stroke-width="2.1"{dash}/>'
    )
    ax, ay = ex - 10.5 * ux, ey - 10.5 * uy
    px, py = -4.6 * uy, 4.6 * ux
    svg.append(
        f'<polygon points="{ex:.2f},{ey:.2f} {ax + px:.2f},{ay + py:.2f} '
        f'{ax - px:.2f},{ay - py:.2f}" fill="{color}"/>'
    )


def draw_halo_label(x: float, y: float, text: str, bg: str = BOX_FILL,
                    w: float = 28.0, h: float = 18.0, size: float = 13.5,
                    color: str = INK) -> None:
    svg.append(
        f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="2" fill="{bg}"/>'
    )
    add_text(x, y, text, size=size, color=color)


def draw_pair(
    x0: float,
    title: str,
    src_states: tuple[str, str],
    dst_states: tuple[str, str],
    dst_nodes: tuple[tuple[str, str], tuple[str, str]],
    bm_horiz: str,
    bm_diag: str,
) -> None:
    bw, bh = 424.0, 250.0
    y0 = 14.0
    svg.append(
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
        f'fill="{BOX_FILL}" stroke="{BOX_STROKE}" stroke-width="1.4" stroke-dasharray="6 4"/>'
    )
    add_text(x0 + 16.0, y0 + 24.0, title, size=14.2, bold=True, anchor="start", color=INK)

    xl = x0 + 64.0
    xr = xl + 206.0
    yt = 104.0
    yb = 216.0
    r = 21.0

    # 4 butterfly branches
    add_arrow(xl, yt, xr, yt, bit=0, r_start=r, r_end=r + 1.0)
    add_arrow(xl, yb, xr, yb, bit=1, r_start=r, r_end=r + 1.0)
    add_arrow(xl, yb, xr, yt, bit=0, r_start=r, r_end=r + 1.0)
    add_arrow(xl, yt, xr, yb, bit=1, r_start=r, r_end=r + 1.0)

    # Bare 2-bit branch labels (matching fig_2_2 minimalist style)
    cx = (xl + xr) / 2.0
    add_text(cx, yt - 15.0, bm_horiz, size=13.5, color=GRAY)
    add_text(cx, yb + 16.0, bm_horiz, size=13.5, color=INK)

    t = 0.25
    lx = xl + t * (xr - xl)
    ly_down = yt + t * (yb - yt)
    ly_up = yb - t * (yb - yt)
    draw_halo_label(lx, ly_down, bm_diag, bg=BOX_FILL, w=28.0, h=18.0, size=13.5, color=INK)
    draw_halo_label(lx, ly_up, bm_diag, bg=BOX_FILL, w=28.0, h=18.0, size=13.5, color=GRAY)

    # Predecessor state nodes (white fill, dark border)
    for y, st in ((yt, src_states[0]), (yb, src_states[1])):
        svg.append(
            f'<circle cx="{xl:.1f}" cy="{y:.1f}" r="{r:.1f}" '
            f'fill="#FFFFFF" stroke="{INK}" stroke-width="2.0"/>'
        )
        add_text(xl, y, st, size=14.2, bold=True, color=INK)

    # Destination state nodes (warm-gold ACS palette) + hardware node mapping
    for y, st, (node_name, surv_sig) in (
        (yt, dst_states[0], dst_nodes[0]),
        (yb, dst_states[1], dst_nodes[1]),
    ):
        svg.append(
            f'<circle cx="{xr:.1f}" cy="{y:.1f}" r="{r:.1f}" '
            f'fill="{ACS_FILL}" stroke="{ACS_STROKE}" stroke-width="2.0"/>'
        )
        add_text(xr, y, st, size=14.2, bold=True, color=INK)
        add_text(xr + r + 12.0, y - 9.0, node_name, size=13.2, bold=True, anchor="start", color=INK)
        add_text(xr + r + 12.0, y + 10.0, surv_sig, size=12.0, anchor="start", color="#444444")


draw_pair(
    x0=16.0,
    title="Butterfly Pair 0 (S00, S01 -> S00, S10)",
    src_states=("S00", "S01"),
    dst_states=("S00", "S10"),
    dst_nodes=(("ACS Node 0", "surv_dec[0]"), ("ACS Node 2", "surv_dec[2]")),
    bm_horiz="00",
    bm_diag="11",
)
draw_pair(
    x0=460.0,
    title="Butterfly Pair 1 (S10, S11 -> S01, S11)",
    src_states=("S10", "S11"),
    dst_states=("S01", "S11"),
    dst_nodes=(("ACS Node 1", "surv_dec[1]"), ("ACS Node 3", "surv_dec[3]")),
    bm_horiz="10",
    bm_diag="01",
)

# Minimal centered legend: u = 0 and u = 1 only
ly = 290.0
add_arrow(312.0, ly, 366.0, ly, bit=0, r_start=0.0, r_end=0.0)
add_text(376.0, ly, "u = 0", size=13.5, anchor="start", color=INK)

add_arrow(486.0, ly, 540.0, ly, bit=1, r_start=0.0, r_end=0.0)
add_text(550.0, ly, "u = 1", size=13.5, anchor="start", color=INK)

svg.append("</g></svg>\n")
svg_text = "\n".join(svg)

with tempfile.NamedTemporaryFile("w", suffix=".svg", encoding="utf-8", delete=False) as tf:
    tf.write(svg_text)
    svg_path = Path(tf.name)

try:
    pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(svg_path), W * SCALE, H * SCALE, True)
    pix.savev(str(OUT_PNG), "png", [], [])
finally:
    svg_path.unlink(missing_ok=True)

with Image.open(OUT_PNG) as im:
    im.save(OUT_PNG, "PNG", dpi=(300, 300))

print(f"Wrote {OUT_PNG} ({W * SCALE}x{H * SCALE}, 300 dpi)")
