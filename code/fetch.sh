# fetch.sh URL OUT SIZE SHA PARTS
set -e; u=$1 o=$2 n=$3 h=$4 p=$5; s=$(( (n+p-1)/p )); d=$(mktemp -d "$o.parts.XXXX")
for i in $(seq 0 $((p-1))); do a=$((i*s)); b=$((a+s-1)); [ $b -ge $n ] && b=$((n-1)); curl -sfL --retry 8 --retry-all-errors --speed-limit 20000 --speed-time 20 -r $a-$b -o $d/$(printf %03d $i) "$u" & done; wait
cat $d/* > "$o"; echo "$h  $o" | shasum -a 256 -c - && rm -r "$d"
