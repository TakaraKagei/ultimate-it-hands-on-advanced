#!/bin/bash
# 山田さんの調べ方：毎朝、ログからエラーを数える

# 1. エラーの数
cat out/logs/*.jsonl | grep '"level":"error"' | wc -l

# 2. 店ごとのエラー
jq -r 'select(.level=="error") | .store' out/logs/*.jsonl | sort | uniq -c | sort -rn | head

# 3. ファイルごとに行数を数える
for f in $(ls out/logs); do wc -l out/logs/$f; done

# 4. 速く数えるため、4 つ同時に動かす
find out/logs -name '*.jsonl' | xargs -P 4 -n 1 grep -c error

# 5. 昨日の分を片づける
OLD=out/logs/old
rm -rf $OLD
