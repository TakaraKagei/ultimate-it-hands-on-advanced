#!/bin/sh
# 仮の線（veth）を作り、MAC アドレスから Linux が作るリンクローカルアドレスを見る。
#   docker run --rm --cap-add NET_ADMIN --sysctl net.ipv6.conf.all.disable_ipv6=0 \
#     --sysctl net.ipv6.conf.default.disable_ipv6=0 -v "$PWD:/work" uitho-lab \
#     sh /work/03-net/07-ipv6-bgp/tools/ll.sh 52:54:00:12:34:56
# docker run に --sysctl net.ipv6.conf.default.addr_gen_mode=3 を足すと、
# MAC ではなく、でたらめな値からアドレスを作る。
set -e
MAC=${1:-52:54:00:12:34:56}
ip link add t0 type veth peer name t1
ip link set t0 address "$MAC"
ip link set t0 up
ip link set t1 up
sleep 2
mode=$(sysctl -n net.ipv6.conf.t0.addr_gen_mode)
addr=$(ip -6 addr show dev t0 scope link | awk '/inet6/ {print $2}')
echo "MAC=$MAC addr_gen_mode=$mode $addr"
