set db_path $env(CAP_DB)
set top_name $env(CAP_TOP)
set out_gif $env(CAP_OUT)
set mode $env(CAP_MODE)

restoreDesign $db_path $top_name
gui_show
if {$mode eq "floorplan"} {
    setLayerPreference allM1 -isVisible 0
    setLayerPreference allM2 -isVisible 0
    setLayerPreference allM3 -isVisible 1
    setLayerPreference allM4 -isVisible 1
    setLayerPreference allM5 -isVisible 0
    setLayerPreference fplan -isVisible 1
    setLayerPreference ptn -isVisible 1
    setLayerPreference pin -isVisible 1
    setLayerPreference stdCell -isVisible 0
    fit
} elseif {$mode eq "assembled"} {
    setLayerPreference allM1 -isVisible 1
    setLayerPreference allM2 -isVisible 1
    setLayerPreference allM3 -isVisible 1
    setLayerPreference allM4 -isVisible 1
    setLayerPreference allM5 -isVisible 1
    setLayerPreference stdCell -isVisible 1
    setLayerPreference fplan -isVisible 1
    fit
} else {
    setLayerPreference allM1 -isVisible 1
    setLayerPreference allM2 -isVisible 1
    setLayerPreference allM3 -isVisible 1
    setLayerPreference allM4 -isVisible 1
    setLayerPreference allM5 -isVisible 0
    setLayerPreference stdCell -isVisible 1
    setLayerPreference pin -isVisible 1
    fit
}
after 1200
dumpToGIF $out_gif
exit
