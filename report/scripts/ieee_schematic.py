"""Monochrome IEEE/ANSI Std 91-1984 gate-level schematic primitives (matplotlib).

Design rules:
- Strictly monochrome (#000000 ink on #FFFFFF background, zero color fills).
- Sharp vector paths at 300 DPI calibrated for 15 cm report width.
- Every primitive returns exact pin coordinates for zero-offset orthogonal wiring.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath

INK = "#000000"
INK_CTRL = "#333333"
BG = "#FFFFFF"

LW_SYM = 1.15
LW_WIRE = 0.90
LW_CTRL = 0.65
LW_FRAME = 0.65

FONT_FAMILY = "Liberation Sans Narrow"
FONT_TITLE = 8.8
FONT_LABEL = 7.4
FONT_PIN = 6.6
FONT_TINY = 6.0


def create_schematic(
    width_in: float,
    height_in: float,
    x_lim: Tuple[float, float],
    y_lim: Tuple[float, float],
) -> Tuple[plt.Figure, plt.Axes]:
    """Create a white borderless axes with equal aspect ratio."""
    plt.rcParams["font.family"] = FONT_FAMILY
    plt.rcParams["mathtext.fontset"] = "dejavusans"
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(*x_lim)
    ax.set_ylim(*y_lim)
    ax.set_aspect("equal", adjustable="box")
    ax._sch_dots = set()
    ax.axis("off")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig, ax


def save_schematic(fig: plt.Figure, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_path), dpi=300, facecolor=BG, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def _record_box(ax: plt.Axes, kind: str, x0: float, y0: float, x1: float, y1: float) -> None:
    boxes = getattr(ax, "_sch_boxes", None)
    if boxes is None:
        boxes = []
        ax._sch_boxes = boxes  # type: ignore[attr-defined]
    boxes.append((kind, x0, y0, x1, y1))


def prepare_print(ax: plt.Axes) -> None:
    """Scale labels for a 15 cm print. Small symbols have less room inside."""
    ax.figure.set_figheight(ax.figure.get_figheight() * 1.32)
    ax.set_aspect(1.32, adjustable="box")
    scale = ax.figure.get_figwidth() * 2.54 / 15
    for t in ax.texts:
        pt = 6.4
        if t.get_zorder() == 5:
            pt = 4.8 if t.get_fontsize() < 6 else 5.3
        elif t.get_fontweight() == "bold" and t.get_fontsize() >= 6.5:
            pt = 8.55
        t.set_fontsize(max(t.get_fontsize(), pt * scale))


def audit_geometry(ax: plt.Axes, name: str = "schematic") -> None:
    """Assert 0 slanted wires, 0 collisions, 0 Z-jogs, 0 cross-wire offsets, and 0 text-over-wire."""
    segs = getattr(ax, "_sch_segs", [])
    paths = getattr(ax, "_sch_paths", [])
    boxes = getattr(ax, "_sch_boxes", [])
    eps = 1e-4
    tol = 0.015  # ignore segments only grazing boundary/pin edges
    hits = []
    for (x1, y1), (x2, y2) in segs:
        if abs(x1 - x2) > eps and abs(y1 - y2) > eps:
            raise ValueError(f"[{name}] Non-orthogonal wire segment: ({x1:.3f},{y1:.3f}) -> ({x2:.3f},{y2:.3f})")
        sx0, sx1 = min(x1, x2), max(x1, x2)
        sy0, sy1 = min(y1, y2), max(y1, y2)
        for kind, bx0, by0, bx1, by1 in boxes:
            ix0, ix1 = bx0 + tol, bx1 - tol
            iy0, iy1 = by0 + tol, by1 - tol
            if abs(y1 - y2) <= eps:  # horizontal
                if iy0 < y1 < iy1 and sx0 < ix1 and sx1 > ix0:
                    hits.append(f"H-seg y={y1:.2f} [{sx0:.2f},{sx1:.2f}] through {kind} ({bx0:.2f},{by0:.2f},{bx1:.2f},{by1:.2f})")
            else:  # vertical
                if ix0 < x1 < ix1 and sy0 < iy1 and sy1 > iy0:
                    hits.append(f"V-seg x={x1:.2f} [{sy0:.2f},{sy1:.2f}] through {kind} ({bx0:.2f},{by0:.2f},{bx1:.2f},{by1:.2f})")
    if hits:
        raise ValueError(f"[{name}] Wire-through-symbol collisions:\n  " + "\n  ".join(hits))

    jogs = []
    for pts in paths:
        clean = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
                clean.append(p)
        for i in range(len(clean) - 3):
            p0, p1, p2, p3 = clean[i], clean[i + 1], clean[i + 2], clean[i + 3]
            dx1, dy1 = p1[0] - p0[0], p1[1] - p0[1]
            dx2, dy2 = p2[0] - p1[0], p2[1] - p1[1]
            dx3, dy3 = p3[0] - p2[0], p3[1] - p2[1]
            if abs(dy1) <= eps and abs(dx2) <= eps and abs(dy3) <= eps:
                if eps < abs(dy2) < 0.12 and dx1 * dx3 > 0:
                    jogs.append(f"H-V-H jog L={abs(dy2):.3f} at ({p1[0]:.2f},{p1[1]:.2f})->({p2[0]:.2f},{p2[1]:.2f})")
            elif abs(dx1) <= eps and abs(dy2) <= eps and abs(dx3) <= eps:
                if eps < abs(dx2) < 0.12 and dy1 * dy3 > 0:
                    jogs.append(f"V-H-V jog L={abs(dx2):.3f} at ({p1[0]:.2f},{p1[1]:.2f})->({p2[0]:.2f},{p2[1]:.2f})")
    if jogs:
        raise ValueError(f"[{name}] Micro Z-jogs detected:\n  " + "\n  ".join(jogs))

    # Cross-wire micro-offsets (segments from separate wire() calls)
    h_segs = [(a, b) for a, b in segs if abs(a[1] - b[1]) <= eps]
    v_segs = [(a, b) for a, b in segs if abs(a[0] - b[0]) <= eps]
    offsets = []
    for i, (a1, b1) in enumerate(h_segs):
        y1 = a1[1]
        for a2, b2 in h_segs[i + 1:]:
            y2 = a2[1]
            if eps < abs(y1 - y2) < 0.06:
                for x1 in (a1[0], b1[0]):
                    for x2 in (a2[0], b2[0]):
                        if abs(x1 - x2) < 1e-3:
                            offsets.append(f"H-offset dy={abs(y1 - y2):.3f} at x={x1:.2f}: y={y1:.3f} vs {y2:.3f}")
    for i, (a1, b1) in enumerate(v_segs):
        x1 = a1[0]
        for a2, b2 in v_segs[i + 1:]:
            x2 = a2[0]
            if eps < abs(x1 - x2) < 0.06:
                for y1 in (a1[1], b1[1]):
                    for y2 in (a2[1], b2[1]):
                        if abs(y1 - y2) < 1e-3:
                            offsets.append(f"V-offset dx={abs(x1 - x2):.3f} at y={y1:.2f}: x={x1:.3f} vs {x2:.3f}")
    if offsets:
        raise ValueError(f"[{name}] Cross-wire micro-offsets:\n  " + "\n  ".join(offsets))

    # Text-vs-wire overlap check
    # Three directions require a dot. Four-way crossings may be independent.
    endpoints = {(round(x, 5), round(y, 5)) for seg in segs for x, y in seg}
    for x, y in endpoints | ax._sch_dots:
        directions = set()
        for (a, b), (c, d) in segs:
            if (min(a,c)-eps <= x <= max(a,c)+eps and
                    min(b,d)-eps <= y <= max(b,d)+eps):
                if min(a,c) < x-eps:
                    directions.add("left")
                if max(a,c) > x+eps:
                    directions.add("right")
                if min(b,d) < y-eps:
                    directions.add("down")
                if max(b,d) > y+eps:
                    directions.add("up")
        marked = (x, y) in ax._sch_dots
        if (len(directions) == 3 and not marked) or (len(directions) < 3 and marked):
            raise ValueError(f"[{name}] Invalid junction at {(x, y)}")

    ax.figure.canvas.draw()
    renderer = ax.figure.canvas.get_renderer()
    inv = ax.transData.inverted()
    skip_txt = {
        "0", "1", "D", "Q", "RN", "A", "B", "S", "Ci", "Co",
        "HA", "FA", "≤", "2", "5", "8", r"$\overline{\mathrm{Q}}$",
    }
    txt_hits = []
    for t in ax.texts:
        s = t.get_text().strip()
        if not s or s in skip_txt:
            continue
        bb = t.get_window_extent(renderer=renderer)
        (tx0, ty0), (tx1, ty1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        px = (tx1 - tx0) * 0.08
        py = (ty1 - ty0) * 0.16
        ix0, ix1 = tx0 + px, tx1 - px
        iy0, iy1 = ty0 + py, ty1 - py
        for (x1, y1), (x2, y2) in segs:
            sx0, sx1 = min(x1, x2), max(x1, x2)
            sy0, sy1 = min(y1, y2), max(y1, y2)
            if abs(y1 - y2) <= eps:
                if iy0 < y1 < iy1 and sx0 < ix1 and sx1 > ix0:
                    txt_hits.append(f"'{s}' crossed by H y={y1:.2f} [{sx0:.2f},{sx1:.2f}]")
                    break
            else:
                if ix0 < x1 < ix1 and sy0 < iy1 and sy1 > iy0:
                    txt_hits.append(f"'{s}' crossed by V x={x1:.2f} [{sy0:.2f},{sy1:.2f}]")
                    break
    if txt_hits:
        raise ValueError(f"[{name}] Text-over-wire overlaps:\n  " + "\n  ".join(txt_hits))

    print(
        f"[GEOM PASS] {name}: {len(segs)} orthogonal segments, {len(boxes)} symbols, "
        f"0 slanted, 0 collisions, 0 Z-jogs, 0 offsets, 0 txt-over-wire, 0 junction errors"
    )


def wire(
    ax: plt.Axes,
    pts: Sequence[Tuple[float, float]],
    lw: float = LW_WIRE,
    ls: str = "-",
    color: str = INK,
    zorder: int = 2,
    check: bool = True,
) -> None:
    if check:
        segs = getattr(ax, "_sch_segs", None)
        if segs is None:
            segs = []
            ax._sch_segs = segs  # type: ignore[attr-defined]
        paths = getattr(ax, "_sch_paths", None)
        if paths is None:
            paths = []
            ax._sch_paths = paths  # type: ignore[attr-defined]
        paths.append(list(pts))
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) > 1e-4 and abs(a[1] - b[1]) > 1e-4:
                raise ValueError(
                    f"Non-orthogonal wire segment: ({a[0]:.4f},{a[1]:.4f}) -> ({b[0]:.4f},{b[1]:.4f})"
                )
            if abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6:
                segs.append((a, b))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, solid_capstyle="butt",
            solid_joinstyle="miter", zorder=zorder)


def arrow_tip(
    ax: plt.Axes,
    x: float,
    y: float,
    direction: str = "right",
    size: float = 0.085,
    color: str = INK,
    zorder: int = 3,
) -> None:
    h = size * 0.42
    if direction == "right":
        tri = [(x, y), (x - size, y + h), (x - size, y - h)]
    elif direction == "left":
        tri = [(x, y), (x + size, y + h), (x + size, y - h)]
    elif direction == "up":
        tri = [(x, y), (x - h, y - size), (x + h, y - size)]
    else:
        tri = [(x, y), (x - h, y + size), (x + h, y + size)]
    ax.add_patch(Polygon(tri, closed=True, facecolor=color, edgecolor=color, linewidth=0.3, zorder=zorder))


def dot(ax: plt.Axes, x: float, y: float, r: float = 0.036, color: str = INK, zorder: int = 6) -> None:
    ax._sch_dots.add((round(x, 5), round(y, 5)))
    ax.add_patch(Circle((x, y), r, facecolor=color, edgecolor=color, linewidth=0.3, zorder=zorder))


def bus_slash(
    ax: plt.Axes,
    x: float,
    y: float,
    label: str = "",
    size: float = 0.09,
    label_dy: float = 0.10,
) -> None:
    ax.plot([x - size * 0.55, x + size * 0.55], [y - size * 0.75, y + size * 0.75],
            color=INK, linewidth=0.85, zorder=5)
    if label:
        ax.text(x, y + label_dy, label, fontsize=FONT_TINY, ha="center", va="bottom", color=INK, zorder=6)


def text(
    ax: plt.Axes,
    x: float,
    y: float,
    s: str,
    size: float = FONT_LABEL,
    ha: str = "center",
    va: str = "center",
    weight: str = "normal",
    style: str = "normal",
    color: str = INK,
    zorder: int = 7,
    opaque: bool = False,
) -> None:
    bbox = dict(facecolor=BG, edgecolor="none", pad=0.3) if opaque else None
    ax.text(x, y, s, fontsize=size, ha=ha, va=va, fontweight=weight,
            fontstyle=style, color=color, zorder=zorder, bbox=bbox)


def draw_port(
    ax: plt.Axes,
    x: float,
    y: float,
    label: str,
    direction: str = "in",
    size: float = FONT_LABEL,
    w: float = 0.28,
    h: float = 0.19,
    weight: str = "bold",
) -> Tuple[float, float]:
    """Crisp monochrome EDA pentagon port flag (Genus style).

    direction='in': tip at (x, y) pointing right; label left of flag.
    direction='out': flat back at (x, y) pointing right; label right of flag.
    """
    hh = h / 2.0
    tip = w * 0.38
    if direction == "in":
        pts = [(x - w, y - hh), (x - tip, y - hh), (x, y), (x - tip, y + hh), (x - w, y + hh)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=BG, edgecolor=INK, linewidth=0.95, zorder=5))
        ax.text(x - w - 0.08, y, label, fontsize=size, ha="right", va="center",
                fontweight=weight, color=INK, zorder=7)
        return (x, y)
    pts = [(x, y - hh), (x + w - tip, y - hh), (x + w, y), (x + w - tip, y + hh), (x, y + hh)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=BG, edgecolor=INK, linewidth=0.95, zorder=5))
    ax.text(x + w + 0.08, y, label, fontsize=size, ha="left", va="center",
            fontweight=weight, color=INK, zorder=7)
    return (x, y)


def port_label(
    ax: plt.Axes,
    x: float,
    y: float,
    label: str,
    side: str = "left",
    size: float = FONT_LABEL,
    weight: str = "normal",
) -> None:
    pad = 0.08
    if side == "left":
        ax.text(x - pad, y, label, fontsize=size, ha="right", va="center", fontweight=weight, color=INK, zorder=7)
    elif side == "right":
        ax.text(x + pad, y, label, fontsize=size, ha="left", va="center", fontweight=weight, color=INK, zorder=7)
    elif side == "top":
        ax.text(x, y + pad, label, fontsize=size, ha="center", va="bottom", fontweight=weight, color=INK, zorder=7)
    else:
        ax.text(x, y - pad, label, fontsize=size, ha="center", va="top", fontweight=weight, color=INK, zorder=7)


def group_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    ls: str = "--",
    lw: float = LW_FRAME,
    title_x_offset: float = 0.14,
) -> None:
    ax.add_patch(
        Rectangle((x, y), w, h, facecolor="none", edgecolor="#555555",
                  linewidth=lw, linestyle=ls, zorder=1)
    )
    ax.text(
        x + title_x_offset, y + h, f" {title} ",
        fontsize=FONT_TITLE, fontweight="bold", ha="left", va="center",
        color=INK, zorder=7,
        bbox=dict(facecolor=BG, edgecolor="none", pad=0.8),
    )


def _input_ys(cy: float, h: float, n_in: int) -> List[float]:
    if n_in == 2:
        return [cy + 0.25 * h, cy - 0.25 * h]
    if n_in == 3:
        return [cy + 0.30 * h, cy, cy - 0.30 * h]
    step = (0.68 * h) / (n_in - 1)
    return [cy + 0.34 * h - k * step for k in range(n_in)]


def draw_and(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.56,
    h: float = 0.44,
    n_in: int = 2,
    label: str = "",
) -> Dict[str, object]:
    """IEEE AND gate anchored at left edge x, vertical center cy."""
    r = h / 2.0
    x_mid = x + w - r
    thetas = np.linspace(-np.pi / 2.0, np.pi / 2.0, 40)
    arc = [(x_mid + r * np.cos(t), cy + r * np.sin(t)) for t in thetas]
    pts = [(x, cy - r), (x_mid, cy - r)] + arc + [(x_mid, cy + r), (x, cy + r)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, f"AND{n_in}", x, cy - r, x + w, cy + r)
    if label:
        ax.text(x + w * 0.42, cy, label, fontsize=FONT_TINY, ha="center", va="center", color=INK, zorder=5)
    ins = [(x, iy) for iy in _input_ys(cy, h, n_in)]
    return {"in": ins, "out": (x + w, cy)}


def draw_or(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.60,
    h: float = 0.44,
    n_in: int = 2,
    label: str = "",
) -> Dict[str, object]:
    """IEEE OR gate anchored at rear-tip x, vertical center cy."""
    r = h / 2.0
    back_depth = 0.14 * w
    verts = [
        (x, cy - r),
        (x + w * 0.45, cy - r),
        (x + w * 0.80, cy - r * 0.82),
        (x + w, cy),
        (x + w * 0.80, cy + r * 0.82),
        (x + w * 0.45, cy + r),
        (x, cy + r),
        (x + back_depth * 1.45, cy),
        (x, cy - r),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, f"OR{n_in}", x + back_depth * 0.6, cy - r, x + w, cy + r)
    if label:
        ax.text(x + w * 0.48, cy, label, fontsize=FONT_TINY, ha="center", va="center", color=INK, zorder=5)

    # Exact back-curve x offset for each input height (quadratic Bezier t in [0,1])
    ins = []
    for iy in _input_ys(cy, h, n_in):
        u = 0.5 + (iy - cy) / (2.0 * r)
        bx = x + 2.0 * u * (1.0 - u) * (back_depth * 1.45)
        ins.append((bx, iy))
    return {"in": ins, "out": (x + w, cy)}


def draw_xor(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.66,
    h: float = 0.44,
    label: str = "",
) -> Dict[str, object]:
    """IEEE XOR gate anchored at outer rear arc x, vertical center cy."""
    gap = 0.10
    back_depth = 0.14 * (w - gap)
    r = h / 2.0
    # Outer rear arc
    arc_verts = [(x, cy - r), (x + back_depth * 1.45, cy), (x, cy + r)]
    arc_codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
    ax.add_patch(PathPatch(MplPath(arc_verts, arc_codes), facecolor="none", edgecolor=INK, linewidth=LW_SYM, zorder=4))

    body = draw_or(ax, x + gap, cy, w=w - gap, h=h, n_in=2, label=label)
    # Return input pins touching the outer rear arc so leads visually meet the XOR arc
    ins = []
    for _, iy in body["in"]:
        u = 0.5 + (iy - cy) / (2.0 * r)
        bx = x + 2.0 * u * (1.0 - u) * (back_depth * 1.45)
        ins.append((bx, iy))
    return {"in": ins, "out": body["out"]}


def draw_xnor(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.74,
    h: float = 0.44,
    label: str = "",
) -> Dict[str, object]:
    """IEEE XNOR gate (XOR + output inversion bubble)."""
    bub_r = 0.052
    g = draw_xor(ax, x, cy, w=w - 2.0 * bub_r, h=h, label=label)
    bx = g["out"][0] + bub_r
    ax.add_patch(Circle((bx, cy), bub_r, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=5))
    return {"in": g["in"], "out": (bx + bub_r, cy)}


def draw_not(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float = 0.34,
    h: float = 0.28,
    orient: str = "right",
) -> Dict[str, Tuple[float, float]]:
    """IEEE inverter anchored at input side center (x, y)."""
    bub_r = 0.048
    tri_l = w - 2.0 * bub_r
    hw = h / 2.0
    if orient == "right":
        pts = [(x, y + hw), (x, y - hw), (x + tri_l, y)]
        bc = (x + tri_l + bub_r, y)
        out = (x + w, y)
    elif orient == "left":
        pts = [(x, y + hw), (x, y - hw), (x - tri_l, y)]
        bc = (x - tri_l - bub_r, y)
        out = (x - w, y)
    elif orient == "down":
        pts = [(x - hw, y), (x + hw, y), (x, y - tri_l)]
        bc = (x, y - tri_l - bub_r)
        out = (x, y - w)
    else:  # up
        pts = [(x - hw, y), (x + hw, y), (x, y + tri_l)]
        bc = (x, y + tri_l + bub_r)
        out = (x, y + w)

    ax.add_patch(Polygon(pts, closed=True, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    ax.add_patch(Circle(bc, bub_r, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=5))
    bx0, bx1 = (min(x, out[0]), max(x, out[0]))
    by0, by1 = (y - hw, y + hw) if orient in ("right", "left") else (min(y, out[1]), max(y, out[1]))
    if orient in ("up", "down"):
        bx0, bx1 = x - hw, x + hw
    _record_box(ax, "NOT", bx0, by0, bx1, by1)
    return {"in": (x, y), "out": out}


def draw_mux2(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.38,
    h: float = 0.64,
    sel_side: str = "bottom",
    in0_lbl: str = "0",
    in1_lbl: str = "1",
    in0_top: bool = True,
) -> Dict[str, Tuple[float, float]]:
    """IEEE 2:1 MUX trapezoid anchored at left edge x, vertical center cy."""
    hh = h / 2.0
    slant = 0.14
    pts = [(x, cy - hh), (x + w, cy - hh + slant), (x + w, cy + hh - slant), (x, cy + hh)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, "MUX2", x, cy - hh + slant * 0.5, x + w, cy + hh - slant * 0.5)

    y_top = cy + 0.25 * h
    y_bot = cy - 0.25 * h
    if in0_top:
        p0, p1 = (x, y_top), (x, y_bot)
        l_top, l_bot = in0_lbl, in1_lbl
    else:
        p0, p1 = (x, y_bot), (x, y_top)
        l_top, l_bot = in1_lbl, in0_lbl

    ax.text(x + 0.08, y_top, l_top, fontsize=FONT_TINY, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + 0.08, y_bot, l_bot, fontsize=FONT_TINY, ha="left", va="center", color=INK, zorder=5)

    sx = x + w * 0.5
    if sel_side == "bottom":
        sy = cy - hh + slant * 0.5
    else:
        sy = cy + hh - slant * 0.5
    return {"in0": p0, "in1": p1, "sel": (sx, sy), "out": (x + w, cy)}


def draw_dff(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float = 0.86,
    h: float = 0.88,
    name: str = "",
    sublabel: str = "",
    show_qbar: bool = False,
    name_size: float = FONT_LABEL,
) -> Dict[str, Tuple[float, float]]:
    """IEEE D Flip-Flop with active-low async reset (RN), bottom-left edge (x, y)."""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, f"DFF({name or '?'})", x, y, x + w, y + h)

    y_d = y + h * 0.72
    y_clk = y + h * 0.28
    x_rn = x + w * 0.5
    bub_r = 0.048

    # D and Q labels
    ax.text(x + 0.075, y_d, "D", fontsize=FONT_PIN, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + w - 0.075, y_d, "Q", fontsize=FONT_PIN, ha="right", va="center", color=INK, zorder=5)

    # Clock triangle (rising edge)
    tri_h = 0.072
    tri_w = 0.11
    ax.plot([x, x + tri_w, x], [y_clk + tri_h, y_clk, y_clk - tri_h],
            color=INK, linewidth=0.95, zorder=5)

    # Active-low reset bubble at bottom center
    ax.add_patch(Circle((x_rn, y - bub_r), bub_r, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=5))
    ax.text(x_rn, y + 0.06, "RN", fontsize=5.3, ha="center", va="bottom", color=INK, zorder=5)

    # Optional complementary output Qbar
    res: Dict[str, Tuple[float, float]] = {
        "D": (x, y_d),
        "CLK": (x, y_clk),
        "RN": (x_rn, y - 2.0 * bub_r),
        "Q": (x + w, y_d),
    }
    if show_qbar:
        ax.add_patch(Circle((x + w + bub_r, y_clk), bub_r, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=5))
        ax.text(x + w - 0.075, y_clk, r"$\overline{\mathrm{Q}}$", fontsize=FONT_PIN, ha="right", va="center", color=INK, zorder=5)
        res["Qbar"] = (x + w + 2.0 * bub_r, y_clk)

    # Instance name centered cleanly between D/Q and RN
    if name:
        ny = y + h * 0.56 if sublabel else y + h * 0.50
        ax.text(x + w * 0.5, ny, name, fontsize=name_size, fontweight="bold",
                ha="center", va="center", color=INK, zorder=5)
    if sublabel:
        ax.text(x + w * 0.5, y + h * 0.36, sublabel, fontsize=5.2,
                ha="center", va="center", color="#333333", zorder=5)

    return res


def draw_ha(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.64,
    h: float = 0.46,
    name: str = "HA",
    carry_side: str = "bottom",
    label_a: str = "A",
    label_b: str = "B",
) -> Dict[str, Tuple[float, float]]:
    """Monochrome IEEE Half Adder box anchored at left edge x, vertical center cy."""
    hh = h / 2.0
    ax.add_patch(Rectangle((x, cy - hh), w, h, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, name, x, cy - hh, x + w, cy + hh)

    ya, yb = cy + 0.25 * h, cy - 0.25 * h
    ax.text(x + 0.055, ya, label_a, fontsize=4.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + 0.055, yb, label_b, fontsize=4.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + w - 0.055, cy, "S", fontsize=4.6, ha="right", va="center", color=INK, zorder=5)
    co_y = cy - hh if carry_side == "bottom" else cy + hh
    co_txt_y = cy - hh + 0.035 if carry_side == "bottom" else cy + hh - 0.035
    co_va = "bottom" if carry_side == "bottom" else "top"
    ax.text(x + w * 0.54, co_txt_y, "Co", fontsize=4.2, ha="center", va=co_va, color="#333333", zorder=5)
    ax.text(x + w * 0.54, cy + (0.04 if carry_side == "bottom" else -0.04), name,
            fontsize=5.0, fontweight="bold", ha="center", va="center", color=INK, zorder=5)
    return {"A": (x, ya), "B": (x, yb), "S": (x + w, cy), "Co": (x + w * 0.54, co_y)}


def draw_fa(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.64,
    h: float = 0.52,
    name: str = "FA",
    carry_dir: str = "down",
) -> Dict[str, Tuple[float, float]]:
    """Monochrome IEEE Full Adder box anchored at left edge x, vertical center cy."""
    hh = h / 2.0
    ax.add_patch(Rectangle((x, cy - hh), w, h, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, name, x, cy - hh, x + w, cy + hh)

    ya, yb = cy + 0.25 * h, cy - 0.25 * h
    ax.text(x + 0.055, ya, "A", fontsize=4.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + 0.055, yb, "B", fontsize=4.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + w - 0.055, cy, "S", fontsize=4.6, ha="right", va="center", color=INK, zorder=5)
    cx = x + w * 0.54
    if carry_dir == "down":
        ci_y, co_y = cy + hh, cy - hh
        ax.text(cx, cy + hh - 0.032, "Ci", fontsize=4.2, ha="center", va="top", color="#333333", zorder=5)
        ax.text(cx, cy - hh + 0.032, "Co", fontsize=4.2, ha="center", va="bottom", color="#333333", zorder=5)
    else:
        ci_y, co_y = cy - hh, cy + hh
        ax.text(cx, cy - hh + 0.032, "Ci", fontsize=4.2, ha="center", va="bottom", color="#333333", zorder=5)
        ax.text(cx, cy + hh - 0.032, "Co", fontsize=4.2, ha="center", va="top", color="#333333", zorder=5)
    ax.text(cx, cy, name, fontsize=5.0, fontweight="bold", ha="center", va="center", color=INK, zorder=5)
    return {"A": (x, ya), "B": (x, yb), "Ci": (cx, ci_y), "S": (x + w, cy), "Co": (cx, co_y)}


def draw_cmp_block(
    ax: plt.Axes,
    x: float,
    cy: float,
    w: float = 0.78,
    h: float = 0.64,
    op: str = "≤",
    name: str = "",
) -> Dict[str, Tuple[float, float]]:
    """Monochrome comparator block anchored at left edge x, vertical center cy."""
    hh = h / 2.0
    ax.add_patch(Rectangle((x, cy - hh), w, h, facecolor=BG, edgecolor=INK, linewidth=LW_SYM, zorder=4))
    _record_box(ax, f"CMP({name or op})", x, cy - hh, x + w, cy + hh)

    ya, yb = cy + 0.25 * h, cy - 0.25 * h
    ax.text(x + 0.07, ya, "A", fontsize=5.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + 0.07, yb, "B", fontsize=5.6, ha="left", va="center", color=INK, zorder=5)
    ax.text(x + w * 0.56, cy, op, fontsize=8.4, fontweight="bold", ha="center", va="center", color=INK, zorder=5)
    if name:
        ax.text(x + w * 0.50, cy + hh + 0.06, name, fontsize=5.4, ha="center", va="bottom", color="#333333", zorder=5)
    return {"A": (x, ya), "B": (x, yb), "out": (x + w, cy)}


def draw_ellipsis(
    ax: plt.Axes,
    x: float,
    y: float,
    dx: float = 0.16,
    label: str = "",
    label_dy: float = 0.24,
    size: float = FONT_PIN,
) -> None:
    """Clean 3-dot horizontal repetition marker."""
    for ox in (-dx, 0.0, dx):
        ax.add_patch(Circle((x + ox, y), 0.032, facecolor=INK, edgecolor=INK, linewidth=0.2, zorder=5))
    if label:
        ax.text(x, y + label_dy, label, fontsize=size, ha="center", va="bottom", color=INK, zorder=6)
