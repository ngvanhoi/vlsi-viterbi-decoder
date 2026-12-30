"""Generate the remaining 5 monochrome IEEE/ANSI gate-level schematics (Baseline 5-bit RTL):

  - report/diagrams/preview_bmu_gate.png          (bmu full module)
  - report/diagrams/preview_acsu_node_gate.png    (acsu 1 representative 5-bit ACS node)
  - report/diagrams/preview_smu_re_gate.png       (smu_re 4-state x bit-slice [0, 1, ..., 7])
  - report/diagrams/preview_min_sel_top_gate.png  (min_selector 2-level tree & MUX)
  - report/diagrams/preview_min_sel_cmp5_gate.png (min_selector 5-bit <= comparator)

All schematics enforce:
  - Python equation tests based on v8-5bit-pnr, independent of the drawing
  - 100% strictly orthogonal wires (0 slanted segments)
  - 0 wire-through-symbol collisions
  - Strictly monochrome (#000000 on #FFFFFF, zero color fills, no opaque label holes)
"""

from __future__ import annotations

from itertools import product
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ieee_schematic as sch

OUT_DIR = Path(__file__).resolve().parents[1] / "diagrams"


def verify_all_gate_equations() -> None:
    """Check Python equations for the V1 datapath. No netlist is extracted."""
    if not __debug__:
        raise RuntimeError("Equation checks require assertions")
    # 1. BMU (all 4 rx_pair combinations)
    for rx_pair in range(4):
        rx1 = (rx_pair >> 1) & 1
        rx2 = rx_pair & 1
        s = rx1 ^ rx2
        bm = {
            "00": ((rx1 & rx2) << 1) | s,
            "01": ((rx1 & (1 - rx2)) << 1) | (1 - s),
            "10": (((1 - rx1) & rx2) << 1) | (1 - s),
            "11": (((1 - rx1) & (1 - rx2)) << 1) | s,
        }
        for key, val in bm.items():
            exp = ((rx1 ^ int(key[0])) + (rx2 ^ int(key[1])))
            assert val == exp, (rx_pair, key, val, exp)

    # 2. ACSU 5-bit adder (HA0 -> FA1 -> HA2 -> HA3 -> XOR4) + bit-sliced > comparator
    for pm in range(32):
        for bm in range(4):
            p = [(pm >> k) & 1 for k in range(5)]
            b0, b1 = bm & 1, (bm >> 1) & 1
            s0 = p[0] ^ b0
            c1 = p[0] & b0
            s1 = p[1] ^ b1 ^ c1
            c2 = (p[1] & b1) | (c1 & (p[1] ^ b1))
            s2 = p[2] ^ c2
            c3 = p[2] & c2
            s3 = p[3] ^ c3
            c4 = p[3] & c3
            s4 = p[4] ^ c4
            res = s0 | (s1 << 1) | (s2 << 2) | (s3 << 3) | (s4 << 4)
            assert res == ((pm + bm) & 0x1F)

    for a in range(32):
        for b in range(32):
            gt = 0
            for k in range(5):
                ak, bk = (a >> k) & 1, (b >> k) & 1
                if ak ^ bk:
                    gt = ak
            assert gt == (1 if a > b else 0)

            assert (b if gt else a) == min(a, b)
    for old, new, row in product(range(32), range(32), range(4)):
        for rstn, init, en in product(range(2), repeat=3):
            mux = new if en else old
            q = (int(row != 0) << 4 if init else mux) if rstn else 0
            assert q == (0 if not rstn else (0, 16, 16, 16)[row] if init else new if en else old)

    # 3. SMU Register Exchange
    for surv in range(16):
        for init in (0, 1):
            for en in (0, 1):
                hs = [0xA5, 0x5A, 0x3C, 0xC3]
                sd = [(surv >> k) & 1 for k in range(4)]
                rtl = [
                    0 if init else (((hs[1] if sd[0] else hs[0]) << 1) & 0xFF if en else hs[0]),
                    0 if init else (((hs[3] if sd[1] else hs[2]) << 1) & 0xFF if en else hs[1]),
                    0 if init else ((((hs[1] if sd[2] else hs[0]) << 1) | 1) & 0xFF if en else hs[2]),
                    0 if init else ((((hs[3] if sd[3] else hs[2]) << 1) | 1) & 0xFF if en else hs[3]),
                ]
                for row in range(4):
                    const_b = 1 if row >= 2 else 0
                    src_a, src_b = (hs[0], hs[1]) if row in (0, 2) else (hs[2], hs[3])
                    # bit 0
                    m0 = const_b if en else (hs[row] & 1)
                    d0 = (1 - init) & m0
                    assert d0 == (rtl[row] & 1)
                    # bits 1..7
                    for k in range(1, 8):
                        pk = ((src_b if sd[row] else src_a) >> (k - 1)) & 1
                        mk = pk if en else ((hs[row] >> k) & 1)
                        dk = (1 - init) & mk
                        assert dk == ((rtl[row] >> k) & 1)

    for a, b, sel, bit in product(range(256), range(256), range(2), range(2)):
        data = bit
        for k in range(1, 8):
            data |= (((b if sel else a) >> (k - 1)) & 1) << k
        assert data == (((a, b)[sel] << 1) | bit) & 255
    for rstn, init, en, old, new in product(range(2), repeat=5):
        assert (rstn & (1 - init) & (new if en else old)) == (0 if not rstn or init else new if en else old)

    # 4. min_selector 5-bit <= comparator (all 32x32 = 1024 pairs)
    for a in range(32):
        for b in range(32):
            ak = [(a >> k) & 1 for k in range(5)]
            bk = [(b >> k) & 1 for k in range(5)]
            eq = [1 - (ak[k] ^ bk[k]) for k in range(5)]
            lt = [(1 - ak[k]) & bk[k] for k in range(5)]
            t3 = eq[4] & lt[3]
            t2 = eq[4] & eq[3] & lt[2]
            t1 = eq[4] & eq[3] & eq[2] & lt[1]
            t0 = eq[4] & eq[3] & eq[2] & eq[1] & lt[0]
            eq_all = eq[4] & eq[3] & eq[2] & eq[1] & eq[0]
            le_out = lt[4] | t3 | t2 | t1 | t0 | eq_all
            assert le_out == (1 if a <= b else 0)

    # Compare both selection stages with the first minimum, including ties.
    for pm in product(range(32), repeat=4):
        a, b, c, d = pm
        ab, cd = a <= b, c <= d
        best = int(not ab) if (a if ab else b) <= (c if cd else d) else 2 + int(not cd)
        lo, hi = (1, 3) if best & 1 else (0, 2)
        assert (hi if best & 2 else lo) == pm.index(min(pm))
    print("[EQUATION PASS] BMU, ACS, SMU, comparator and 32^4 PM tuples (Python model only)")


def concat2(ax, x, y, dy):
    """Two isolated scalar inputs, bit 1 above bit 0."""
    ax.add_patch(sch.Rectangle((x, y-dy-0.12), 0.48, 2*dy+0.24,
                               facecolor=sch.BG, edgecolor=sch.INK, zorder=4))
    for bit, offset in ((1, dy), (0, -dy)):
        sch.text(ax, x+0.24, y+offset, f"[{bit}]", size=6)
    return (x+0.48, y)


