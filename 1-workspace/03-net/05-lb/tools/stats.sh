#!/bin/sh
# 振り分け先ごとの、受けた注文の数を出す
#   sh tools/stats.sh 9001 9002 9003
total=0
for p in "$@"; do
  line=$(curl -s http://127.0.0.1:$p/stats | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['orders'], d['lost_replies'])" 2>/dev/null || echo "0 0")
  n=${line% *}; lost=${line#* }
  echo ":$p $n 件（返事を届けられなかった $lost 件）"; total=$((total + n))
done
echo "合計 $total 件"
