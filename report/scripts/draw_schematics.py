"""Generate monochrome IEEE/ANSI gate-level schematics (Baseline 5-bit RTL).

Follows Cadence Genus left-to-right EDA layout, parallel bus rails, and port flags,
while keeping strictly monochrome IEEE/ANSI Std 91-1984 symbols (zero color fills,
no technology-specific Sky130 cells). Every figure is checked for:
  - Python equation tests based on v8-5bit-pnr, independent of the drawing
  - 100% strictly orthogonal wires (0 slanted segments)
  - 0 wire-through-symbol collisions
"""

from __future__ import annotations

from itertools import product
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ieee_schematic as sch

OUT_DIR = Path(__file__).resolve().parents[1] / "diagrams"


def verify_fsm_gate_equations() -> None:
    """Check Python equations for the V1 FSM and datapath."""
    if not __debug__:
        raise RuntimeError("Equation checks require assertions")
    # 1. Moore FSM + outputs
    for q1 in (0, 1):
        for q0 in (0, 1):
            state = (q1 << 1) | q0
            init_g = (1 - q1) & q0
            en_g = q1 & (1 - q0)
            done_g = q1 & q0
            assert init_g == (1 if state == 1 else 0)
            assert en_g == (1 if state == 2 else 0)
            assert done_g == (1 if state == 3 else 0)
            for ve in (0, 1):
                for cd in (0, 1):
                    d1 = q1 ^ q0
                    d0 = (1 - q0) & (cd if q1 else ve)
                    ns_gate = (d1 << 1) | d0
                    if state == 0:
                        ns_rtl = 1 if ve else 0
                    elif state == 1:
                        ns_rtl = 2
                    elif state == 2:
                        ns_rtl = 3 if cd else 2
                    else:
                        ns_rtl = 0
                    assert ns_gate == ns_rtl, (state, ve, cd, ns_gate, ns_rtl)

    # 2. 3-bit Step Counter + cnt_done
    for cnt in range(8):
        c0, c1, c2 = cnt & 1, (cnt >> 1) & 1, (cnt >> 2) & 1
        assert (c2 & c1 & c0) == (1 if cnt == 7 else 0)
        c0_inc = 1 - c0
        c1_inc = c1 ^ c0
        c2_inc = c2 ^ (c1 & c0)
        for init in (0, 1):
            for en in (0, 1):
                d0 = (1 - init) & (c0_inc if en else c0)
                d1 = (1 - init) & (c1_inc if en else c1)
                d2 = (1 - init) & (c2_inc if en else c2)
                nxt_gate = (d2 << 2) | (d1 << 1) | d0
                if init:
                    nxt_rtl = 0
                elif en:
                    nxt_rtl = (cnt + 1) & 7
                else:
                    nxt_rtl = cnt
                assert nxt_gate == nxt_rtl

    # Test bit routing and the input/reset priority independently.
    for word in range(65536):
        shifted = sum(((word >> (k - 2)) & 1) << k for k in range(2, 16))
        assert shifted == ((word << 2) & 0xffff)
        assert (((word >> 15) << 1) | ((word >> 14) & 1)) == word >> 14
    for q, prev, inp, init, en, rstn in product(range(2), repeat=6):
        m_en = prev if en else q
        d = rstn & (inp if init else m_en)
        assert d == (0 if not rstn else inp if init else prev if en else q)
    print("[EQUATION PASS] FSM, counter, shift and load (Python model only)")