def draw_bmu_gate() -> Path:
    """Monochrome IEEE gate-level schematic of Baseline bmu.v."""
    fig, ax = sch.create_schematic(7.4, 3.75, (-1.85, 8.95), (-0.30, 4.92))

    # Left input ports (y_rx1 aligned to xor_s.in[0][1] = 4.34 + 0.11 = 4.45)
    y_rx1, y_rx2 = 4.45, 3.74
    p_rx1 = sch.draw_port(ax, -0.05, y_rx1, "rx1 (rx_pair[1])", direction="in", size=6.8)
    p_rx2 = sch.draw_port(ax, -0.05, y_rx2, "rx2 (rx_pair[0])", direction="in", size=6.8)

    # Inverters producing ~rx1, ~rx2
    not_rx1 = sch.draw_not(ax, 0.86, 4.14, w=0.34, h=0.25)
    not_rx2 = sch.draw_not(ax, 0.86, 3.42, w=0.34, h=0.25)

    # 4 crisp vertical rails: [rx1, ~rx1, rx2, ~rx2]
    x_r1, x_r1n, x_r2, x_r2n = 1.66, 2.02, 2.38, 2.74

    # Gate column
    xor_s = sch.draw_xor(ax, 3.40, 4.34, w=0.64, h=0.44)
    not_s = sch.draw_not(ax, 4.62, 3.82, w=0.34, h=0.25)

    # 4 AND2 gates generating bm_XX[1]
    ys_bm = [2.96, 2.08, 1.20, 0.32]
    and_bms = [sch.draw_and(ax, 3.40, yb + 0.11, w=0.56, h=0.40) for yb in ys_bm]

    # Connect rx1, rx2 -> NOTs & vertical rails
    sch.wire(ax, [p_rx1, (x_r1, y_rx1)])
    sch.dot(ax, 0.56, y_rx1)
    sch.wire(ax, [(0.56, y_rx1), (0.56, 4.14), not_rx1["in"]])
    sch.wire(ax, [not_rx1["out"], (x_r1n, 4.14)])

    sch.wire(ax, [p_rx2, (x_r2, y_rx2)])
    sch.dot(ax, 0.56, y_rx2)
    sch.wire(ax, [(0.56, y_rx2), (0.56, 3.42), not_rx2["in"]])
    sch.wire(ax, [not_rx2["out"], (x_r2n, 3.42)])

    # Vertical rails terminating cleanly at lowest tap dot
    sch.wire(ax, [(x_r1, and_bms[1]["in"][0][1]), (x_r1, y_rx1)])
    sch.wire(ax, [(x_r1n, and_bms[3]["in"][0][1]), (x_r1n, 4.14)])
    sch.wire(ax, [(x_r2, and_bms[2]["in"][1][1]), (x_r2, xor_s["in"][1][1])])
    sch.wire(ax, [(x_r2n, and_bms[3]["in"][1][1]), (x_r2n, 3.42)])

    # Rail headers above top endpoints
    sch.text(ax, x_r1, y_rx1 + 0.10, "rx1", size=5.5, va="bottom")
    sch.text(ax, x_r1n, 4.14 + 0.10, r"$\overline{\mathrm{rx1}}$", size=5.5, va="bottom")
    sch.text(ax, x_r2n, 3.42 + 0.10, r"$\overline{\mathrm{rx2}}$", size=5.5, va="bottom")

    # XOR inputs: rx1, rx2
    sch.wire(ax, [(x_r1, xor_s["in"][0][1]), xor_s["in"][0]])
    sch.dot(ax, x_r1, xor_s["in"][0][1])
    sch.wire(ax, [(x_r2, xor_s["in"][1][1]), xor_s["in"][1]])
    sch.dot(ax, x_r2, y_rx2)

    # AND inputs: bm_00 (rx1&rx2), bm_01 (rx1&~rx2), bm_10 (~rx1&rx2), bm_11 (~rx1&~rx2)
    taps = [
        (x_r1, x_r2),
        (x_r1, x_r2n),
        (x_r1n, x_r2),
        (x_r1n, x_r2n),
    ]
    for idx, (tx0, tx1) in enumerate(taps):
        g = and_bms[idx]
        sch.wire(ax, [(tx0, g["in"][0][1]), g["in"][0]])
        sch.wire(ax, [(tx1, g["in"][1][1]), g["in"][1]])
        # Add dot if NOT the bottom termination of that rail
        if (idx == 0) or (idx == 2):
            sch.dot(ax, tx0, g["in"][0][1])
        if idx == 0:
            sch.dot(ax, tx1, g["in"][1][1])
        if idx == 1:
            sch.dot(ax, tx1, g["in"][1][1])

    # s and ~s vertical rails (right of AND gates)
    x_s, x_sn = 5.42, 5.82
    y_s = xor_s["out"][1]
    sch.wire(ax, [xor_s["out"], (x_s, y_s)])
    sch.dot(ax, 4.32, y_s)
    sch.wire(ax, [(4.32, y_s), (4.32, 3.82), not_s["in"]])
    sch.wire(ax, [not_s["out"], (x_sn, 3.82)])

    # Output LSB wiring: bm_00[0]=s, bm_01[0]=~s, bm_10[0]=~s, bm_11[0]=s
    lsb_sources = [x_s, x_sn, x_sn, x_s]
    sch.wire(ax, [(x_s, ys_bm[3] - 0.11), (x_s, y_s)])
    sch.wire(ax, [(x_sn, ys_bm[2] - 0.11), (x_sn, 3.82)])
    sch.text(ax, x_s, y_s + 0.10, "s", size=5.8, va="bottom", weight="bold")
    sch.text(ax, x_sn, 3.82 + 0.10, r"$\overline{\mathrm{s}}$", size=5.8, va="bottom", weight="bold")

    # Orthogonal 2-bit bus merge + EDA right output ports
    bm_names = ["bm_00[1:0]", "bm_01[1:0]", "bm_10[1:0]", "bm_11[1:0]"]
    x_merge = 6.08
    for idx, yb in enumerate(ys_bm):
        y_msb = and_bms[idx]["out"][1]
        y_lsb = yb - 0.11
        sx = lsb_sources[idx]
        # MSB straight to merge column
        sch.wire(ax, [and_bms[idx]["out"], (x_merge, y_msb)])
        # LSB straight to merge column
        sch.wire(ax, [(sx, y_lsb), (x_merge, y_lsb)])
        if idx in (0, 1):
            sch.dot(ax, sx, y_lsb)
        # Combined 2-bit bus -> right port
        sch.wire(ax, [concat2(ax, x_merge, yb, 0.11), (7.12, yb)], lw=1.25)
        sch.bus_slash(ax, 6.75, yb, "2", label_dy=0.10)
        sch.draw_port(ax, 7.12, yb, bm_names[idx], direction="out", size=7.0)

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "bmu_gate")
    out = OUT_DIR / "preview_bmu_gate.png"
    sch.save_schematic(fig, out)
    return out


