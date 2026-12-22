# Capture Power Grid (pre-partition) and Clock Tree (post-assembly) of 5-Macro flow
restoreDesign ./asic/macro_flow/top_floorplan.enc.dat viterbi_top
gui_show
setDrawView fplan
setLayerPreference allM1 -isVisible 1
setLayerPreference allM2 -isVisible 0
setLayerPreference allM3 -isVisible 1
setLayerPreference allM4 -isVisible 1
setLayerPreference allM5 -isVisible 0
setLayerPreference via -isVisible 1
setLayerPreference stdCell -isVisible 0
setLayerPreference fplan -isVisible 1
setLayerPreference ptn -isVisible 1
setLayerPreference pin -isVisible 1
setLayerPreference power -isVisible 1
fit
after 1500
dumpToGIF ./asic/macro_flow/screenshots/macro_power_grid.gif

freeDesign
restoreDesign ./asic/macro_flow/results/viterbi_top_macro.enc.dat viterbi_top
gui_show
setDrawView place

# Capture CTS highlighting clock nets & buffers clearly
catch { highlight_timing_report }
set clk_nets [dbGet [dbGet top.nets.isClock 1 -p].name]
set clk_insts [dbGet [dbGet top.insts.cell.name *CLK* -p2].name]
set ff_insts [dbGet [dbGet top.insts.cell.name DFF* -p2].name]
puts "=== CTS NETS ($clk_nets) ==="
puts "=== CTS BUFS/INVS count=[llength $clk_insts] FF count=[llength $ff_insts] ==="

# Candidate 1: Only clock nets + clock cells + FFs over floorplan/partitions
setLayerPreference allM1 -isVisible 0
setLayerPreference allM2 -isVisible 0
setLayerPreference allM3 -isVisible 0
setLayerPreference allM4 -isVisible 0
setLayerPreference allM5 -isVisible 0
setLayerPreference via -isVisible 0
setLayerPreference stdCell -isVisible 1
setLayerPreference fplan -isVisible 1
setLayerPreference ptn -isVisible 1
setLayerPreference pin -isVisible 1
setLayerPreference power -isVisible 0
setLayerPreference net -isVisible 0
setLayerPreference clock -isVisible 1
catch { selectNet $clk_nets }
catch { gui_highlight -color yellow }
catch { deselectAll }
catch { selectInst $clk_insts }
catch { gui_highlight -color red }
catch { deselectAll }
fit
after 1500
dumpToGIF ./asic/macro_flow/screenshots/macro_cts_clean.gif

# Candidate 2: Classic Innovus CTS view with ctd_win or highlighted routed clock nets
setLayerPreference allM1 -isVisible 1
setLayerPreference allM2 -isVisible 1
setLayerPreference allM3 -isVisible 1
setLayerPreference allM4 -isVisible 1
setLayerPreference allM5 -isVisible 1
setLayerPreference via -isVisible 1
setLayerPreference clock -isVisible 1
setLayerPreference power -isVisible 0
setLayerPreference net -isVisible 0
fit
after 1500
dumpToGIF ./asic/macro_flow/screenshots/macro_cts.gif

# Candidate 3: Open Clock Tree Debugger window if available
catch {
    setLayerPreference net -isVisible 1
    setLayerPreference power -isVisible 1
    gui_dim_foreground -lightness_level high
    ctd_win -id ctd_macro
    after 1500
    dumpToGIF ./asic/macro_flow/screenshots/macro_cts_ctd.gif
}
exit
