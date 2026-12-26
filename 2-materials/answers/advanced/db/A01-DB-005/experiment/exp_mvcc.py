"""ホストで動かす：PostgreSQL での実験（pg_mvcc.py）と、模範解答の mvcc.py・vacuum.py での版の数の変化を mvcc.json に書く。"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db" / "05-mvcc"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(WS / "tools"))
import mvcc  # noqa: E402
import pg_mvcc  # noqa: E402
import vacuum  # noqa: E402

pg_mvcc.main()
res = {"postgres": json.loads((WS / "out" / "mvcc.json").read_text())}


def simulate(keys=1000, rounds=10, long_reader=False):
    db = mvcc.Store()
    t = db.begin()
    for k in range(keys):
        t.write(k, 0)
    t.commit()
    reader = None
    if long_reader:
        reader = db.begin("repeatable read")
        reader.read(0)
    sizes = []
    for _ in range(rounds):
        w = db.begin()
        for k in range(keys):
            w.write(k, w.read(k) + 1)
        w.commit()
        vacuum.vacuum(db)
        sizes.append(len(db.versions))
    seen = reader.read(0) if reader else None
    if reader:
        reader.commit()
    after = vacuum.vacuum(db)
    return {"versions_after_each_round": sizes, "reader_saw": seen, "after_reader_ends": after}


res["sim"] = {"no_reader": simulate(), "long_reader": simulate(long_reader=True)}
(HERE / "mvcc.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res["sim"], ensure_ascii=False))
