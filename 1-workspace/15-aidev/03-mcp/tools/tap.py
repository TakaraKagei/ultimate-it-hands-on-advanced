"""サーバーとクライアントの間に入り、やり取りした行をそのまま記録する。"""

import subprocess
import sys
import threading

log = open(sys.argv[1], "a", encoding="utf-8")
p = subprocess.Popen(sys.argv[2:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def up():
    for line in sys.stdin.buffer:
        log.write("→ " + line.decode().rstrip("\n") + "\n")
        log.flush()
        p.stdin.write(line)
        p.stdin.flush()
    p.stdin.close()


threading.Thread(target=up, daemon=True).start()
for line in p.stdout:
    log.write("← " + line.decode().rstrip("\n") + "\n")
    log.flush()
    sys.stdout.buffer.write(line)
    sys.stdout.buffer.flush()
