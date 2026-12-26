"""ホストで動かす：実験室で事故と復元（accident.py）・レプリカ（replica.py）を流し、結果を pitr.json と、チェックが使う fixtures に書く。

終わったら `python 07-db/07-pitr/tools/lab.py down` で実験室を消す。
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db" / "07-pitr"
sys.path.insert(0, str(WS / "tools"))
sys.path.insert(0, str(HERE.parent))
import accident  # noqa: E402
import lag  # noqa: E402
import replica  # noqa: E402
import waldump  # noqa: E402

accident.main()
replica.main()
for f in ("waldump.txt", "accident.json", "lag_samples.json", "replica.json"):
    shutil.copy(WS / "out" / f, WS / "fixtures" / f)
res = {"accident": json.loads((WS / "out" / "accident.json").read_text()),
       "replica": json.loads((WS / "out" / "replica.json").read_text())}
txs = waldump.transactions(waldump.parse((WS / "out" / "waldump.txt").read_text().splitlines()))
s = waldump.suspects(txs)[0]
res["waldump"] = {"suspect_xid": s.xid, "deletes": s.deletes, "commit_time": s.time, "first_lsn": waldump.fmt_lsn(s.first_lsn),
                  "inserts_after": sum(t.inserts for t in waldump.committed_after(txs, s)),
                  "commits": sum(1 for t in txs.values() if t.status == "committed")}
smp = json.loads((WS / "out" / "lag_samples.json").read_text())
res["lag"] = {"max_bytes": max(lag.lag_bytes(x) or 0 for x in smp), "stalls": lag.stalls(smp),
              "replay_rate_mb_s": round(lag.replay_rate(smp) / 1e6, 1),
              "max_bytes_during_load": max((lag.lag_bytes(x) or 0) for x in smp[:30])}
(HERE / "pitr.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps({k: res[k] for k in ("waldump", "lag")}, ensure_ascii=False, indent=1))
