"""ログの量を測る：注文の API が、1件の要求ごとに書くログを、INFO と DEBUG で比べる。 python logger.py 件数"""

import json
import logging
import sys
import time

N = int(sys.argv[1])
for level in ("INFO", "DEBUG"):
    path = f"/out/app-{level}.log"
    h = logging.FileHandler(path, mode="w")
    log = logging.getLogger(level)
    log.addHandler(h)
    log.setLevel(level)
    for i in range(N):
        req = {"id": i, "items": [{"menu": i % 600, "qty": 1 + i % 3}], "headers": {"user-agent": "Mozilla/5.0 (iPhone)", "accept": "*/*",
               "cookie": "session=" + "x" * 40}}
        log.debug(json.dumps({"msg": "request", "body": req, "t": time.time()}))
        log.debug(json.dumps({"msg": "sql", "q": "SELECT * FROM menu WHERE id = %s", "args": [i % 600], "rows": 1}))
        log.debug(json.dumps({"msg": "sql", "q": "INSERT INTO orders(menu, qty) VALUES (%s, %s)", "args": [i % 600, 1]}))
        log.info(json.dumps({"msg": "order", "id": i, "status": 201, "ms": 12}))
    h.close()
