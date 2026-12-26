#!/bin/sh
# 画像を N 枚取って、かかった時間を出す（コンテナの中で）
#   sh tools/fetch.sh h1   60     # HTTP/1.1・1本の接続で順番に
#   sh tools/fetch.sh h1x6 60     # HTTP/1.1・6本の接続で同時に（ブラウザと同じくらい）
#   sh tools/fetch.sh h2   60     # HTTP/2・1本の接続で多重化
mode=$1; n=${2:-60}
case $mode in
  h1)   port=8081; opt="--http1.1" ;;
  h1x6) port=8081; opt="--http1.1 --parallel --parallel-immediate --parallel-max 6" ;;
  h2)   port=8080; opt="--http2-prior-knowledge --parallel --parallel-max 100" ;;
  *) echo "h1・h1x6・h2 のどれか"; exit 1 ;;
esac
urls=""
i=1; while [ $i -le $n ]; do urls="$urls http://127.0.0.1:$port/img/$i.png"; i=$((i+1)); done
start=$(date +%s.%N)
curl -s $opt -o /dev/null -w '%{http_version} %{num_connects} %{time_total}\n' $urls > out_fetch.txt
end=$(date +%s.%N)
conns=$(awk '{s+=$2} END {print s}' out_fetch.txt)
echo "$mode：$n 枚 $(echo "$end - $start" | bc 2>/dev/null || python3 -c "print(round($end-$start,3))")秒（新しい接続 $conns 本・HTTP/$(head -1 out_fetch.txt | cut -d' ' -f1)）"
