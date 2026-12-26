#!/bin/sh
# 本物の CDN の返事のヘッダーを、2回見る（キャッシュに関係するものだけ）。
#   sh tools/peek.sh https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js
for i in 1 2; do
  echo "--- $i 回目"
  curl -sI "$1" | grep -i -E '^(HTTP|cache-control|age|etag|last-modified|expires|vary|x-cache|cf-cache-status|x-served-by)'
  sleep 3
done
