#!/usr/bin/env python3
"""Redraw report diagrams and charts cleanly at 300 DPI."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(
    os.environ.get(
        "DRAW_DIAGRAM_SCRIPTS",
        str(Path.home() / ".gemini/config/skills/draw-diagram/scripts"),
    )
)
if not SKILL_SCRIPTS.is_dir():
    print(
        f"Note: diagram helper library not found at {SKILL_SCRIPTS}.\n"
        "Set DRAW_DIAGRAM_SCRIPTS to its directory if you need to redraw charts; "
        "all 30 final PNGs are already pre-built in report/diagrams/."
    )
    raise SystemExit(1)
sys.path.insert(0, str(SKILL_SCRIPTS))

import matplotlib.pyplot as plt
import numpy as np
from diagram_style import save_diagram, set_theme

CHART_COLORS = {
    "ink": "#111827", "blue": "#0072B2", "sky": "#56B4E9",
    "green": "#2E8B57", "orange": "#E68A3E", "vermillion": "#D62728",
}

OUT_DIR = Path(__file__).resolve().parent.parent / "diagrams"


def draw_fig_2_3_asic_flow() -> None:
    """Two-row RTL-to-GDSII pipeline with PPA feedback loopback rail."""
    from diagram_style import (
        box_anchor, create_diagram_canvas, draw_box, draw_edge_label,
        draw_group_zone, draw_junction_dot, rounded_ortho_arrow,
    )
    pal = set_theme("soft_pastel")
    fig, ax = create_diagram_canvas(11.6, 5.4)

    # Grouping containers (leaving clean left corridor 0.15..1.70 for feedback rail)
    draw_group_zone(
        ax, 1.75, 2.85, 9.60, 2.25,
        "Front-End: Đặc tả, Thiết kế RTL & Kiểm chứng Chức năng",
        fontsize=8.6,
    )
    draw_group_zone(
        ax, 1.75, 0.25, 9.60, 2.25,
        "Back-End & Sign-off: Tổng hợp Logic, Thiết kế Vật lý & Hậu Layout (Sky130)",
        fontsize=8.6,
    )

    xs = [1.98, 4.34, 6.70, 9.06]
    bw, bh = 2.04, 1.32

    # Top row (left -> right): Steps 1..4
    y_top = 3.12
    b1 = draw_box(
        ax, xs[0], y_top, bw, bh,
        "1. Đặc tả & RTL\nVerilog-2001 (6 khối)\nMô tả kiến trúc RTL",
        facecolor=pal["neutral"], fontsize=8.3,
    )
    b2 = draw_box(
        ax, xs[1], y_top, bw, bh,
        "2. Kiểm tra tĩnh\nVerilator 5.032\nYosys 0.52 (0 latch)",
        facecolor=pal["process"], fontsize=8.3,
    )
    b3 = draw_box(
        ax, xs[2], y_top, bw, bh,
        "3. Mô phỏng RTL\nUnit & System TB\nKiểm chứng chức năng",
        facecolor=pal["process"], fontsize=8.3,
    )
    b4 = draw_box(
        ax, xs[3], y_top, bw, bh,
        "4. Code Coverage\nQuestaSim 2021.2\nĐo phủ 5 tiêu chí",
        facecolor=pal["output"], fontsize=8.3,
    )

    # Bottom row (right -> left): Steps 5..8
    y_bot = 0.52
    b5 = draw_box(
        ax, xs[3], y_bot, bw, bh,
        "5. Tổng hợp Logic\nCadence Genus 21.19\nNetlist cổng (SDC)",
        facecolor=pal["setup"], fontsize=8.3,
    )
    b6 = draw_box(
        ax, xs[2], y_bot, bw, bh,
        "6. Thiết kế Vật lý\nCadence Innovus 21.19\nFloorplan, CTS, Route",
        facecolor=pal["setup"], fontsize=8.3,
    )
    b7 = draw_box(
        ax, xs[1], y_bot, bw, bh,
        "7. Hậu Layout GLS\nCadence Xcelium 24.09\nMô phỏng SDF & VCD",
        facecolor=pal["wait"], fontsize=8.3,
    )
    b8 = draw_box(
        ax, xs[0], y_bot, bw, bh,
        "8. Sign-off & GDSII\nSTA, Power, DRC\nXuất layout GDSII",
        facecolor=pal["output"], fontsize=8.3,
    )

    # Solid primary pipeline arrows
    rounded_ortho_arrow(ax, [box_anchor(b1, "right"), box_anchor(b2, "left")])
    rounded_ortho_arrow(ax, [box_anchor(b2, "right"), box_anchor(b3, "left")])
    rounded_ortho_arrow(ax, [box_anchor(b3, "right"), box_anchor(b4, "left")])
    rounded_ortho_arrow(ax, [box_anchor(b4, "bottom"), box_anchor(b5, "top")])
    rounded_ortho_arrow(ax, [box_anchor(b5, "left"), box_anchor(b6, "right")])
    rounded_ortho_arrow(ax, [box_anchor(b6, "left"), box_anchor(b7, "right")])
    rounded_ortho_arrow(ax, [box_anchor(b7, "left"), box_anchor(b8, "right")])

    # Dashed feedback loop outside left margin
    rail_x = 0.90
    rounded_ortho_arrow(
        ax,
        [box_anchor(b8, "left"), (rail_x, 1.18), (rail_x, 3.78), box_anchor(b1, "left")],
        ls="--",
    )
    draw_edge_label(
        ax, rail_x, 2.48,
        "Vòng lặp tối ưu PPA\n(Baseline -> Tối ưu)",
        fontsize=7.8,
    )

    save_diagram(fig, OUT_DIR / "fig_2_3_asic_flow")


def draw_fig_5_1_opt_arch() -> None:
    """Hardware architecture diagram of Optimized 57-FF RTL (sharp 90-deg turns)."""
    from diagram_style import (
        box_anchor, create_diagram_canvas, draw_box, draw_edge_label,
        draw_group_zone, draw_junction_dot, rounded_ortho_arrow,
    )
    pal = set_theme("soft_pastel")
    fig, ax = create_diagram_canvas(11.8, 5.2)

    draw_group_zone(
        ax, 0.25, 0.25, 11.30, 4.70,
        "viterbi_top — Bản Tối ưu (57 Flip-Flop, giảm 16 bit thanh ghi so với Baseline)",
        radius=0.06,
        fontsize=8.6,
    )

    # Column 1: FSM & BMU
    b_fsm = draw_box(
        ax, 0.55, 2.90, 2.35, 1.48,
        "fsm_controller (21 FF)\nstate[1:0], step_cnt[2:0]\nin_shift_reg[15:0]\nPhát: init, en, done, rx_pair",
        facecolor=pal["neutral"], radius=0.04, fontsize=8.0,
    )
    b_bmu = draw_box(
        ax, 0.55, 0.55, 2.35, 1.40,
        "bmu (Tổ hợp, 0 FF)\nDùng chung s = rx1 ^ rx2\nXuất: bm_00..11[1:0]",
        facecolor=pal["neutral"], radius=0.04, fontsize=8.0,
    )

    # Column 2: ACSU & SMU_RE (Core process)
    b_acsu = draw_box(
        ax, 3.85, 2.90, 2.65, 1.48,
        "1. acsu (12 FF)\nPM 5 -> 3 bit (INIT = 4)\nCộng không dấu (max = 7)\nXuất: pm_sXX[2:0], surv_dec",
        facecolor=pal["process"], radius=0.04, fontsize=8.0,
    )
    b_smu = draw_box(
        ax, 3.85, 0.55, 2.65, 1.40,
        "2. smu_re (24 FF)\nLưu 4x6 FF h00..h11[7:2]\nNối cứng 2 bit LSB trạng thái\nXuất: hist_s00..11[7:0]",
        facecolor=pal["process"], radius=0.04, fontsize=8.0,
    )

    # Column 3 & 4: Min Selector & Output Gating
    b_min = draw_box(
        ax, 7.45, 1.65, 2.20, 1.75,
        "3a. min_selector (0 FF)\n6 bộ CMP 3-bit song song\nGiải mã one-hot sel_00..11\nƯu tiên S00 > S01 > S10 > S11",
        facecolor=pal["output"], radius=0.04, fontsize=8.0,
    )
    b_gate = draw_box(
        ax, 10.15, 1.80, 1.25, 1.45,
        "3b. Output\nGating\nKhóa cổng ra\ntrong pha giải mã",
        facecolor=pal["wait"], radius=0.04, fontsize=8.0,
    )

    # Sharp 90-degree orthogonal routing (rad=0.0)
    # fsm -> bmu
    rounded_ortho_arrow(
        ax, [box_anchor(b_fsm, "bottom"), box_anchor(b_bmu, "top")], rad=0.0
    )
    draw_edge_label(ax, 1.725, 2.42, "rx_pair[1:0]", fontsize=7.8)

    # fsm -> acsu (init, en) with junction branch down to smu_re
    rounded_ortho_arrow(
        ax, [(2.90, 3.88), (3.85, 3.88)], rad=0.0, ls="--"
    )
    draw_edge_label(ax, 3.37, 4.10, "init, en", fontsize=7.8)
    jx = 3.20
    draw_junction_dot(ax, jx, 3.88)
    rounded_ortho_arrow(
        ax, [(jx, 3.88), (jx, 1.00), (3.85, 1.00)], rad=0.0, ls="--"
    )

    # bmu -> acsu
    rounded_ortho_arrow(
        ax, [(2.90, 1.45), (3.48, 1.45), (3.48, 3.38), (3.85, 3.38)], rad=0.0
    )
    draw_edge_label(ax, 3.48, 2.42, "bm_00..11", fontsize=7.8)

    # acsu -> smu_re
    rounded_ortho_arrow(
        ax, [box_anchor(b_acsu, "bottom"), box_anchor(b_smu, "top")], rad=0.0
    )
    draw_edge_label(ax, 5.175, 2.42, "surv_dec[3:0]", fontsize=7.8)

    # acsu -> min_selector
    rounded_ortho_arrow(
        ax, [(6.50, 3.64), (6.98, 3.64), (6.98, 2.86), (7.45, 2.86)], rad=0.0
    )
    draw_edge_label(ax, 6.98, 3.86, "pm_sXX[2:0]", fontsize=7.8)

    # smu_re -> min_selector
    rounded_ortho_arrow(
        ax, [(6.50, 1.25), (6.98, 1.25), (6.98, 2.18), (7.45, 2.18)], rad=0.0
    )
    draw_edge_label(ax, 6.98, 1.02, "hist_sXX[7:0]", fontsize=7.8)

    # min_selector -> Output Gating
    rounded_ortho_arrow(
        ax, [box_anchor(b_min, "right"), box_anchor(b_gate, "left")], rad=0.0
    )
    draw_edge_label(ax, 9.90, 2.75, "raw_out", fontsize=7.5)

    save_diagram(fig, OUT_DIR / "fig_5_1_opt_arch")


def draw_fig_5_8_genus_submodules() -> None:
    """Two-panel horizontal bar chart for Genus submodule Area and Power."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.8), dpi=300)
    stroke = CHART_COLORS["ink"]

    labels = [
        "u_acsu\n(acsu)",
        "u_smu\n(smu_re)",
        "u_fsm\n(fsm_controller)",
        "u_min_sel\n(min_selector)",
        "u_bmu\n(bmu)",
    ]
    areas = [1601.60, 1573.03, 1352.12, 618.93, 57.13]
    powers = [0.3885, 0.3542, 0.2479, 0.1234, 0.0131]
    y = np.arange(len(labels))

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(stroke)
        ax.spines["bottom"].set_color(stroke)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)
        ax.tick_params(axis="both", colors=stroke, labelsize=8.3)
        ax.grid(axis="x", color="#E5E7EB", linestyle="--", linewidth=0.7, alpha=0.85, zorder=0)
        ax.set_axisbelow(True)

    bar_colors = [
        CHART_COLORS["blue"],
        CHART_COLORS["sky"],
        CHART_COLORS["sky"],
        "#9CA3AF",
        "#D1D5DB",
    ]
    b_left = ax1.barh(y, areas, height=0.56, color=bar_colors, edgecolor=stroke, linewidth=0.9, zorder=3)
    ax1.set_yticks(y, labels=labels)
    ax1.invert_yaxis()
    ax1.set_xlabel("Diện tích Cell (µm²)", fontsize=8.8)
    ax1.set_title("(a) Diện tích Cell theo Submodule", fontsize=9.2, pad=8)
    ax1.set_xlim(0, 2120)
    for bar, val in zip(b_left, areas):
        ax1.text(
            val + 28, bar.get_y() + 0.5 * bar.get_height(),
            f"{val:.2f} µm²".replace(".", ","), va="center", ha="left", fontsize=8.0, color=stroke,
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 1.0}, zorder=5,
        )

    b_right = ax2.barh(y, powers, height=0.56, color=bar_colors, edgecolor=stroke, linewidth=0.9, zorder=3)
    ax2.set_yticks(y, labels=[""] * len(labels))
    ax2.invert_yaxis()
    ax2.set_xlabel("Tổng công suất góc SS (mW)", fontsize=8.8)
    ax2.set_title("(b) Công suất Tổng hợp theo Submodule", fontsize=9.2, pad=8)
    ax2.set_xlim(0, 0.51)
    ax2.xaxis.set_major_formatter(lambda x, _: f"{x:.1f}".replace(".", ","))
    for bar, val in zip(b_right, powers):
        ax2.text(
            val + 0.008, bar.get_y() + 0.5 * bar.get_height(),
            f"{val:.4f} mW".replace(".", ","), va="center", ha="left", fontsize=8.0, color=stroke,
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 1.0}, zorder=5,
        )

    fig.subplots_adjust(left=0.14, right=0.97, top=0.87, bottom=0.17, wspace=0.12)
    save_diagram(fig, OUT_DIR / "fig_5_8_genus_submodules")


