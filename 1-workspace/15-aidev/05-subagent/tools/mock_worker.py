"""Subagent の代わりに動く、決まった手順の「調べる係」。本物のモデルは呼ばない（お金がかからない）。

- 渡されたログを読み、ERROR の最初の 3 行と、deploy の行を「主張」として返す
- 読んだ文字数に合わせて、考える時間のぶん待つ（本物のモデルの待ち時間の代わり）
- sloppy=True の係は、payments のログで、ファイルにない原因を書いてしまう（もっともらしい作り話）
- crash_on に書いたファイルを渡されると、途中で例外を出す
"""

import time
from pathlib import Path

TURN_SEC = 0.25          # 1 回の頼みに、モデルが考える時間の代わり
SEC_PER_100K = 0.08      # 読んだ 10 万文字ごとに足す時間


class Worker:
    def __init__(self, root, name="worker", sloppy=False, crash_on=()):
        self.root, self.name, self.sloppy, self.crash_on = Path(root), name, sloppy, set(crash_on)

    def run(self, task):
        t0 = time.perf_counter()
        claims, read, turns = [], 0, 1
        for f in task["files"]:
            if f in self.crash_on:
                raise RuntimeError(f"{self.name}: {f} を読んでいる途中で止まりました")
            text = (self.root / f).read_text(encoding="utf-8")
            read += len(text)
            turns += 1
            errors = 0
            for no, line in enumerate(text.splitlines(), 1):
                ts, level, _svc, msg = line.split(None, 3)
                if level == "ERROR":
                    errors += 1
                    if errors <= 3:
                        claims.append({"file": f, "line": no, "time": ts, "level": level, "text": msg})
                elif "deploy" in msg:
                    claims.append({"file": f, "line": no, "time": ts, "level": level, "text": msg})
            if self.sloppy and "payments" in f:
                claims = [c for c in claims if c["file"] != f or c["level"] != "ERROR"]
                claims.append({"file": f, "line": 1330, "time": "2026-12-26T13:58:40", "level": "ERROR",
                               "text": "network outage detected between payments and db"})
        time.sleep(TURN_SEC * turns + SEC_PER_100K * read / 100_000)
        return {"id": task["id"], "worker": self.name, "claims": claims, "read_chars": read, "turns": turns,
                "seconds": round(time.perf_counter() - t0, 2)}
