#!/bin/sh
# 練習用の、本店と3つの店のネットワークを、コンテナの中に作る（ネットワーク名前空間）。
#   docker run --rm -it --privileged -v "$PWD:/work" uitho-lab     # 1-workspace で
#   cd /work/03-net/08-incident && sh tools/lab.sh up
#
#   本店 hq ─ r2a ══(VPN、MTU 1380)══ r1a ─ store007（10.7.0.2）
#      └──── r2b ══(VPN、MTU 1380)══ r1b ─ store012（10.12.0.2）
#              └──────────────────────── store001（10.1.0.2、VPN なし）
#
#   sh tools/lab.sh up              作る（r2a は、ICMP を全部捨てる設定）
#   sh tools/lab.sh icmp on|off     r2a が ICMP を通す（on）/ 捨てる（off）
#   sh tools/lab.sh mss 1340|off    store007 が SYN で伝える MSS を小さくする（MSS の書きかえのまね）
#   sh tools/lab.sh probe on|off    本店の TCP が、自分で MTU を探る（tcp_mtu_probing）
#   sh tools/lab.sh down            片付ける
#   ip netns exec hq <コマンド>      本店の中でコマンドを動かす（store007 なども同じ）
set -e
NS="hq r2a r2b r1a r1b store007 store012 store001"

pair() { # pair 名前空間1 名前1 アドレス1 名前空間2 名前2 アドレス2 [MTU]
  ip link add "$2" netns "$1" type veth peer name "$5" netns "$4"
  ip -n "$1" addr add "$3" dev "$2"
  ip -n "$4" addr add "$6" dev "$5"
  if [ -n "$7" ]; then ip -n "$1" link set "$2" mtu "$7"; ip -n "$4" link set "$5" mtu "$7"; fi
  ip -n "$1" link set "$2" up
  ip -n "$4" link set "$5" up
}

up() {
  for n in $NS; do ip netns add "$n"; ip -n "$n" link set lo up; done
  for r in r2a r2b r1a r1b; do ip netns exec "$r" sysctl -qw net.ipv4.ip_forward=1; done
  pair hq a0 10.0.1.10/24 r2a a1 10.0.1.1/24
  pair hq b0 10.0.2.10/24 r2b b1 10.0.2.1/24
  pair r2a t7 172.16.7.2/30 r1a t7 172.16.7.1/30 1380
  pair r2b t12 172.16.12.2/30 r1b t12 172.16.12.1/30 1380
  pair r1a l7 10.7.0.1/24 store007 e0 10.7.0.2/24
  pair r1b l12 10.12.0.1/24 store012 e0 10.12.0.2/24
  pair r2b l1 10.1.0.1/24 store001 e0 10.1.0.2/24
  ip -n hq route add 10.7.0.0/24 via 10.0.1.1
  ip -n hq route add 10.12.0.0/24 via 10.0.2.1
  ip -n hq route add 10.1.0.0/24 via 10.0.2.1
  ip -n r2a route add 10.7.0.0/24 via 172.16.7.1
  ip -n r2b route add 10.12.0.0/24 via 172.16.12.1
  ip -n r1a route add default via 172.16.7.2
  ip -n r1b route add default via 172.16.12.2
  ip -n store007 route add default via 10.7.0.1
  ip -n store012 route add default via 10.12.0.1
  ip -n store001 route add default via 10.1.0.1
  icmp off
  echo "できました：$NS"
}

icmp() {
  ip netns exec r2a tc qdisc del dev a1 root 2>/dev/null || true
  if [ "$1" = off ]; then
    ip netns exec r2a tc qdisc add dev a1 root handle 1: prio
    ip netns exec r2a tc filter add dev a1 parent 1: protocol ip u32 match ip protocol 1 0xff action drop
    echo "r2a：本店へ向かう ICMP を捨てる"
  else
    echo "r2a：ICMP を通す"
  fi
  ip netns exec hq ip route flush cache
}

mss() {
  if [ "$1" = off ]; then
    ip -n store007 route change default via 10.7.0.1
  else
    ip -n store007 route change default via 10.7.0.1 advmss "$1"
  fi
  echo "store007 の MSS：$1"
}

probe() {
  v=0; [ "$1" = on ] && v=1
  ip netns exec hq sysctl -qw net.ipv4.tcp_mtu_probing=$v
  ip netns exec hq ip route flush cache
  echo "本店の tcp_mtu_probing=$v"
}

down() { for n in $NS; do ip netns del "$n" 2>/dev/null || true; done; echo "片付けました"; }

cmd=$1; shift
"$cmd" "$@"
