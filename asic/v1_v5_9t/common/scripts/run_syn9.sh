set -eu
export LC_ALL=C
for d in "$@"; do
 (cd "$d"
 export ENABLE_CG=0
 if [[ "$d" = */V6_override ]];then export ENABLE_CG=1;fi
 genus -no_gui -batch -files ../common/scripts/syn9.tcl > genus.out 2>&1
 grep '^SYN9_DONE' genus.out || { grep '^Error' genus.out|head; exit 1; }
 echo "$d done")
done
