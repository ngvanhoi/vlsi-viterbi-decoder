#!/usr/bin/env bash
# Capture full-resolution post-synthesis (syn_opt, 340 mapped cells) Cadence Genus
# Schematic Viewer PNGs for viterbi_top and all 5 hierarchical submodules.
#
# Run from the repository root on the lab server:
#   bash asic/macro_flow/07_capture_genus_schematics.sh
set -euo pipefail

NETLIST="./asic/macro_flow/syn/viterbi_top_syn_hier.v"
LIB_DIR="/PDK/sky130_scl_9T_0.0.3/lib"
LIB_FILE="sky130_ss_1.62_125_nldm.lib"
OUTDIR="./asic/macro_flow/screenshots"
LOGFILE="./asic/macro_flow/logs/cap_genus_sch_hires.log"

mkdir -p "$OUTDIR" "$(dirname "$LOGFILE")"

xvfb-run -a -s "-screen 0 2560x1440x24" bash -c '
set -euo pipefail
NETLIST="$1"; LIB_DIR="$2"; LIB_FILE="$3"; OUTDIR="$4"; LOGFILE="$5"

metacity >/dev/null 2>&1 &
WM=$!
sleep 1

FIFO=$(mktemp -u /tmp/genus_sch.XXXX)
mkfifo "$FIFO"
/Cadence/GENUS211/bin/genus -log "$LOGFILE" < "$FIFO" >/dev/null 2>&1 &
GPID=$!
exec 3>"$FIFO"

cleanup() {
    echo "exit" >&3 2>/dev/null || true
    exec 3>&- 2>/dev/null || true
    sleep 1
    kill -9 "$GPID" "$WM" 2>/dev/null || true
    rm -f "$FIFO"
}
trap cleanup EXIT

echo "set_db init_lib_search_path $LIB_DIR" >&3
echo "set_db library $LIB_FILE" >&3
echo "read_netlist $NETLIST -top viterbi_top" >&3
echo "init_design" >&3
echo "gui_show" >&3

WID=""
for i in $(seq 1 40); do
    sleep 1
    WID=$(wmctrl -l | awk "/Genus/{print \$1; exit}")
    if [ -n "$WID" ]; then break; fi
done
if [ -z "$WID" ]; then
    echo "ERROR: Genus window not found" >&2
    exit 1
fi

sleep 4
wmctrl -i -r "$WID" -b add,maximized_vert,maximized_horz
sleep 2
wmctrl -i -r "$WID" -e 0,0,0,2560,1440
sleep 3

# Open Schematic tab in the main pane (click "+" at 847,76 then "Schematic" at 905,141)
python3 - << PY
import ctypes, time
x11 = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype = ctypes.c_void_p
d = x11.XOpenDisplay(None)
dp = ctypes.c_void_p(d)
def click(x, y):
    xtst.XTestFakeMotionEvent(dp, -1, x, y, 0)
    x11.XFlush(dp); time.sleep(0.2)
    xtst.XTestFakeButtonEvent(dp, 1, 1, 0)
    x11.XFlush(dp); time.sleep(0.1)
    xtst.XTestFakeButtonEvent(dp, 1, 0, 0)
    x11.XFlush(dp)
click(847, 76)
time.sleep(0.8)
click(905, 141)
x11.XCloseDisplay(dp)
PY
sleep 2

capture_target() {
    local load_cmd="$1"
    local name="$2"
    echo "$load_cmd" >&3
    sleep 1.5
    echo "gui_clear_sv" >&3
    echo "gui_zoom_fit_sv" >&3
    sleep 2.0
    import -window "$WID" "$OUTDIR/syn_sch_${name}_raw.png"
    echo "Captured $name"
}

capture_target "gui_sv_load [get_db designs viterbi_top]" "viterbi_top"
capture_target "gui_sv_load [get_db hinsts u_fsm]" "fsm_controller"
capture_target "gui_sv_load [get_db hinsts u_bmu]" "bmu"
capture_target "gui_sv_load [get_db hinsts u_acsu]" "acsu"
capture_target "gui_sv_load [get_db hinsts u_smu]" "smu_re"
capture_target "gui_sv_load [get_db hinsts u_min_sel]" "min_selector"

# Auto-crop each raw window capture to pure black Schematic Viewer canvas + 40px padding
python3 - "$OUTDIR" << PY
import os, sys
from PIL import Image, ImageChops

outdir = sys.argv[1]
names = ["viterbi_top", "fsm_controller", "bmu", "acsu", "smu_re", "min_selector"]
for name in names:
    raw = os.path.join(outdir, f"syn_sch_{name}_raw.png")
    out = os.path.join(outdir, f"syn_sch_{name}.png")
    im = Image.open(raw).convert("RGB")
    w, h = im.size
    # Restrict search strictly to the Schematic Viewer pane inside maximized 2560x1440 window
    # (exclude left Design Browser ~x<755, top menubar/tabs/toolbar ~y<150, bottom statusbar ~y>1375)
    px = im.load()
    # Find exact black canvas box inside right pane
    x_min, x_max = 755, w - 5
    y_min, y_max = 150, h - 40
    # Tighten top/left/right/bottom to the pure black interior frame
    while y_min < y_max and sum(px[1400, y_min]) > 30:
        y_min += 1
    while y_max > y_min and sum(px[1400, y_max]) > 30:
        y_max -= 1
    while x_min < x_max and sum(px[x_min, (y_min + y_max) // 2]) > 30:
        x_min += 1
    while x_max > x_min and sum(px[x_max, (y_min + y_max) // 2]) > 30:
        x_max -= 1
    # Step 4px inward to drop thin pane border if any
    pane = im.crop((x_min + 4, y_min + 4, x_max - 4, y_max - 4))
    bg = Image.new("RGB", pane.size, (0, 0, 0))
    diff = ImageChops.difference(pane, bg)
    bbox = diff.getbbox()
    if bbox:
        pad = 40
        pw, ph = pane.size
        cx0 = max(0, bbox[0] - pad)
        cy0 = max(0, bbox[1] - pad)
        cx1 = min(pw, bbox[2] + pad)
        cy1 = min(ph, bbox[3] + pad)
        cropped = pane.crop((cx0, cy0, cx1, cy1))
    else:
        cropped = pane
    cropped.save(out, format="PNG")
    print(f"{out}: pane={pane.size[0]}x{pane.size[1]} -> final={cropped.size[0]}x{cropped.size[1]}")
PY
' _ "$NETLIST" "$LIB_DIR" "$LIB_FILE" "$OUTDIR" "$LOGFILE"
