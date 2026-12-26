#!/bin/sh
# lo に遅延と損失を入れる（コンテナの中で。--cap-add NET_ADMIN が必要）
#   sh tools/netem.sh 100 2     # 往復100ミリ秒・損失2%（片道50ミリ秒、両方向に損失）
#   sh tools/netem.sh off
set -e
tc qdisc del dev lo root 2>/dev/null || true
[ "$1" = "off" ] && { ip link set lo mtu 65536; echo "消しました"; exit 0; }
ip link set lo mtu 1500
half=$(( $1 / 2 ))
tc qdisc add dev lo root netem delay ${half}ms loss ${2:-0}% limit 100000
echo "往復${1}ミリ秒・損失${2:-0}%（MTU 1500）"
