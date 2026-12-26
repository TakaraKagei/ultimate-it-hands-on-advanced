#!/bin/sh
# 下り（サーバー→店）に、遅延・帯域・損失を入れる。上りには遅延だけ入れる。
#   sh tools/netem.sh 往復のミリ秒 帯域 損失%      例：sh tools/netem.sh 100 50mbit 0
#   sh tools/netem.sh off                          消す
# ポート 9000（tools/bulk.py）と 8000（review の画像サーバー）に効く。
set -e
tc qdisc del dev lo root 2>/dev/null || true
[ "$1" = "off" ] && { echo "消しました"; exit 0; }
HALF=$(( ${1:-100} / 2 ))
ip link set lo mtu 1500
tc qdisc add dev lo root handle 1: prio
tc qdisc add dev lo parent 1:2 handle 20: netem delay ${HALF}ms limit 100000
tc qdisc add dev lo parent 1:3 handle 30: netem delay ${HALF}ms rate ${2:-50mbit} loss ${3:-0}% limit 100000
for P in 9000 8000; do
  tc filter add dev lo parent 1: protocol ip u32 match ip dport $P 0xffff flowid 1:2
  tc filter add dev lo parent 1: protocol ip u32 match ip sport $P 0xffff flowid 1:3
done
echo "往復 ${1:-100}ミリ秒・下り ${2:-50mbit}・損失 ${3:-0}%"