def draw_acsu_node_gate() -> Path:
    """Representative 5-bit ACS node (Baseline acsu.v): HA/FA adders -> bit-slice > cmp -> MUX/DFF."""
    fig, ax = sch.create_schematic(7.9, 4.75, (-1.35, 14.20), (-0.96, 6.86))

    # Column titles
    sch.text(ax, 1.50, 6.58, "5-bit Adders A & B", size=6.8, weight="bold", color="#333333")
    sch.text(ax, 5.46, 6.58, "Comparator (sum_a > sum_b)", size=6.8, weight="bold", color="#333333")
    sch.text(ax, 10.10, 6.58, "Select & State Register (5 DFF)", size=6.8, weight="bold", color="#333333")

    # 5 bit rows: bit 0 at TOP, bit 4 at BOTTOM so carry & comparator cascade flow straight DOWN!
    ys_bit = [5.52, 4.28, 3.04, 1.80, 0.56]

    # Global bottom control/clock/reset rails
    y_en_rail = -0.06
    y_init_rail = -0.30
    y_clk_rail = -0.54
    y_rst_rail = -0.78

    x_en_bus = 8.48
    x_init_bus = 9.56
    x_clk_bus = 10.94
    x_rn_bus = 12.56

    for ry, rlbl, rx_end in (
        (y_en_rail, "en", x_en_bus),
        (y_init_rail, "init", x_init_bus),
        (y_clk_rail, "clk", x_clk_bus),
        (y_rst_rail, "rstn", x_rn_bus),
    ):
        p = sch.draw_port(ax, -0.05, ry, rlbl, direction="in", size=6.8)
        sch.wire(ax, [p, (rx_end, ry)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    # Col 1: Branch A adder (x=0.45) and Branch B adder (x=2.12)
    def _build_adder(x0: float, pm_lbl: str, bm_lbl: str) -> list:
        sums = []
        prev_co = None
        for k, y_b in enumerate(ys_bit):
            if k == 0:
                blk = sch.draw_ha(ax, x0, y_b, w=0.64, h=0.46, name="HA", carry_side="bottom")
                sch.wire(ax, [(x0 - 0.16, blk["A"][1]), blk["A"]])
                sch.text(ax, x0 - 0.20, blk["A"][1], f"{pm_lbl}[0]", size=4.6, ha="right")
                sch.wire(ax, [(x0 - 0.16, blk["B"][1]), blk["B"]])
                sch.text(ax, x0 - 0.20, blk["B"][1], f"{bm_lbl}[0]", size=4.6, ha="right")
                sums.append(blk["S"])
                prev_co = blk["Co"]
            elif k == 1:
                blk = sch.draw_fa(ax, x0, y_b, w=0.64, h=0.52, name="FA", carry_dir="down")
                sch.wire(ax, [prev_co, blk["Ci"]], lw=1.05)
                sch.wire(ax, [(x0 - 0.16, blk["A"][1]), blk["A"]])
                sch.text(ax, x0 - 0.20, blk["A"][1], f"{pm_lbl}[1]", size=4.6, ha="right")
                sch.wire(ax, [(x0 - 0.16, blk["B"][1]), blk["B"]])
                sch.text(ax, x0 - 0.20, blk["B"][1], f"{bm_lbl}[1]", size=4.6, ha="right")
                sums.append(blk["S"])
                prev_co = blk["Co"]
            elif k in (2, 3):
                blk = sch.draw_ha(ax, x0, y_b, w=0.64, h=0.46, name="HA", carry_side="bottom",
                                  label_a="Ci", label_b="A")
                sch.wire(ax, [prev_co, (prev_co[0], blk["A"][1] + 0.13),
                              (x0 - 0.14, blk["A"][1] + 0.13), (x0 - 0.14, blk["A"][1]), blk["A"]], lw=1.05)
                sch.wire(ax, [(x0 - 0.16, blk["B"][1]), blk["B"]])
                sch.text(ax, x0 - 0.20, blk["B"][1], f"{pm_lbl}[{k}]", size=4.6, ha="right")
                sums.append(blk["S"])
                prev_co = blk["Co"]
            else:
                xg = sch.draw_xor(ax, x0, y_b, w=0.64, h=0.42)
                sch.wire(ax, [prev_co, (prev_co[0], xg["in"][0][1] + 0.15),
                              (x0 - 0.14, xg["in"][0][1] + 0.15), (x0 - 0.14, xg["in"][0][1]), xg["in"][0]], lw=1.05)
                sch.wire(ax, [(x0 - 0.16, xg["in"][1][1]), xg["in"][1]])
                sch.text(ax, x0 - 0.20, xg["in"][1][1], f"{pm_lbl}[4]", size=4.6, ha="right")
                sums.append(xg["out"])
        return sums

    sum_a = _build_adder(0.06, "pa", "ba")
    sum_b = _build_adder(2.14, "pb", "bb")

    # Col 2: Bit-sliced comparator (sum_a > sum_b)
    x_xor = 4.10
    x_mcmp = 5.30
    x_msel = 7.46
    x_surv_bus = 8.04  # RIGHT of m_sel — ZERO crossing over sa[k]/sb[k] labels!
    x_men = 8.76
    x_minit = 9.98
    x_dff = 11.16
    w_dff = 0.92
    h_dff = 0.74

    prev_gt = None
    surv_pin = None
    sel_muxes, en_muxes, init_muxes, dffs = [], [], [], []

    for k, y_b in enumerate(ys_bit):
        dff = sch.draw_dff(ax, x_dff, y_b - 0.72 * h_dff, w=w_dff, h=h_dff, name=f"pm[{k}]", name_size=6.2)
        m_init = sch.draw_mux2(ax, x_minit, dff["D"][1], w=0.34, h=0.52,
                               sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        m_en = sch.draw_mux2(ax, x_men, m_init["in0"][1], w=0.34, h=0.52,
                             sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        m_sel = sch.draw_mux2(ax, x_msel, m_en["in1"][1], w=0.34, h=0.52,
                              sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        sel_muxes.append(m_sel)
        en_muxes.append(m_en)
        init_muxes.append(m_init)
        dffs.append(dff)

        sch.wire(ax, [m_sel["out"], m_en["in1"]])
        sch.wire(ax, [m_en["out"], m_init["in0"]])
        sch.wire(ax, [m_init["out"], dff["D"]])

        sch.wire(ax, [dff["Q"], (13.06, dff["Q"][1])])
        sch.draw_port(ax, 13.06, dff["Q"][1], f"pm[{k}]", direction="out", size=6.2)
        qx_hold = dff["Q"][0] + 0.16
        y_hold = max(dff["Q"][1], m_en["in0"][1]) + 0.24
        sch.dot(ax, qx_hold, dff["Q"][1])
        sch.wire(ax, [(qx_hold, dff["Q"][1]), (qx_hold, y_hold),
                      (x_men - 0.14, y_hold), (x_men - 0.14, m_en["in0"][1]), m_en["in0"]])

        iv_lbl = "init_b4" if k == 4 else "1'b0"
        iv_x = m_init["in1"][0] - 0.10
        sch.wire(ax, [(iv_x, m_init["in1"][1] - 0.18), (iv_x, m_init["in1"][1]), m_init["in1"]])
        sch.text(ax, iv_x - 0.04, m_init["in1"][1] - 0.31, iv_lbl, size=4.6, ha="left")

        y_sel_t = m_sel["sel"][1] - 0.10
        y_en_t = m_en["sel"][1] - 0.10
        y_in_t = m_init["sel"][1] - 0.10
        y_rn_t = dff["RN"][1] - 0.10
        sch.wire(ax, [(x_surv_bus, y_sel_t), (m_sel["sel"][0], y_sel_t), m_sel["sel"]])
        sch.wire(ax, [(x_en_bus, y_en_t), (m_en["sel"][0], y_en_t), m_en["sel"]])
        sch.wire(ax, [(x_init_bus, y_in_t), (m_init["sel"][0], y_in_t), m_init["sel"]])
        sch.wire(ax, [(x_clk_bus, dff["CLK"][1]), dff["CLK"]])
        sch.wire(ax, [(x_rn_bus, y_rn_t), (dff["RN"][0], y_rn_t), dff["RN"]])
        if k > 0:
            sch.dot(ax, x_en_bus, y_en_t)
            sch.dot(ax, x_init_bus, y_in_t)
            sch.dot(ax, x_clk_bus, dff["CLK"][1])
            sch.dot(ax, x_rn_bus, y_rn_t)
        sch.dot(ax, x_surv_bus, y_sel_t)

        # Col 2: Bit-sliced comparator (sum_a[k] ^ sum_b[k]) -> MUX_cmp.sel
        m_cmp = sch.draw_mux2(ax, x_mcmp, y_b, w=0.34, h=0.50,
                              sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        xor_c = sch.draw_xor(ax, x_xor, y_b - 0.36, w=0.58, h=0.38)
        sch.wire(ax, [xor_c["out"], (x_mcmp + 0.17, xor_c["out"][1]), m_cmp["sel"]])

        sch.wire(ax, [sum_a[k], (sum_a[k][0] + 0.15, sum_a[k][1])])
        sch.text(ax, sum_a[k][0] + 0.19, sum_a[k][1], f"sa[{k}]", size=4.5, ha="left")
        sch.wire(ax, [sum_b[k], (sum_b[k][0] + 0.15, sum_b[k][1])])
        sch.text(ax, sum_b[k][0] + 0.19, sum_b[k][1], f"sb[{k}]", size=4.5, ha="left")

        sch.wire(ax, [(x_xor - 0.16, xor_c["in"][0][1]), xor_c["in"][0]])
        sch.text(ax, x_xor - 0.20, xor_c["in"][0][1], f"sa[{k}]", size=4.5, ha="right")
        sch.wire(ax, [(x_xor - 0.16, xor_c["in"][1][1]), xor_c["in"][1]])
        sch.text(ax, x_xor - 0.20, xor_c["in"][1][1], f"sb[{k}]", size=4.5, ha="right")

        sch.wire(ax, [(x_mcmp - 0.16, m_cmp["in1"][1]), m_cmp["in1"]])
        sch.text(ax, x_mcmp - 0.18, m_cmp["in1"][1], f"sa[{k}]", size=4.3, ha="right", va="center")

        if k == 0:
            sch.wire(ax, [(x_mcmp - 0.16, m_cmp["in0"][1]), m_cmp["in0"]])
            sch.text(ax, x_mcmp - 0.20, m_cmp["in0"][1], "1'b0", size=4.5, ha="right")
        else:
            x_cas = x_mcmp + 0.56
            y_mid = (prev_gt[1] + m_cmp["in0"][1]) * 0.5
            sch.wire(ax, [prev_gt, (x_cas, prev_gt[1]), (x_cas, y_mid),
                          (x_mcmp - 0.14, y_mid), (x_mcmp - 0.14, m_cmp["in0"][1]), m_cmp["in0"]])
        prev_gt = m_cmp["out"]

        sch.wire(ax, [(x_msel - 0.18, m_sel["in0"][1]), m_sel["in0"]])
        sch.text(ax, x_msel - 0.22, m_sel["in0"][1], f"sa[{k}]", size=4.5, ha="right")
        sch.wire(ax, [(x_msel - 0.18, m_sel["in1"][1]), m_sel["in1"]])
        sch.text(ax, x_msel - 0.22, m_sel["in1"][1], f"sb[{k}]", size=4.5, ha="right")

        if k == 4:
            surv_pin = prev_gt

    # Connect comparator output (bit 4) -> route cleanly BELOW m_sel[4] -> vertical surv_dec bus
    y_surv_out = 6.20
    y_surv_bot = 0.14
    sch.wire(ax, [surv_pin, (6.02, surv_pin[1]), (6.02, y_surv_bot), (x_surv_bus, y_surv_bot)])
    sch.wire(ax, [(x_surv_bus, y_surv_bot), (x_surv_bus, y_surv_out), (13.06, y_surv_out)])
    sch.draw_port(ax, 13.06, y_surv_out, "surv_dec", direction="out", size=6.8)

    sch.wire(ax, [(x_en_bus, y_en_rail), (x_en_bus, en_muxes[0]["sel"][1] - 0.10)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
    sch.wire(ax, [(x_init_bus, y_init_rail), (x_init_bus, init_muxes[0]["sel"][1] - 0.10)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
    sch.wire(ax, [(x_clk_bus, y_clk_rail), (x_clk_bus, dffs[0]["CLK"][1])], lw=sch.LW_CTRL, color=sch.INK_CTRL)
    sch.wire(ax, [(x_rn_bus, y_rst_rail), (x_rn_bus, dffs[0]["RN"][1] - 0.10)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "acsu_node_gate")
    out = OUT_DIR / "preview_acsu_node_gate.png"
    sch.save_schematic(fig, out)
    return out


def draw_smu_re_gate() -> Path:
    """Monochrome IEEE bit-slice schematic of Baseline smu_re.v (4 rows x bits [0, 1, ..., 7])."""
    fig, ax = sch.create_schematic(7.9, 4.55, (-1.15, 13.55), (-1.04, 6.22))
    sch.text(ax, 1.55, 5.92, "bit[0] (inject state bit)", size=6.6, weight="bold", color="#333333")
    sch.text(ax, 5.65, 5.92, "bit[1] (butterfly exchange)", size=6.6, weight="bold", color="#333333")
    sch.text(ax, 10.65, 5.92, "bit[7] (MSB output)", size=6.6, weight="bold", color="#333333")

    # 4 state rows: S00 (top) -> S11 (bottom)
    ys_row = [4.92, 3.54, 2.16, 0.78]
    st_names = ["S00", "S01", "S10", "S11"]
    h_dff = 0.74
    w_dff = 0.88

    # Column X coordinates
    c0_men, c0_and, c0_dff = 0.68, 1.62, 2.38
    c1_ms, c1_men, c1_and, c1_dff = 4.62, 5.34, 6.26, 7.02
    c7_ms, c7_men, c7_and, c7_dff = 9.48, 10.20, 11.12, 11.88

    # Bottom flat parallel rails: init -> NOT(~init), en, clk, rstn
    y_init, y_en, y_clk, y_rst = -0.16, -0.40, -0.64, -0.88
    p_in = sch.draw_port(ax, -0.05, y_init, "init", direction="in", size=6.8)
    not_init = sch.draw_not(ax, 0.56, y_init, w=0.34, h=0.24)
    sch.wire(ax, [p_in, not_init["in"]])
    sch.wire(ax, [not_init["out"], (c7_and - 0.20, y_init)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
    sch.text(ax, 0.94, y_init + 0.08, r"$\overline{\mathrm{init}}$", size=4.8, va="bottom")

    x_end_en = (c7_men + 0.32 + c7_and) * 0.5 - 0.10
    for ry, rlbl, x_end in (
        (y_en, "en", x_end_en),
        (y_clk, "clk", c7_dff - 0.14),
        (y_rst, "rstn", c7_dff + w_dff + 0.26),
    ):
        p = sch.draw_port(ax, -0.05, ry, rlbl, direction="in", size=6.8)
        sch.wire(ax, [p, (x_end, ry)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    # Helper to draw one bit-slice stage (c0 has no MUX_surv)
    q0_pins = []
    q1_pins = []
    for r_idx, (y_d, st) in enumerate(zip(ys_row, st_names)):
        # ---------- bit[0] ----------
        d0 = sch.draw_dff(ax, c0_dff, y_d - 0.72 * h_dff, w=w_dff, h=h_dff, name=f"h{st[1:]}[0]", name_size=5.4)
        a0 = sch.draw_and(ax, c0_and, y_d, w=0.46, h=0.36)
        m0 = sch.draw_mux2(ax, c0_men, a0["in"][0][1], w=0.32, h=0.48,
                           sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        sch.wire(ax, [m0["out"], a0["in"][0]])
        sch.wire(ax, [a0["out"], d0["D"]])
        q0_pins.append(d0["Q"])

        # Constant state bit: 1'b0 for S00/S01, 1'b1 for S10/S11 (not a module input port)
        cb = "1'b1" if r_idx >= 2 else "1'b0"
        sch.wire(ax, [(0.34, m0["in1"][1]), m0["in1"]])
        sch.text(ax, 0.28, m0["in1"][1], cb, size=5.4, ha="right")
        sch.text(ax, -0.32, y_d, st, size=6.6, ha="right", weight="bold")

        # Hold loop Q[0] -> m0.in0
        qh0 = d0["Q"][0] + 0.14
        yl0 = max(d0["Q"][1], m0["in0"][1]) + 0.24
        sch.wire(ax, [d0["Q"], (qh0, d0["Q"][1])])
        sch.dot(ax, qh0, d0["Q"][1])
        sch.wire(ax, [(qh0, d0["Q"][1]), (qh0, yl0), (c0_men - 0.14, yl0), (c0_men - 0.14, m0["in0"][1]), m0["in0"]])

        # ---------- bit[1] ----------
        d1 = sch.draw_dff(ax, c1_dff, y_d - 0.72 * h_dff, w=w_dff, h=h_dff, name=f"h{st[1:]}[1]", name_size=5.4)
        a1 = sch.draw_and(ax, c1_and, y_d, w=0.46, h=0.36)
        m1_en = sch.draw_mux2(ax, c1_men, a1["in"][0][1], w=0.32, h=0.48,
                              sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        m1_s = sch.draw_mux2(ax, c1_ms, m1_en["in1"][1], w=0.32, h=0.48,
                             sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        sch.wire(ax, [m1_s["out"], m1_en["in1"]])
        sch.wire(ax, [m1_en["out"], a1["in"][0]])
        sch.wire(ax, [a1["out"], d1["D"]])
        q1_pins.append(d1["Q"])

        # Hold loop Q[1] -> m1_en.in0
        qh1 = d1["Q"][0] + 0.14
        yl1 = max(d1["Q"][1], m1_en["in0"][1]) + 0.24
        sch.wire(ax, [d1["Q"], (qh1, d1["Q"][1])])
        sch.dot(ax, qh1, d1["Q"][1])
        sch.wire(ax, [(qh1, d1["Q"][1]), (qh1, yl1), (c1_men - 0.14, yl1), (c1_men - 0.14, m1_en["in0"][1]), m1_en["in0"]])

        # surv_dec[r_idx] stub on m1_s.sel
        sch.wire(ax, [(m1_s["sel"][0], m1_s["sel"][1] - 0.16), m1_s["sel"]])
        sch.text(ax, m1_s["sel"][0], m1_s["sel"][1] - 0.29, f"sd[{r_idx}]", size=4.6)

        # ---------- Ellipsis (bits 2..6) ----------
        sch.wire(ax, [d1["Q"], (8.10, d1["Q"][1])])
        sch.draw_ellipsis(ax, 8.46, d1["Q"][1], dx=0.12, label="bits 2..6" if r_idx == 0 else "", label_dy=0.22)

        # ---------- bit[7] ----------
        d7 = sch.draw_dff(ax, c7_dff, y_d - 0.72 * h_dff, w=w_dff, h=h_dff, name=f"h{st[1:]}[7]", name_size=5.4)
        a7 = sch.draw_and(ax, c7_and, y_d, w=0.46, h=0.36)
        m7_en = sch.draw_mux2(ax, c7_men, a7["in"][0][1], w=0.32, h=0.48,
                              sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        m7_s = sch.draw_mux2(ax, c7_ms, m7_en["in1"][1], w=0.32, h=0.48,
                             sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
        sch.wire(ax, [m7_s["out"], m7_en["in1"]])
        sch.wire(ax, [m7_en["out"], a7["in"][0]])
        sch.wire(ax, [a7["out"], d7["D"]])

        # Hold loop Q[7] -> m7_en.in0
        qh7 = d7["Q"][0] + 0.14
        yl7 = max(d7["Q"][1], m7_en["in0"][1]) + 0.24
        sch.wire(ax, [d7["Q"], (qh7, d7["Q"][1])])
        sch.dot(ax, qh7, d7["Q"][1])
        sch.wire(ax, [(qh7, d7["Q"][1]), (qh7, yl7), (c7_men - 0.14, yl7), (c7_men - 0.14, m7_en["in0"][1]), m7_en["in0"]])

        # surv_dec[r_idx] stub on m7_s.sel
        sch.wire(ax, [(m7_s["sel"][0], m7_s["sel"][1] - 0.16), m7_s["sel"]])
        sch.text(ax, m7_s["sel"][0], m7_s["sel"][1] - 0.29, f"sd[{r_idx}]", size=4.6)

        # bit[6] butterfly source stubs feeding m7_s
        p_a_lbl = "h00[6]" if r_idx in (0, 2) else "h10[6]"
        p_b_lbl = "h01[6]" if r_idx in (0, 2) else "h11[6]"
        sch.wire(ax, [(c7_ms - 0.18, m7_s["in0"][1]), m7_s["in0"]])
        sch.text(ax, c7_ms - 0.22, m7_s["in0"][1], p_a_lbl, size=4.4, ha="right")
        sch.wire(ax, [(c7_ms - 0.18, m7_s["in1"][1]), m7_s["in1"]])
        sch.text(ax, c7_ms - 0.22, m7_s["in1"][1], p_b_lbl, size=4.4, ha="right")

        # Output port
        sch.wire(ax, [d7["Q"], (13.10, d7["Q"][1])])
        sch.draw_port(ax, 13.10, d7["Q"][1], f"hist_s{st[1:]}[7]", direction="out", size=6.0)

        # Taps from continuous vertical rails for this row (shared across all 4 rows!)
        for (mx_c, a_c, d_c) in ((m0, a0, d0), (m1_en, a1, d1), (m7_en, a7, d7)):
            x_en_r = mx_c["out"][0] + 0.16  # corridor between MUX_en and AND2? Wait: use mx_c["sel"][0] + 0.24!
            # Better: fixed corridors outside bodies:
            x_en_r = mx_c["sel"][0] + 0.26 if mx_c is m0 else mx_c["sel"][0] + 0.26
            # Wait: check exact box x: m0 is [0.68, 1.00], a0 is [1.62, 2.08] -> 1.18 is open!
            # Wait: m1_en is [5.34, 5.66], a1 is [6.26, 6.72] -> 5.84 is open!
            # m7_en is [10.10, 10.42], a7 is [11.02, 11.48] -> 10.60 is open!
            x_e = (mx_c["out"][0] + a_c["in"][0][0]) * 0.5 - 0.10
            x_i = a_c["in"][1][0] - 0.20
            x_ck = d_c["CLK"][0] - 0.14
            x_rn = d_c["Q"][0] + 0.26
            ye = mx_c["sel"][1] - 0.10
            yr = d_c["RN"][1] - 0.10
            sch.wire(ax, [(x_e, ye), (mx_c["sel"][0], ye), mx_c["sel"]])
            sch.wire(ax, [(x_i, a_c["in"][1][1]), a_c["in"][1]])
            sch.wire(ax, [(x_ck, d_c["CLK"][1]), d_c["CLK"]])
            sch.wire(ax, [(x_rn, yr), (d_c["RN"][0], yr), d_c["RN"]])
            if r_idx > 0:
                sch.dot(ax, x_e, ye)
                sch.dot(ax, x_i, a_c["in"][1][1])
                sch.dot(ax, x_ck, d_c["CLK"][1])
                sch.dot(ax, x_rn, yr)

        # Save bit[1] mux inputs for butterfly routing below
        if r_idx == 0:
            m1_s_pins = []
        m1_s_pins.append(m1_s)

    # Vertical risers from bottom rails up to row 0 (exact dots!)
    for (mx_x, a_x, d_x) in ((c0_men, c0_and, c0_dff), (c1_men, c1_and, c1_dff), (c7_men, c7_and, c7_dff)):
        x_e = (mx_x + 0.32 + a_x) * 0.5 - 0.10
        x_i = a_x - 0.20
        x_ck = d_x - 0.14
        x_rn = d_x + w_dff + 0.26
        y0_top = ys_row[0]
        if mx_x != c7_men:
            sch.dot(ax, x_e, y_en)
        sch.wire(ax, [(x_e, y_en), (x_e, y0_top + 0.09 - 0.24 + 0.07 - 0.10)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
        if mx_x != c7_men:
            sch.dot(ax, x_i, y_init)
        sch.wire(ax, [(x_i, y_init), (x_i, y0_top - 0.09)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
        if mx_x != c7_men:
            sch.dot(ax, x_ck, y_clk)
        sch.wire(ax, [(x_ck, y_clk), (x_ck, y0_top - 0.72 * h_dff + 0.28 * h_dff)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
        if mx_x != c7_men:
            sch.dot(ax, x_rn, y_rst)
        sch.wire(ax, [(x_rn, y_rst), (x_rn, y0_top - 0.72 * h_dff - 0.096 - 0.10)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    # Full orthogonal butterfly routing: bit[0] outputs (q0_pins) -> bit[1] MUX_surv (m1_s_pins)!
    # 4 clean vertical bus lanes in corridor x = [3.62, 3.84, 4.06, 4.28] (ZERO symbol overlap!)
    bx = [3.62, 3.84, 4.06, 4.28]
    # q0_pins[0..3] feed vertical bus bx[0..3]
    for r_idx in range(4):
        qy = q0_pins[r_idx][1]
        sch.wire(ax, [q0_pins[r_idx], (bx[r_idx], qy)])
        sch.dot(ax, bx[r_idx], qy)

    # Vertical span for each bus lane:
    # S00[0] (bx[0]) -> row 0 in0 & row 2 in0
    # S01[0] (bx[1]) -> row 0 in1 & row 2 in1
    # S10[0] (bx[2]) -> row 1 in0 & row 3 in0
    # S11[0] (bx[3]) -> row 1 in1 & row 3 in1
    spans = [
        (0, m1_s_pins[2]["in0"][1], m1_s_pins[0]["in0"][1]),
        (1, m1_s_pins[2]["in1"][1], m1_s_pins[0]["in1"][1]),
        (2, m1_s_pins[3]["in0"][1], m1_s_pins[1]["in0"][1]),
        (3, m1_s_pins[3]["in1"][1], m1_s_pins[1]["in1"][1]),
    ]
    for lane_i, y_lo, y_hi in spans:
        sch.wire(ax, [(bx[lane_i], min(y_lo, q0_pins[lane_i][1])), (bx[lane_i], max(y_hi, q0_pins[lane_i][1]))])

    # Horizontal taps into bit[1] MUX_surv pins
    mapping = [(0, 0, 1), (1, 2, 3), (2, 0, 1), (3, 2, 3)]
    for dst_r, src_a, src_b in mapping:
        p0 = m1_s_pins[dst_r]["in0"]
        p1 = m1_s_pins[dst_r]["in1"]
        sch.wire(ax, [(bx[src_a], p0[1]), p0])
        sch.wire(ax, [(bx[src_b], p1[1]), p1])

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "smu_re_gate")
    out = OUT_DIR / "preview_smu_re_gate.png"
    sch.save_schematic(fig, out)
    return out


def draw_min_sel_top_gate() -> Path:
    """Monochrome IEEE 2-level comparator tree & 4:1 MUX schematic of Baseline min_selector.v."""
    fig, ax = sch.create_schematic(7.9, 3.60, (-1.85, 13.10), (0.42, 5.56))

    # -------- Stage 1: PM Comparators & Min-PM MUXes --------
    cmp_01 = sch.draw_cmp_block(ax, 1.35, 5.00, w=0.80, h=0.62, op="≤", name="cmp_01")
    mux_m01 = sch.draw_mux2(ax, 2.86, 4.46, w=0.38, h=0.62, sel_side="top", in0_lbl="1", in1_lbl="0", in0_top=True)
    not_id01 = sch.draw_not(ax, 2.86, 3.08, w=0.34, h=0.25)

    cmp_23 = sch.draw_cmp_block(ax, 1.35, 2.74, w=0.80, h=0.62, op="≤", name="cmp_23")
    mux_m23 = sch.draw_mux2(ax, 2.86, 2.20, w=0.38, h=0.62, sel_side="top", in0_lbl="1", in1_lbl="0", in0_top=True)
    not_id23 = sch.draw_not(ax, 2.86, 1.40, w=0.34, h=0.25)

    # Left PM input ports
    for y_p, lbl, dst in (
        (cmp_01["A"][1], "pm_s00[4:0]", cmp_01["A"]),
        (cmp_01["B"][1], "pm_s01[4:0]", cmp_01["B"]),
        (cmp_23["A"][1], "pm_s10[4:0]", cmp_23["A"]),
        (cmp_23["B"][1], "pm_s11[4:0]", cmp_23["B"]),
    ):
        p = sch.draw_port(ax, -0.05, y_p, lbl, direction="in", size=6.6)
        sch.wire(ax, [p, dst], lw=1.15)
        sch.bus_slash(ax, 0.62 if dst == cmp_01["A"] or dst == cmp_23["A"] else 0.24, y_p, "5", label_dy=0.07)

    # Taps PM -> MUX m01 / m23 (note: cmp=1 selects A -> pin labeled '1' on top, '0' on bottom!)
    for c_blk, m_blk, x_ta, x_tb in (
        (cmp_01, mux_m01, 0.96, 0.78),
        (cmp_23, mux_m23, 0.96, 0.78),
    ):
        # Connect A -> m.in0 (labeled '1') via vertical drop below cmp
        y_a_tap = c_blk["A"][1]
        y_b_tap = c_blk["B"][1]
        # Clean routing below comparator body directly at exact MUX input pin heights (zero micro-jogs)
        y_ch_a = m_blk["in0"][1]
        y_ch_b = m_blk["in1"][1]
        sch.dot(ax, x_ta, y_a_tap)
        sch.wire(ax, [(x_ta, y_a_tap), (x_ta, y_ch_a), m_blk["in0"]], lw=1.10)
        sch.dot(ax, x_tb, y_b_tap)
        sch.wire(ax, [(x_tb, y_b_tap), (x_tb, y_ch_b), m_blk["in1"]], lw=1.10)

    # Connect cmp_01 -> mux_m01.sel & not_id01
    sch.wire(ax, [cmp_01["out"], (mux_m01["sel"][0], cmp_01["out"][1]), mux_m01["sel"]])
    sch.dot(ax, 2.38, cmp_01["out"][1])
    sch.wire(ax, [(2.38, cmp_01["out"][1]), (2.38, not_id01["in"][1]), not_id01["in"]])
    sch.wire(ax, [cmp_23["out"], (mux_m23["sel"][0], cmp_23["out"][1]), mux_m23["sel"]])
    sch.dot(ax, 2.38, cmp_23["out"][1])
    sch.wire(ax, [(2.38, cmp_23["out"][1]), (2.38, not_id23["in"][1]), not_id23["in"]])

    # -------- Stage 2: Final Comparator & best[1:0] Selector --------
    cmp_top = sch.draw_cmp_block(ax, 4.30, mux_m01["out"][1] - 0.25 * 0.62, w=0.80, h=0.62, op="≤", name="cmp_top")
    mux_best = sch.draw_mux2(ax, 5.76, 2.74, w=0.40, h=0.68, sel_side="top", in0_lbl="1", in1_lbl="0", in0_top=True)

    # m01 -> cmp_top.A (dead-straight), m23 -> cmp_top.B
    sch.wire(ax, [mux_m01["out"], cmp_top["A"]], lw=1.15)
    sch.bus_slash(ax, 3.58, mux_m01["out"][1], "5", label_dy=0.08)
    sch.text(ax, 3.58, mux_m01["out"][1] - 0.16, "m01", size=5.0)

    sch.wire(ax, [mux_m23["out"], (3.92, mux_m23["out"][1]), (3.92, cmp_top["B"][1]), cmp_top["B"]], lw=1.15)
    sch.bus_slash(ax, 3.58, mux_m23["out"][1], "5", label_dy=0.08)
    sch.text(ax, 3.58, mux_m23["out"][1] - 0.16, "m23", size=5.0)

    # id01 = {1'b0, ~cmp_01}, id23 = {1'b1, ~cmp_23} -> mux_best (cleanly BELOW cmp_top!)
    for bit, inv, bend, pin in ((0, not_id01, 5.26, "in0"), (1, not_id23, 5.46, "in1")):
        y = inv["out"][1]
        sch.wire(ax, [inv["out"], (4.23, y)])
        sch.wire(ax, [(3.82, y+0.28), (4.23, y+0.28)])
        sch.text(ax, 3.77, y+0.28, f"1'b{bit}", ha="right")
        out = concat2(ax, 4.23, y+0.14, 0.14)
        sch.wire(ax, [out, (bend, out[1]), (bend, mux_best[pin][1]), mux_best[pin]], lw=1.15)
        sch.bus_slash(ax, 4.91, out[1], "2", label_dy=0.08)
        sch.text(ax, 4.91, out[1]-0.19, "id23" if bit else "id01", size=5.5)

    # cmp_top -> mux_best.sel
    sch.wire(ax, [cmp_top["out"], (mux_best["sel"][0], cmp_top["out"][1]), mux_best["sel"]])

    # -------- Stage 3: 2-Level 8-bit MUX Tree (hist_s00..s11 -> output_data) --------
    dx3 = 1.56
    mux_h01 = sch.draw_mux2(ax, 7.62 + dx3, 4.50, w=0.40, h=0.72, sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
    mux_h23 = sch.draw_mux2(ax, 7.62 + dx3, 2.28, w=0.40, h=0.72, sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)
    mux_out = sch.draw_mux2(ax, 8.94 + dx3, 3.39, w=0.42, h=0.76, sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True)

    # hist input ports (module inputs -> EDA pentagon port flags, matching pm_s00..s11)
    for m_h, l0, l1 in (
        (mux_h01, "hist_s00[7:0]", "hist_s01[7:0]"),
        (mux_h23, "hist_s10[7:0]", "hist_s11[7:0]"),
    ):
        for pin, lbl in ((m_h["in0"], l0), (m_h["in1"], l1)):
            p_h = sch.draw_port(ax, 6.68 + dx3, pin[1], lbl, direction="in", size=6.0)
            sch.wire(ax, [p_h, pin], lw=1.15)
            sch.bus_slash(ax, 7.14 + dx3, pin[1], "8", label_dy=0.07)

    # Tree interconnect -> output_data[7:0]
    sch.wire(ax, [mux_h01["out"], (8.50 + dx3, mux_h01["out"][1]), (8.50 + dx3, mux_out["in0"][1]), mux_out["in0"]], lw=1.15)
    sch.bus_slash(ax, 8.20 + dx3, mux_h01["out"][1], "8", label_dy=0.07)
    sch.wire(ax, [mux_h23["out"], (8.50 + dx3, mux_h23["out"][1]), (8.50 + dx3, mux_out["in1"][1]), mux_out["in1"]], lw=1.15)
    sch.bus_slash(ax, 8.20 + dx3, mux_h23["out"][1], "8", label_dy=0.07)

    sch.wire(ax, [mux_out["out"], (10.16 + dx3, mux_out["out"][1])], lw=1.25)
    sch.bus_slash(ax, 9.72 + dx3, mux_out["out"][1], "8", label_dy=0.09)
    sch.draw_port(ax, 10.16 + dx3, mux_out["out"][1], "output_data[7:0]", direction="out", size=7.0)

    # Split best[1:0] -> best[0] (drives mux_h01 & mux_h23) and best[1] (drives mux_out)
    sch.wire(ax, [mux_best["out"], (6.56, mux_best["out"][1])], lw=1.15)
    sch.bus_slash(ax, 6.32, mux_best["out"][1], "2", label_dy=0.09)
    sch.text(ax, 6.62, 2.74, "best[1:0]", size=6.0, ha="left", va="center")

    x_b0 = 8.32 + dx3
    sch.wire(ax, [(x_b0, 0.86), (x_b0, mux_h01["sel"][1] - 0.14), (mux_h01["sel"][0], mux_h01["sel"][1] - 0.14), mux_h01["sel"]])
    sch.dot(ax, x_b0, mux_h23["sel"][1] - 0.14)
    sch.wire(ax, [(x_b0, mux_h23["sel"][1] - 0.14), (mux_h23["sel"][0], mux_h23["sel"][1] - 0.14), mux_h23["sel"]])
    sch.text(ax, x_b0, 0.72, "best[0]", size=4.8, va="top")

    sch.wire(ax, [(9.15 + dx3, 0.86), mux_out["sel"]])
    sch.text(ax, 9.15 + dx3, 0.72, "best[1]", size=4.8, va="top")

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "min_sel_top_gate")
    out = OUT_DIR / "preview_min_sel_top_gate.png"
    sch.save_schematic(fig, out)
    return out


def draw_min_sel_cmp5_gate() -> Path:
    """Gate-level schematic of the 5-bit unsigned <= comparator used inside min_selector."""
    fig, ax = sch.create_schematic(7.6, 4.70, (-1.25, 11.45), (-0.42, 6.66))
    sch.text(ax, 1.80, 6.38, "Bit Equality & Less-Than", size=6.6, weight="bold", color="#333333")
    sch.text(ax, 6.20, 6.38, "MSB-First Priority Terms", size=6.6, weight="bold", color="#333333")
    sch.text(ax, 8.92, 6.38, "Final OR", size=6.6, weight="bold", color="#333333")

    # 5 bit rows: k=4 (MSB) at top -> k=0 (LSB) at bottom
    bits = [4, 3, 2, 1, 0]
    ys_row = [5.48, 4.24, 3.00, 1.76, 0.52]
    eq_outs, lt_outs = {}, {}

    for k, yr in zip(bits, ys_row):
        # XNOR2 for eq[k] = ~(A[k] ^ B[k])
        xg = sch.draw_xnor(ax, 1.38, yr + 0.28, w=0.72, h=0.38)
        # NOT for ~A[k] feeding AND2 for lt[k] = ~A[k] & B[k]
        ag = sch.draw_and(ax, 1.56, yr - 0.26, w=0.52, h=0.36)
        ng = sch.draw_not(ax, 0.88, ag["in"][0][1], w=0.32, h=0.22)

        # Ports A[k], B[k] on left
        pa = sch.draw_port(ax, -0.05, xg["in"][0][1], f"A[{k}]", direction="in", size=6.0)
        pb = sch.draw_port(ax, -0.05, xg["in"][1][1], f"B[{k}]", direction="in", size=6.0)
        sch.wire(ax, [pa, xg["in"][0]])
        sch.wire(ax, [pb, xg["in"][1]])

        # Tap A[k] -> NOT -> AND.in[0], B[k] -> AND.in[1]
        sch.dot(ax, 0.42, xg["in"][0][1])
        sch.wire(ax, [(0.42, xg["in"][0][1]), (0.42, ng["in"][1]), ng["in"]])
        sch.wire(ax, [ng["out"], ag["in"][0]])

        sch.dot(ax, 0.64, xg["in"][1][1])
        sch.wire(ax, [(0.64, xg["in"][1][1]), (0.64, ag["in"][1][1]), ag["in"][1]])

        # Output stubs labeled cleanly (avoids 15+ crossing bus wires across the gate array!)
        sch.wire(ax, [xg["out"], (2.56, xg["out"][1])])
        sch.text(ax, 2.62, xg["out"][1], f"eq{k}", size=5.2, ha="left")
        sch.wire(ax, [ag["out"], (2.56, ag["out"][1])])
        sch.text(ax, 2.62, ag["out"][1], f"lt{k}", size=5.2, ha="left")

        eq_outs[k] = xg["out"]
        lt_outs[k] = ag["out"]

    # Col 2: Priority cascade AND gates (t3..t0, eq_all) + direct pass-through lt4
    # Vertical eq bus rails (x = 3.85..5.10) fed cleanly via labeled input stubs!
    and_specs = [
        ("t3", 4.56, 2, ["eq4", "lt3"]),
        ("t2", 3.50, 3, ["eq4", "eq3", "lt2"]),
        ("t1", 2.34, 4, ["eq4", "eq3", "eq2", "lt1"]),
        ("t0", 1.12, 5, ["eq4", "eq3", "eq2", "eq1", "lt0"]),
        ("eq_all", 0.08, 5, ["eq4", "eq3", "eq2", "eq1", "eq0"]),
    ]
    # Center final OR6 at middle of all 6 terms
    or6 = sch.draw_or(ax, 8.48, 3.00, w=0.92, h=1.80, n_in=6)

    # Top input lt4 passes cleanly ABOVE all 5 AND gates to or6.in[0]
    y_lt4_src = 5.26
    y_lt4 = or6["in"][0][1]
    sch.wire(ax, [(5.45, y_lt4_src), (8.18, y_lt4_src), (8.18, y_lt4), or6["in"][0]])
    sch.text(ax, 5.38, y_lt4_src, "lt4", size=5.4, ha="right", weight="bold")

    # Draw AND2..AND5 and connect cleanly to or6.in[1..5]
    x_route_or = [7.96, 7.68, 7.42, 7.68, 7.96]
    for idx, (tname, yc, nin, sigs) in enumerate(and_specs):
        h_g = 0.42 if nin == 2 else (0.52 if nin == 3 else (0.73 if nin == 4 else 0.89))
        ag = sch.draw_and(ax, 5.88, yc, w=0.66, h=h_g, n_in=nin)
        for p_i, sig in enumerate(sigs):
            py = ag["in"][p_i][1]
            sch.wire(ax, [(5.45, py), ag["in"][p_i]])
            sch.text(ax, 5.38, py, sig, size=4.6, ha="right")

        oy = ag["out"][1]
        ty = or6["in"][idx + 1][1]
        sch.text(ax, 6.84, oy + 0.05, tname, size=4.9, va="bottom")
        if abs(oy - ty) < 0.01:
            sch.wire(ax, [ag["out"], or6["in"][idx + 1]])
        else:
            rx = x_route_or[idx]
            sch.wire(ax, [ag["out"], (rx, oy), (rx, ty), or6["in"][idx + 1]])

    # Final output port
    sch.wire(ax, [or6["out"], (10.12, or6["out"][1])])
    sch.draw_port(ax, 10.12, or6["out"][1], "le_out (A ≤ B)", direction="out", size=6.8)

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "min_sel_cmp5_gate")
    out = OUT_DIR / "preview_min_sel_cmp5_gate.png"
    sch.save_schematic(fig, out)
    return out


def main() -> None:
    verify_all_gate_equations()
    outs = [
        draw_bmu_gate(),
        draw_acsu_node_gate(),
        draw_smu_re_gate(),
        draw_min_sel_top_gate(),
        draw_min_sel_cmp5_gate(),
    ]
    print("Generated:\n  " + "\n  ".join(str(p) for p in outs))


if __name__ == "__main__":
    main()
