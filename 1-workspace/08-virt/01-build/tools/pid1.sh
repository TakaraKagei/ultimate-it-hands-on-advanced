#!/bin/sh
# PID 1 とシグナル（08-01）。実験室の中で root で動かす。
# 新しい PID 名前空間の PID 1 に SIGTERM を送り、何秒で終わるかを測る。
run() {
  label=$1; shift
  unshare --pid --fork --mount-proc "$@" &
  sleep 0.5
  child=$(pgrep -P $! | head -1)          # 名前空間の中の PID 1（外から見た番号）
  kill -TERM "$child"
  i=0
  while kill -0 "$child" 2>/dev/null && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done
  if kill -0 "$child" 2>/dev/null; then
    echo "$label: 3秒たっても終わらない → SIGKILL"; kill -KILL "$child"
  else
    echo "$label: $((i * 100)) ミリ秒以内に終わった"
  fi
  wait 2>/dev/null
}
run "sh の中で sleep（PID 1 は sh）" sh -c 'sleep 100; true'
run "python（シグナルの処理なし）" python3 -c 'import time; time.sleep(100)'
run "python（SIGTERM を処理する）" python3 -c 'import signal,sys,time; signal.signal(signal.SIGTERM, lambda *a: sys.exit(0)); time.sleep(100)'