def draw_fig_6_14_sta_power() -> None:
    """Two-panel chart: (a) STA slack across stages, (b) 5-Macro Post-Layout power by PVT."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.3), dpi=300)
    stroke = "#2B2B2B"

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(stroke)
        ax.spines["bottom"].set_color(stroke)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)
        ax.tick_params(axis="both", colors=stroke, labelsize=8.1)
        ax.set_axisbelow(True)

    # Panel (a): STA slacks (Baseline -> Genus Hier -> 5-Macro Post-Route)
    stages = [
        "Baseline Genus\nSetup (SS)",
        "Tối ưu Genus (Hier)\nSetup (SS)",
        "5-Macro Post-Route\nSetup (SS, Prop)",
        "5-Macro Post-Route\nHold (FF, Prop)",
    ]
    slacks = [0.0059, 0.3876, 0.148, 0.176]
    c_sta = ["#9CA3AF", "#6FA8DC", CHART_COLORS["green"], "#4E79A7"]
    y1 = np.arange(len(stages))
    ax1.grid(axis="x", color="#E5E7EB", linestyle="--", linewidth=0.7, alpha=0.85, zorder=0)
    bars1 = ax1.barh(y1, slacks, height=0.52, color=c_sta, edgecolor=stroke, linewidth=0.9, zorder=3)
    ax1.set_yticks(y1, labels=stages)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 0.54)
    ax1.xaxis.set_major_formatter(lambda x, _: f"{x:.1f}".replace(".", ","))
    ax1.set_xlabel("Timing Slack (ns)", fontsize=8.8)
    ax1.set_title("(a) Setup/Hold Slack qua các giai đoạn", fontsize=9.2, pad=26)
    for bar, val in zip(bars1, slacks):
        ax1.text(
            val + 0.012, bar.get_y() + 0.5 * bar.get_height(),
            f"+{val:.3f} ns".replace(".", ","), va="center", ha="left", fontsize=8.0, color=stroke,
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 1.0}, zorder=5,
        )

    # Panel (b): Stacked power bars across views (5-Macro Post-Route)
    views = [
        "Vectorless\nSS (1,62 V)",
        "Vectorless\nTT (1,80 V)",
        "VCD\nSS (1,62 V)",
        "VCD\nTT (1,80 V)",
        "VCD\nFF (1,98 V)",
    ]
    internal = np.array([0.6694, 0.9375, 0.6744, 0.8808, 1.1183])
    switching = np.array([0.3372, 0.4090, 0.3381, 0.4097, 0.4371])
    totals = np.array([1.0074, 1.3468, 1.0132, 1.2908, 1.5587])
    x2 = np.arange(len(views))

    ax2.grid(axis="y", color="#E5E7EB", linestyle="--", linewidth=0.7, alpha=0.85, zorder=0)
    ax2.bar(
        x2, internal, width=0.54, label="Internal",
        color="#4E79A7", edgecolor=stroke, linewidth=0.9, zorder=3,
    )
    ax2.bar(
        x2, switching, bottom=internal, width=0.54, label="Switching",
        color=CHART_COLORS["orange"], edgecolor=stroke, linewidth=0.9, zorder=3,
    )
    ax2.axhline(
        1.50, color=CHART_COLORS["vermillion"], linestyle="--", linewidth=1.3,
        label="Giới hạn ≤ 1,50 mW", zorder=4,
    )
    ax2.set_xticks(x2, labels=views)
    ax2.set_ylim(0, 1.92)
    ax2.yaxis.set_major_formatter(lambda x, _: f"{x:.2f}".replace(".", ","))
    ax2.set_ylabel("Công suất (mW)", fontsize=8.8)
    ax2.set_title("(b) Phân bổ công suất sau layout theo PVT", fontsize=9.2, pad=26)
    for idx, tot in enumerate(totals):
        c_lbl = CHART_COLORS["green"] if idx == 3 else (CHART_COLORS["vermillion"] if tot > 1.50 else stroke)
        ax2.text(
            idx, tot + 0.04, f"{tot:.3f}".replace(".", ","),
            ha="center", va="bottom", fontsize=8.0, color=c_lbl,
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.8}, zorder=5,
        )
    ax2.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3,
        fontsize=7.6, frameon=False, handlelength=1.6, columnspacing=1.0,
    )

    fig.subplots_adjust(left=0.18, right=0.98, top=0.82, bottom=0.15, wspace=0.28)
    save_diagram(fig, OUT_DIR / "fig_6_14_sta_power")


def draw_fig_6_8_ppa_sweep() -> None:
    """Three-panel chart: 4-point frequency sweep (200 / 225.2 / 250 / 266 MHz)."""
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(11.6, 4.4), dpi=300)
    stroke = CHART_COLORS["ink"]

    freqs = ["200,0 MHz\n(5,00 ns)*", "225,2 MHz\n(4,44 ns)", "250,0 MHz\n(4,00 ns)", "266,0 MHz\n(3,76 ns)"]
    x = np.arange(len(freqs))

    for ax in (ax1, ax2, ax3):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(stroke)
        ax.spines["bottom"].set_color(stroke)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)
        ax.tick_params(axis="both", colors=stroke, labelsize=7.9)
        ax.grid(axis="y", color="#E5E7EB", linestyle="--", linewidth=0.7, alpha=0.85, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xticks(x, labels=freqs)

    # Panel (a): STA Slacks
    setup = [0.950, 0.139, 0.207, 0.025]
    hold = [0.078, 0.078, 0.086, 0.111]
    ax1.plot(x, setup, marker="o", lw=1.8, ms=5.5, color=CHART_COLORS["blue"], label="Setup (SS)", zorder=4)
    ax1.plot(x, hold, marker="s", lw=1.6, ms=5.0, color=CHART_COLORS["green"], label="Hold (FF)", zorder=4)
    ax1.axhline(0.0, color=CHART_COLORS["vermillion"], ls="--", lw=1.1, label="0 ns", zorder=2)
    ax1.set_ylim(-0.15, 1.15)
    ax1.set_xlim(-0.35, 3.35)
    ax1.set_ylabel("Timing Slack (ns)", fontsize=8.6)
    ax1.set_title("(a) Biên thời gian STA (ns)", fontsize=9.0, pad=26)
    for i, val in enumerate(setup):
        if i == 3:
            ax1.text(
                i, val - 0.048, f"+{val:.3f}",
                ha="center", va="top", fontsize=7.6, color=CHART_COLORS["blue"],
                bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
            )
        else:
            ax1.text(
                i, val + 0.048, f"+{val:.3f}",
                ha="center", va="bottom", fontsize=7.6, color=CHART_COLORS["blue"],
                bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
            )
    for i, val in enumerate(hold):
        y_off = -0.045 if i in (0, 1, 2) else 0.048
        va = "top" if y_off < 0 else "bottom"
        ax1.text(
            i, val + y_off, f"+{val:.3f}",
            ha="center", va=va, fontsize=7.5, color=CHART_COLORS["green"],
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
        )
    ax1.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3,
        fontsize=7.3, frameon=False, handlelength=1.4, columnspacing=0.8,
    )

    # Panel (b): Core & Die Area
    y_base = 5600
    core = [6067, 6139, 6208, 6260]
    die = [6806, 6879, 6951, 7009]
    w = 0.36
    ax2.bar(
        x - 0.5 * w, [v - y_base for v in core], bottom=y_base,
        width=w, color="#9CA3AF", edgecolor=stroke, lw=0.8, label="Core", zorder=3,
    )
    die_colors = [CHART_COLORS["blue"], CHART_COLORS["blue"], CHART_COLORS["blue"], CHART_COLORS["vermillion"]]
    ax2.bar(
        x + 0.5 * w, [v - y_base for v in die], bottom=y_base,
        width=w, color=die_colors, edgecolor=stroke, lw=0.8, label="Die", zorder=3,
    )
    ax2.axhline(7000, color=CHART_COLORS["vermillion"], ls="--", lw=1.2, label="<= 7000", zorder=4)
    ax2.set_ylim(y_base, 7280)
    ax2.set_ylabel("Diện tích (µm²)", fontsize=8.6)
    ax2.set_title("(b) Diện tích Core & Die (µm²)", fontsize=9.0, pad=26)
    for i, val in enumerate(die):
        y_lbl = 7045 if i == 2 else (val + 35)
        c_lbl = CHART_COLORS["vermillion"] if val > 7000 else stroke
        ax2.text(
            i + 0.5 * w, y_lbl, f"{val}",
            ha="center", va="bottom", fontsize=7.5, color=c_lbl,
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
        )
    ax2.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3,
        fontsize=7.3, frameon=False, handlelength=1.4, columnspacing=0.9,
    )

    # Panel (c): VCD Power TT & SS
    pwr_tt = [1.329, 1.516, 1.731, 1.957]
    pwr_ss = [1.023, 1.164, 1.336, 1.550]
    ax3.plot(x, pwr_tt, marker="o", lw=1.8, ms=5.5, color=CHART_COLORS["vermillion"], label="VCD TT", zorder=4)
    ax3.plot(x, pwr_ss, marker="^", lw=1.6, ms=5.5, color=CHART_COLORS["blue"], label="VCD SS", zorder=4)
    ax3.axhline(1.50, color=CHART_COLORS["vermillion"], ls="--", lw=1.2, label="<= 1,50", zorder=2)
    ax3.set_ylim(0.82, 2.18)
    ax3.set_xlim(-0.35, 3.35)
    ax3.set_ylabel("Tổng công suất (mW)", fontsize=8.6)
    ax3.set_title("(c) Công suất VCD theo tần số (mW)", fontsize=9.0, pad=26)
    for i, val in enumerate(pwr_tt):
        ax3.text(
            i, val + 0.055, f"{val:.3f}",
            ha="center", va="bottom", fontsize=7.6,
            color=CHART_COLORS["green"] if i == 0 else CHART_COLORS["vermillion"],
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
        )
    for i, val in enumerate(pwr_ss):
        ax3.text(
            i, val - 0.055, f"{val:.3f}",
            ha="center", va="top", fontsize=7.5, color=CHART_COLORS["blue"],
            bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 0.6}, zorder=5,
        )
    ax3.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3,
        fontsize=7.3, frameon=False, handlelength=1.4, columnspacing=0.8,
    )

    fig.subplots_adjust(left=0.06, right=0.985, top=0.81, bottom=0.15, wspace=0.28)
    save_diagram(fig, OUT_DIR / "fig_6_8_ppa_sweep")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["--charts-only"]:
        draw_fig_5_8_genus_submodules()
        draw_fig_6_14_sta_power()
        return
    draw_fig_2_3_asic_flow()
    draw_fig_5_1_opt_arch()
    draw_fig_5_8_genus_submodules()
    draw_fig_6_14_sta_power()
    print("Generated 5 redrawn figures (PNG + SVG) in", OUT_DIR)


if __name__ == "__main__":
    main()