def draw_fsm_ctrl_and_counter() -> Path:
    """Strictly orthogonal, zero-collision left-to-right EDA schematic: Moore FSM -> Step Counter."""
    fig, ax = sch.create_schematic(7.9, 4.10, (-2.05, 17.15), (-0.82, 6.26))

    # Open white canvas — clean section headers, NO dotted divider line
    sch.text(ax, 3.55, 5.86, "Moore FSM (state[1:0])", size=8.4, weight="bold")
    sch.text(ax, 11.45, 5.86, "Step Counter 3-bit (step_cnt[2:0])", size=8.4, weight="bold")

    # Bottom parallel clk / rstn rails (trimmed cleanly at rightmost tap dot!)
    y_clk = -0.22
    y_rst = -0.50
    x_cnt_clk = 12.18
    x_cnt_dff = 12.40
    x_cnt_rn = x_cnt_dff + 0.40  # centered RN pin of w=0.80 DFF

    p_clk = sch.draw_port(ax, -0.05, y_clk, "clk", direction="in", size=7.2)
    p_rst = sch.draw_port(ax, -0.05, y_rst, "rstn", direction="in", size=7.2)
    sch.wire(ax, [p_clk, (x_cnt_clk, y_clk)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
    sch.wire(ax, [p_rst, (x_cnt_rn, y_rst)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    # Single top feedback rail for cnt_done
    y_cd_fb = 5.36

    # ==================================================================
    # LEFT HALF: Moore FSM (pin-anchored for 100% dead-straight horizontal wires!)
    # ==================================================================
    h_dff_s = 0.86
    w_dff_s = 0.84
    x_dff_s = 3.80

    # Anchor State DFFs first so every driving gate aligns to exact D-pin height
    dff_q1 = sch.draw_dff(ax, x_dff_s, 2.82, w=w_dff_s, h=h_dff_s, name="q1", show_qbar=True)
    dff_q0 = sch.draw_dff(ax, x_dff_s, 1.24, w=w_dff_s, h=h_dff_s, name="q0", show_qbar=True)
    y_d1 = dff_q1["D"][1]
    y_d0 = dff_q0["D"][1]

    # Next-State Logic: exact alignment + xor_d1 placed STRICTLY RIGHT of mux_d0.sel!
    and_d0 = sch.draw_and(ax, 2.68, y_d0, w=0.56, h=0.44)
    mux_d0 = sch.draw_mux2(
        ax, 1.26, and_d0["in"][0][1], w=0.38, h=0.66,
        sel_side="top", in0_lbl="0", in1_lbl="1", in0_top=True,
    )
    # xor_d1 placed at x = 2.52 (clearly right of mux_d0.sel at x = 1.45 -> ZERO crossing!)
    xor_d1 = sch.draw_xor(ax, 2.52, y_d1, w=0.66, h=0.46)

    # Left input port: viterbi_enable (dead-straight into mux_d0.in0)
    p_ve = sch.draw_port(ax, -0.05, mux_d0["in0"][1], "viterbi_enable", direction="in", size=7.2)
    sch.wire(ax, [p_ve, mux_d0["in0"]])

    # Dead-straight horizontal wires: Next-State -> DFF D pins
    sch.wire(ax, [xor_d1["out"], dff_q1["D"]])
    sch.text(ax, 3.48, y_d1 + 0.08, "d1", size=5.6, va="bottom")
    sch.wire(ax, [mux_d0["out"], and_d0["in"][0]])
    sch.wire(ax, [and_d0["out"], dff_q0["D"]])
    sch.text(ax, 3.40, y_d0 + 0.19, "d0", size=5.6, va="bottom")

    # Moore Output Decoder (3 AND2 gates)
    and_init = sch.draw_and(ax, 6.45, 3.44, w=0.56, h=0.44)
    and_en = sch.draw_and(ax, 6.45, 2.34, w=0.56, h=0.44)
    and_done = sch.draw_and(ax, 6.45, 1.18, w=0.56, h=0.44)

    # 4 crisp vertical decode rails: [q1, q1bar, q0, q0bar]
    x_q1, x_q1n, x_q0, x_q0n = 5.12, 5.42, 5.72, 6.02
    y_fb_q1 = 4.46
    y_fb_q0 = 4.14
    y_fb_q0n = 0.84

    # q1 rail
    sch.wire(ax, [dff_q1["Q"], (x_q1, dff_q1["Q"][1])])
    sch.dot(ax, x_q1, dff_q1["Q"][1])
    sch.wire(ax, [(x_q1, and_done["in"][0][1]), (x_q1, y_fb_q1)])

    # q1bar rail
    sch.wire(ax, [dff_q1["Qbar"], (x_q1n, dff_q1["Qbar"][1])])
    sch.wire(ax, [(x_q1n, dff_q1["Qbar"][1]), (x_q1n, and_init["in"][0][1])])

    # q0 rail
    sch.wire(ax, [dff_q0["Q"], (x_q0, dff_q0["Q"][1])])
    sch.dot(ax, x_q0, dff_q0["Q"][1])
    sch.wire(ax, [(x_q0, and_done["in"][1][1]), (x_q0, y_fb_q0)])

    # q0bar rail
    sch.wire(ax, [dff_q0["Qbar"], (x_q0n, dff_q0["Qbar"][1])])
    sch.dot(ax, x_q0n, dff_q0["Qbar"][1])
    sch.wire(ax, [(x_q0n, y_fb_q0n), (x_q0n, and_en["in"][1][1])])

    # Clean rail headers (never touching wires!)
    sch.text(ax, x_q1, y_fb_q1 + 0.08, "q1", size=5.4, va="bottom", color="#333333")
    sch.text(ax, x_q1n, and_init["in"][0][1] + 0.08, r"$\overline{\mathrm{q1}}$", size=5.4, va="bottom", color="#333333")
    sch.text(ax, x_q0, y_fb_q0 + 0.08, "q0", size=5.4, va="bottom", color="#333333")
    sch.text(ax, x_q0n + 0.02, and_en["in"][0][1] + 0.07, r"$\overline{\mathrm{q0}}$", size=5.4, va="bottom", color="#333333")

    # Local FSM feedbacks — ZERO crossings through xor_d1!
    # q1 drops straight to mux_d0.sel (x=1.45) AND taps right to xor_d1.in[0] at x=2.04!
    sch.wire(ax, [(x_q1, y_fb_q1), (mux_d0["sel"][0], y_fb_q1), mux_d0["sel"]])
    sch.dot(ax, 2.04, y_fb_q1)
    sch.wire(ax, [(2.04, y_fb_q1), (2.04, xor_d1["in"][0][1]), xor_d1["in"][0]])

    # q0 runs neatly inside below q1 and drops at x=2.28 -> xor_d1.in[1] (zero gate cross!)
    sch.wire(ax, [(x_q0, y_fb_q0), (2.28, y_fb_q0), (2.28, xor_d1["in"][1][1]), xor_d1["in"][1]])

    # q0bar feedback under q0 -> and_d0.in[1]
    sch.wire(ax, [(x_q0n, y_fb_q0n), (2.42, y_fb_q0n), (2.42, and_d0["in"][1][1]), and_d0["in"][1]])
    sch.text(ax, 3.00, y_fb_q0n - 0.22, r"$\overline{\mathrm{q0}}$", size=5.4)

    # Output decoder connections
    sch.wire(ax, [(x_q1n, and_init["in"][0][1]), and_init["in"][0]])
    sch.wire(ax, [(x_q0, and_init["in"][1][1]), and_init["in"][1]])
    sch.dot(ax, x_q0, and_init["in"][1][1])

    sch.wire(ax, [(x_q1, and_en["in"][0][1]), and_en["in"][0]])
    sch.dot(ax, x_q1, and_en["in"][0][1])
    sch.wire(ax, [(x_q0n, and_en["in"][1][1]), and_en["in"][1]])

    sch.wire(ax, [(x_q1, and_done["in"][0][1]), and_done["in"][0]])
    sch.wire(ax, [(x_q0, and_done["in"][1][1]), and_done["in"][1]])

    # State DFF CLK (vertical rail at x = 3.60)
    sch.dot(ax, 3.60, y_clk)
    sch.wire(ax, [(3.60, y_clk), (3.60, dff_q1["CLK"][1])])
    sch.wire(ax, [(3.60, dff_q1["CLK"][1]), dff_q1["CLK"]])
    sch.dot(ax, 3.60, dff_q0["CLK"][1])
    sch.wire(ax, [(3.60, dff_q0["CLK"][1]), dff_q0["CLK"]])

    # State DFF RN: q0 straight to bottom rstn rail; q1 short clean stub
    sch.dot(ax, dff_q0["RN"][0], y_rst)
    sch.wire(ax, [(dff_q0["RN"][0], y_rst), dff_q0["RN"]])
    sch.wire(ax, [dff_q1["RN"], (dff_q1["RN"][0], dff_q1["RN"][1] - 0.12)])
    sch.text(ax, dff_q1["RN"][0], dff_q1["RN"][1] - 0.21, "rstn", size=4.6, color=sch.INK_CTRL)

    # ==================================================================
    # FORWARD CONTROL PASS-THROUGH: init, en, output_done -> right ports
    # ==================================================================
    y_out_init = 4.82
    y_out_en = 4.48
    y_out_done = 0.20

    # init
    sch.wire(ax, [and_init["out"], (7.30, and_init["out"][1]), (7.30, y_out_init), (15.16, y_out_init)])
    sch.draw_port(ax, 15.16, y_out_init, "init", direction="out", size=7.2)
    sch.dot(ax, 7.30, and_init["out"][1])
    sch.wire(ax, [(7.30, and_init["out"][1]), (7.30, 0.54), (7.96, 0.54)])

    # en
    sch.wire(ax, [and_en["out"], (7.46, and_en["out"][1]), (7.46, y_out_en), (15.16, y_out_en)])
    sch.draw_port(ax, 15.16, y_out_en, "en", direction="out", size=7.2)
    sch.dot(ax, 7.46, and_en["out"][1])
    sch.wire(ax, [(7.46, and_en["out"][1]), (7.46, 0.04), (10.74, 0.04)])

    # output_done
    sch.wire(ax, [and_done["out"], (7.16, and_done["out"][1]), (7.16, y_out_done), (15.16, y_out_done)])
    sch.draw_port(ax, 15.16, y_out_done, "output_done", direction="out", size=7.2)

    # ==================================================================
    # RIGHT HALF: Step Counter 3-bit (100% pin-aligned straight wires!)
    # ==================================================================
    x_initn_rail = 11.12
    x_en_rail = 10.74

    not_init = sch.draw_not(ax, 7.96, 0.54, w=0.34, h=0.25)
    sch.wire(ax, [not_init["out"], (x_initn_rail, 0.54)])
    sch.text(ax, 8.76, 0.62, r"$\overline{\mathrm{init}}$", size=5.4, va="bottom")

    # 3 bit-slices: anchor DFF D/Q pin y first -> AND -> MUX -> incrementer (ALL dead straight!)
    h_dff_c = 0.72
    ys_d_cnt = [3.72, 2.52, 1.32]
    names = ["c0", "c1", "c2"]
    mux_cnt, and_cnt, dff_cnt = [], [], []

    for idx, y_d in enumerate(ys_d_cnt):
        d = sch.draw_dff(ax, x_cnt_dff, y_d - 0.72 * h_dff_c, w=0.80, h=h_dff_c, name=names[idx])
        a = sch.draw_and(ax, 11.38, y_d, w=0.52, h=0.38)
        # Wait: a["in"][0] connects dead-straight to m["out"], so m.cy = a["in"][0][1] !
        # AND2.in[1] receives ~init!
        m = sch.draw_mux2(
            ax, 10.04, a["in"][0][1], w=0.36, h=0.54,
            sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True,
        )
        # Wait: a.cy = y_d puts a.in[0] at y_d + 0.095, which is 0.095 ABOVE y_d!
        # Let's check hold-loop clearance: m.in0 is at a.in[0][1] + 0.135 = y_d + 0.23; loop at y_d + 0.44 — clean!
        mux_cnt.append(m)
        and_cnt.append(a)
        dff_cnt.append(d)

        # Dead-straight horizontal wires: MUX.out -> AND.in[0] and AND.out -> DFF.D
        sch.wire(ax, [m["out"], a["in"][0]])
        sch.wire(ax, [a["out"], d["D"]])

        # ~init -> AND2.in[1]
        if idx > 0:
            sch.dot(ax, x_initn_rail, a["in"][1][1])
        sch.wire(ax, [(x_initn_rail, a["in"][1][1]), a["in"][1]])

        # en -> MUX.sel via right-side rail x_en_rail (ZERO MUX-body crossing!)
        y_sel = m["sel"][1] - 0.10
        if idx > 0:
            sch.dot(ax, x_en_rail, y_sel)
        sch.wire(ax, [(x_en_rail, y_sel), (m["sel"][0], y_sel), m["sel"]])

        # Local hold feedback Q[k] -> MUX[k].in0 (clean overhead loop)
        qy = d["Q"][1]
        qx = 13.44 + idx * 0.18
        y_loop = max(m["in0"][1], qy) + 0.24
        sch.wire(ax, [d["Q"], (qx, qy)])
        sch.dot(ax, qx, qy)
        sch.wire(ax, [(qx, qy), (qx, y_loop), (9.78, y_loop), (9.78, m["in0"][1]), m["in0"]])

    # Vertical rails trimmed cleanly at their exact top tap dots
    sch.wire(ax, [(x_initn_rail, 0.54), (x_initn_rail, and_cnt[0]["in"][1][1])])
    sch.wire(ax, [(x_en_rail, 0.04), (x_en_rail, mux_cnt[0]["sel"][1] - 0.10)])

    # +1 Incrementer gates — EVERY output aligned dead-straight to MUX.in1!
    y_m1 = [m["in1"][1] for m in mux_cnt]
    not_c0 = sch.draw_not(ax, 8.70, y_m1[0], w=0.34, h=0.25)
    xor_c1 = sch.draw_xor(ax, 8.60, y_m1[1], w=0.60, h=0.38)
    xor_c2 = sch.draw_xor(ax, 8.76, y_m1[2], w=0.60, h=0.38)
    and_p01 = sch.draw_and(ax, 8.10, (y_m1[1] + y_m1[2]) * 0.5 + 0.02, w=0.44, h=0.32)

    sch.wire(ax, [not_c0["out"], mux_cnt[0]["in1"]])
    sch.wire(ax, [xor_c1["out"], mux_cnt[1]["in1"]])
    sch.wire(ax, [xor_c2["out"], mux_cnt[2]["in1"]])
    sch.text(ax, 9.14, y_m1[0] + 0.26, "cnt_inc[0]", size=5.2, va="bottom")
    sch.text(ax, 9.14, y_m1[1] + 0.26, "cnt_inc[1]", size=5.2, va="bottom")
    sch.text(ax, 9.23, y_m1[2] + 0.26, "cnt_inc[2]", size=5.2, va="bottom")

    sch.wire(ax, [(8.36, not_c0["in"][1]), not_c0["in"]])
    sch.text(ax, 8.30, not_c0["in"][1], "c0", size=5.4, ha="right")
    sch.wire(ax, [(7.92, xor_c1["in"][0][1]), xor_c1["in"][0]])
    sch.text(ax, 7.86, xor_c1["in"][0][1], "c1", size=5.4, ha="right")
    sch.wire(ax, [(7.92, xor_c1["in"][1][1]), xor_c1["in"][1]])
    sch.text(ax, 7.86, xor_c1["in"][1][1], "c0", size=5.4, ha="right")
    sch.wire(ax, [(7.92, and_p01["in"][0][1]), and_p01["in"][0]])
    sch.text(ax, 7.86, and_p01["in"][0][1], "c1", size=5.4, ha="right")
    sch.wire(ax, [(7.92, and_p01["in"][1][1]), and_p01["in"][1]])
    sch.text(ax, 7.86, and_p01["in"][1][1], "c0", size=5.4, ha="right")
    sch.wire(ax, [and_p01["out"], (8.64, and_p01["out"][1]), (8.64, xor_c2["in"][0][1]), xor_c2["in"][0]])
    sch.wire(ax, [(8.36, xor_c2["in"][1][1]), xor_c2["in"][1]])
    sch.text(ax, 8.30, xor_c2["in"][1][1], "c2", size=5.4, ha="right")

    # cnt_done = c2 & c1 & c0 (AND3 aligned dead-straight to c1!)
    and_cdone = sch.draw_and(ax, 14.22, dff_cnt[1]["Q"][1], w=0.60, h=0.56, n_in=3)
    for idx in range(3):
        qy = dff_cnt[idx]["Q"][1]
        qx = 13.44 + idx * 0.18
        if idx == 1:
            sch.wire(ax, [(qx, qy), and_cdone["in"][1]])
        else:
            sch.wire(ax, [(qx, qy), (14.00, qy), (14.00, and_cdone["in"][idx][1]), and_cdone["in"][idx]])
        # Clean label strictly above wire, NO opaque white box punching holes in wires!
        lbl_x = 13.49 if idx == 2 else 13.83
        sch.text(ax, lbl_x, qy + 0.06, f"c{idx}", size=5.2, va="bottom")

    # Internal cnt_done feedback rail back to Moore FSM mux_d0.in1 (not a module output port)
    sch.wire(ax, [
        and_cdone["out"],
        (14.96, and_cdone["out"][1]),
        (14.96, y_cd_fb),
        (0.54, y_cd_fb),
        (0.54, mux_d0["in1"][1]),
        mux_d0["in1"],
    ])
    sch.text(ax, 7.60, y_cd_fb + 0.08, "cnt_done", size=5.6, va="bottom")

    # Counter DFF CLK (vertical rail at x_cnt_clk)
    sch.wire(ax, [(x_cnt_clk, y_clk), (x_cnt_clk, dff_cnt[0]["CLK"][1])])
    for idx, d in enumerate(dff_cnt):
        if idx > 0:
            sch.dot(ax, x_cnt_clk, d["CLK"][1])
        sch.wire(ax, [(x_cnt_clk, d["CLK"][1]), d["CLK"]])

    # Counter DFF RN: c2 straight to bottom rstn rail; c0 & c1 short clean stubs
    sch.wire(ax, [(dff_cnt[2]["RN"][0], y_rst), dff_cnt[2]["RN"]])
    for d in (dff_cnt[0], dff_cnt[1]):
        sch.wire(ax, [d["RN"], (d["RN"][0], d["RN"][1] - 0.07)])
        sch.text(ax, d["RN"][0] + 0.07, d["RN"][1] - 0.01, "rstn", size=4.5, ha="left", va="center", color=sch.INK_CTRL)

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "fsm_ctrl_and_counter")
    out = OUT_DIR / "preview_fsm_ctrl_cnt.png"
    sch.save_schematic(fig, out)
    return out


def draw_fsm_shift_register() -> Path:
    """Genus fig_5_10 style: 2-lane odd/even shift register, 100% dead-straight datapath."""
    fig, ax = sch.create_schematic(7.9, 3.85, (-1.15, 12.15), (-1.15, 4.58))

    # Rightmost column x_rn to trim all 4 bottom rails cleanly with zero dangling stubs!
    x_stages = [0.90, 4.10, 7.94]
    w_dff = 0.78
    h_dff = 0.78
    x_last_en = x_stages[-1] + 0.45
    x_last_init = x_stages[-1] + 1.15
    x_last_clk = x_stages[-1] + 1.26
    x_last_rn = x_stages[-1] + 1.36 + w_dff + 0.30

    rails = [
        (-0.08, "init", x_last_init),
        (-0.32, "en", x_last_en),
        (-0.56, "clk", x_last_clk),
        (-0.80, "rstn", x_last_rn),
    ]
    for ry, rlbl, rx_end in rails:
        p = sch.draw_port(ax, -0.05, ry, rlbl, direction="in", size=7.2)
        sch.wire(ax, [p, (rx_end, ry)], lw=sch.LW_CTRL, color=sch.INK_CTRL)

    # Anchor lanes by DFF D/Q pin y so m_init -> DFF and m_en -> m_init are DEAD-STRAIGHT horizontal!
    lanes = [
        (3.40, [(1, x_stages[0]), (3, x_stages[1]), (15, x_stages[2])], "rx_pair[1]"),
        (1.30, [(0, x_stages[0]), (2, x_stages[1]), (14, x_stages[2])], "rx_pair[0]"),
    ]

    for l_idx, (y_d, stages, out_lbl) in enumerate(lanes):
        is_bot = l_idx == 1
        prev_q = None
        first_m_en_in1 = None

        for s_idx, (bit, x0) in enumerate(stages):
            # Pin-anchored exact alignment: ZERO slanted wires, ZERO Z-jogs!
            dff = sch.draw_dff(ax, x0 + 1.36, y_d - 0.72 * h_dff, w=w_dff, h=h_dff, name=f"Q[{bit}]")
            m_init = sch.draw_mux2(
                ax, x0 + 0.72, y_d, w=0.34, h=0.56,
                sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True,
            )
            m_en = sch.draw_mux2(
                ax, x0, m_init["in0"][1], w=0.34, h=0.56,
                sel_side="bottom", in0_lbl="0", in1_lbl="1", in0_top=True,
            )

            if s_idx == 0:
                first_m_en_in1 = m_en["in1"]
                sch.wire(ax, [(0.36, first_m_en_in1[1]), first_m_en_in1])
                sch.text(ax, 0.28, first_m_en_in1[1], "1'b0", size=6.2, ha="right")
            elif s_idx == 1:
                sch.wire(ax, [prev_q, (x0 - 0.22, prev_q[1]), (x0 - 0.22, m_en["in1"][1]), m_en["in1"]])
            else:
                sch.wire(ax, [prev_q, (6.66, prev_q[1])])
                ex_lbl = "5,7,9,11,13" if bit == 15 else "4,6,8,10,12"
                sch.draw_ellipsis(ax, 7.14, prev_q[1], dx=0.14, label=ex_lbl, label_dy=0.22, size=5.4)
                sch.wire(ax, [(7.62, prev_q[1]), (7.70, prev_q[1]), (7.70, m_en["in1"][1]), m_en["in1"]])

            # DEAD-STRAIGHT horizontal wires: MUX_en -> MUX_init.in0 and MUX_init -> DFF.D!
            sch.wire(ax, [m_en["out"], m_init["in0"]])
            sch.wire(ax, [m_init["out"], dff["D"]])

            # Local hold feedback Q[bit] -> MUX_en.in0 (clean overhead loop)
            qx_tap = dff["Q"][0] + 0.14
            y_hold = max(dff["Q"][1], m_en["in0"][1]) + 0.34
            sch.wire(ax, [dff["Q"], (qx_tap, dff["Q"][1])])
            sch.dot(ax, qx_tap, dff["Q"][1])
            sch.wire(ax, [(qx_tap, dff["Q"][1]), (qx_tap, y_hold), (x0 - 0.14, y_hold), (x0 - 0.14, m_en["in0"][1]), m_en["in0"]])

            # input_data[bit] stub (clean, no opaque backing)
            in_x = m_init["in1"][0] - 0.10
            sch.wire(ax, [(in_x, m_init["in1"][1] - 0.20), (in_x, m_init["in1"][1]), m_init["in1"]])
            sch.text(ax, in_x + 0.10, m_init["in1"][1] - 0.31, f"in[{bit}]", size=4.8)

            # Continuous Genus-style vertical bus bundle (ZERO body crossings!)
            x_en = x0 + 0.45
            x_init = x0 + 1.15
            x_clk = x0 + 1.26
            x_rn = dff["Q"][0] + 0.30

            y_en_tap = m_en["sel"][1] - 0.12
            y_init_tap = m_init["sel"][1] - 0.12
            y_rn_tap = dff["RN"][1] - 0.12

            sch.wire(ax, [(x_en, y_en_tap), (m_en["sel"][0], y_en_tap), m_en["sel"]])
            sch.wire(ax, [(x_init, y_init_tap), (m_init["sel"][0], y_init_tap), m_init["sel"]])
            sch.wire(ax, [(x_clk, dff["CLK"][1]), dff["CLK"]])
            sch.wire(ax, [(x_rn, y_rn_tap), (dff["RN"][0], y_rn_tap), dff["RN"]])

            if is_bot:
                y_top_d = 3.40
                y_top_m_init_in0 = y_top_d + 0.14
                y_top_en = y_top_m_init_in0 - 0.28 + 0.07 - 0.12
                y_top_init = y_top_d - 0.28 + 0.07 - 0.12
                y_top_clk = y_top_d - 0.72 * h_dff + 0.28 * h_dff
                y_top_rn = y_top_d - 0.72 * h_dff - 0.096 - 0.12

                if s_idx < len(stages) - 1:
                    sch.dot(ax, x_init, -0.08)
                sch.wire(ax, [(x_init, -0.08), (x_init, y_top_init)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
                sch.dot(ax, x_init, y_init_tap)

                if s_idx < len(stages) - 1:
                    sch.dot(ax, x_en, -0.32)
                sch.wire(ax, [(x_en, -0.32), (x_en, y_top_en)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
                sch.dot(ax, x_en, y_en_tap)

                if s_idx < len(stages) - 1:
                    sch.dot(ax, x_clk, -0.56)
                sch.wire(ax, [(x_clk, -0.56), (x_clk, y_top_clk)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
                sch.dot(ax, x_clk, dff["CLK"][1])

                if s_idx < len(stages) - 1:
                    sch.dot(ax, x_rn, -0.80)
                sch.wire(ax, [(x_rn, -0.80), (x_rn, y_top_rn)], lw=sch.LW_CTRL, color=sch.INK_CTRL)
                sch.dot(ax, x_rn, y_rn_tap)

            prev_q = dff["Q"]

        sch.wire(ax, [prev_q, (10.72, prev_q[1])])
        sch.draw_port(ax, 10.72, prev_q[1], out_lbl, direction="out", size=7.2)

    # Lane captions placed in clean open margin (ZERO wires crossing them, NO opaque box!)
    sch.text(ax, 0.76, 4.30, "Odd-bit lane (Q[1] -> Q[3] -> ... -> Q[15])",
             size=6.2, ha="left", weight="bold", color="#333333")
    sch.text(ax, -0.88, 1.98, "Even-bit lane\n(Q[0]..Q[14])",
             size=5.8, ha="left", weight="bold", color="#333333")

    sch.prepare_print(ax)
    sch.audit_geometry(ax, "fsm_shift_register")
    out = OUT_DIR / "preview_fsm_shift.png"
    sch.save_schematic(fig, out)
    return out


def main() -> None:
    verify_fsm_gate_equations()
    p1 = draw_fsm_ctrl_and_counter()
    p2 = draw_fsm_shift_register()
    print(f"Generated:\n  {p1}\n  {p2}")


if __name__ == "__main__":
    main()
