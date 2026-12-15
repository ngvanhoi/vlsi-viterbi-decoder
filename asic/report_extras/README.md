# Handover Guide — ASIC Reports, Layouts & Coverage (`final-v9c`)

Branch `final-v9c` bundles **both** the 5-bit Baseline (`v8`) and the signed-off 3-bit Optimized (`v9c`, `200 MHz`) datasets in clearly separated directories so report writers never mix versions.

---

## 1. Directory Map

### A. Optimized Design — `v9c` (`200 MHz`, Official Sign-Off)
| Path | Contents | Use in Report |
| :--- | :--- | :--- |
| `asic/reports/` | Flattened Top Genus (`329` cells / `57` FF / `5141.88 um²` / `+674.7 ps`) & Innovus Sign-off (`353` cells / Core `6067.42 um²` / Die `6805.90 um²` / Setup `+0.950 ns` / Hold `+0.078 ns` / VCD TT `1.329 mW` / `0 DRC` / `0 Conn`) | Official Top Synthesis, Post-Route Sign-off & Pre- vs Post-Layout comparison |
| `asic/results/` | `viterbi_top.gds`, `viterbi_top_pnr.{v,sdf,enc}`, `viterbi_top_syn.{v,sdc}` | Sign-off deliverables & GLS inputs |
| `asic/report_extras/hier_v9c/` | Preserve-hierarchy Genus & Innovus PPA broken down across all 5 submodules (`u_acsu`, `u_smu`, `u_fsm`, `u_min_sel`, `u_bmu`), plus `35,075/35,075` GLS & `100%` VCD (`459/459`) | Submodule PPA breakdown tables |
| `asic/report_extras/stages_v9c/` | `pre_cts_*.rpt`, `post_cts_*.rpt`, `post_cts_clock_trees.rpt`, `post_cts_skew_groups.rpt`, `post_route_*.rpt`, and 5 real color Innovus PNGs (`fig_01_floorplan_pins.png` .. `fig_05_final_layout.png`) | Pre-CTS vs Post-CTS table & Innovus layout figures |
| `sim/cov_html_v9c/index.html` | QuestaSim DUT-only HTML Code Coverage (`138/138 = 100.00%`: Stmt `79/79`, Branch `39/39`, Expr `10/10`, FSM States `4/4`, FSM Trans `6/6`) | Optimized RTL coverage screenshot (`100%` green summary) |

### B. Baseline Design — `v8` (`200 MHz`, 5-bit Original RTL, Tag `v8-5bit-pnr`)
| Path | Contents | Use in Report |
| :--- | :--- | :--- |
| `asic/report_extras/baseline_v8/` | Complete isolated Genus (`423` cells / `67` FF / `6356.89 um²` / `+5.9 ps` / SS `1.552 mW`), Innovus (`445` cells / StdCell `6583.51 um²` / Core `7503.34 um²` / Die `8322.23 um²` / Setup `+0.073 ns` / Hold `+0.084 ns` / VCD TT `1.617 mW` / `0 DRC`), `xrun_v8.log` (`35,075/35,075`), `vcd_power_v8.log` (`550/550 = 100%`) | Baseline PPA bottleneck & Baseline vs Optimized comparison table |
| `sim/cov_html_v8/index.html` | QuestaSim DUT-only HTML Code Coverage for `v8-5bit-pnr` (`143/143 = 100.00%`: Stmt `78/78`, Branch `45/45`, Expr `10/10`, FSM States `4/4`, FSM Trans `6/6`) | Baseline RTL coverage screenshot (`100%` green summary) |

---

## 2. Verified Frequency Sweep (`v9c` RTL across Git Tags)

All 4 points run the identical `v9c` 3-bit RTL (`57` FFs) on `sky130_scl_9T` with `0 DRC`, `0 Connectivity`, `0 Unplaced IO`, and `35,075/35,075` Xcelium SDF GLS `0 FAIL`:

| Milestone / Git Tag | $F_{\text{clk}}$ (MHz) | Period (ns) | Setup Slack (ns) | Hold Slack (ns) | Die Area ($\mu\text{m}^2$) | VCD `view_ss` (mW) | VCD `view_tt` (mW) | VCD `view_ff` (mW) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`v9c-3bit-ppa` (`v9c`, Sign-off)** | **200.0** | **5.00** | **+0.950** | **+0.078** | **6805.902** | **1.0225** | **1.3293** | **1.5674** |
| `v10a-225mhz` (`v10a`) | 225.2 | 4.44 | +0.139 | +0.078 | 6878.693 | 1.1643 | 1.5160 | 1.7855 |
| `v10b-250mhz` (`v10b`) | 250.0 | 4.00 | +0.207 | +0.086 | 6951.483 | 1.3360 | 1.7311 | 2.0296 |
| `v10c-266mhz` (`v10c`) | 266.0 | 3.76 | +0.025 | +0.111 | 7008.827 | 1.5498 | 1.9575 | 2.2812 |
