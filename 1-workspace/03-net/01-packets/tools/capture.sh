#!/bin/sh
# 遅延と損失を入れて、店のアプリとサーバーのやり取りを記録する（Linux の実験室の中で動かす）。
#   docker run --rm -it --cap-add NET_ADMIN -v "$PWD:/work" uitho-lab     # 1-workspace で
#   cd /work/03-net/01-packets && sh tools/capture.sh 2
# 引数：下りの損失の割合（%）と、呼ぶ回数（ふつうは200）。結果は out/ に書く。
# 記録（tcpdump）には、店に届いたパケットだけが残る（途中で落ちたパケットは残らない）。
set -e
LOSS=${1:-2}
N=${2:-200}
mkdir -p out
rm -f out/server.log out/client.csv out/capture.pcap
ip link set lo mtu 1500                                      # ふつうの回線と同じ大きさに区切る
tc qdisc del dev lo root 2>/dev/null || true
# 上り（店→サーバー）は10ミリ秒の遅れだけ。下り（サーバー→店）は10ミリ秒の遅れと、損失。
tc qdisc add dev lo root handle 1: prio
tc qdisc add dev lo parent 1:2 handle 20: netem delay 10ms
tc qdisc add dev lo parent 1:3 handle 30: netem delay 10ms loss "${LOSS}%"
tc filter add dev lo parent 1: protocol ip u32 match ip dport 8080 0xffff flowid 1:2
tc filter add dev lo parent 1: protocol ip u32 match ip sport 8080 0xffff flowid 1:3
python3 tools/server.py 8080 out/server.log & SRV=$!
tcpdump -i lo -w out/capture.pcap -s 200 'tcp port 8080' 2>/dev/null & TCP=$!
sleep 1
python3 tools/client.py 8080 "$N" out/client.csv
sleep 1
kill $TCP $SRV
wait 2>/dev/null || true
tc qdisc del dev lo root
echo "out/ に capture.pcap・client.csv・server.log を作りました（下りの損失 ${LOSS}%）"
