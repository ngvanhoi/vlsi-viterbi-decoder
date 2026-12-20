restoreDesign ./asic/macro_flow/PTN/viterbi_top.enc.dat viterbi_top
gui_show
setDrawView fplan
setLayerPreference allM1 -isVisible 0
setLayerPreference allM2 -isVisible 0
setLayerPreference allM3 -isVisible 0
setLayerPreference allM4 -isVisible 0
setLayerPreference allM5 -isVisible 0
setLayerPreference via -isVisible 0
setLayerPreference stdCell -isVisible 0
setLayerPreference fplan -isVisible 1
setLayerPreference ptn -isVisible 1
setLayerPreference pin -isVisible 1
setLayerPreference power -isVisible 1
fit
after 1500
dumpToGIF ./asic/macro_flow/screenshots/macro_top_floorplan.gif
exit
