"""ホストの .venv で動かす：3つのパッケージの依存を調べ、試しやすさを測って design.json に書く。"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ANS = HERE.parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/04-prog/08-design"
sys.path[:0] = [str(ANS), str(WS / "tools")]
import deps  # noqa: E402
import scenario  # noqa: E402

res = {"python": sys.version.split()[0]}

PKGS = {
    "tangled": (WS, "tangled", []),
    "yamada": (WS / "review", "yamada_cafe", ["yamada_cafe.service", "yamada_cafe.domain", "yamada_cafe.infra"]),
    "cafe": (ANS, "cafe", ["cafe.main", "cafe.adapters", "cafe.service", "cafe.ports", "cafe.domain"]),
}
for key, (root, pkg, layers) in PKGS.items():
    g = deps.scan(root, pkg)
    files = [m for m in g.modules if (Path(root) / (m.replace(".", "/") + ".py")).exists()]
    res[key] = {
        "modules": len(files), "edges": len(g.edges), "lazy": [f"{e.src}→{e.dst}:{e.line}" for e in g.edges if e.lazy],
        "cycles": deps.cycles(g),
        "violations": [f"{e.src}→{e.dst}:{e.line}" for e in deps.check_layers(g, layers)] if layers else [],
        "impact": {m: len(deps.impact(g, m)) for m in sorted(files)},
        "instability": {m: deps.metrics(g)[m][2] for m in sorted(files)},
    }
# utils を一番下の層に入れると
g = deps.scan(WS / "review", "yamada_cafe")
res["yamada"]["violations_with_utils"] = [f"{e.src}→{e.dst}:{e.line}" for e in deps.check_layers(
    g, ["yamada_cafe.service", "yamada_cafe.domain", "yamada_cafe.infra", "yamada_cafe.utils"])]

# 山田さんのチェック
r = subprocess.run([sys.executable, str(WS / "review/check_layers_yamada.py")], capture_output=True, text=True)
res["yamada"]["own_check"] = r.stdout.strip().splitlines()[-1]

# 循環：名前で import すると読み込めない
with tempfile.TemporaryDirectory() as tmp:
    shutil.copytree(WS / "review/yamada_cafe", Path(tmp) / "yamada_cafe")
    ev = Path(tmp) / "yamada_cafe/service/events.py"
    ev.write_text(ev.read_text(encoding="utf-8").replace(
        "from yamada_cafe.domain import order as order_module", "from yamada_cafe.domain.order import Order"), encoding="utf-8")
    out = {}
    for first in ("yamada_cafe.service.place", "yamada_cafe.domain.order", "yamada_cafe.service.events"):
        r = subprocess.run([sys.executable, "-c", f"import {first}"], cwd=tmp, capture_output=True, text=True)
        out[first] = "OK" if r.returncode == 0 else r.stderr.strip().splitlines()[-1][:120]
    res["yamada"]["name_import"] = out

# 同じ流れで比べる
a, b = scenario.run_tangled(), scenario.run_cafe(ANS)
res["scenario"] = {"same_results": a[0] == b[0], "same_sales": a[1] == b[1], "same_mails": a[2] == b[2],
                   "sales": a[1], "mails": len(a[2])}

# 絡み合った版で、db の datetime を差しかえ忘れると
with tempfile.TemporaryDirectory() as tmp:
    old = os.getcwd()
    os.chdir(tmp)
    os.environ["CAFE_DB"] = str(Path(tmp) / "x.db")
    sys.path.insert(0, str(WS))
    for k in [k for k in sys.modules if k.startswith("tangled")]:
        del sys.modules[k]
    from tangled import db, web
    for m in scenario.MEMBERS:
        db.add_member(*m)
    t = datetime(2026, 12, 23, 12, 10)

    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return t

    with patch("tangled.pricing.datetime", Fixed):
        web.handle({"member": "M1", "items": ["latte", "cake"], "coupon": "LUNCH100"})
    res["forgot_db_patch"] = {"sales_2026_12_23": web.daily(date(2026, 12, 23)),
                              "stored_day_is_today": db.CONN.execute("SELECT at FROM orders").fetchone()[0][:10]
                              == date.today().isoformat()}
    db.CONN.close()
    os.chdir(old)
    sys.path.remove(str(WS))
    del os.environ["CAFE_DB"]


# 試す手間：1つのテストの準備と計算
def tangled_test():
    with tempfile.TemporaryDirectory() as tmp:
        old = os.getcwd()
        os.chdir(tmp)
        os.environ["CAFE_DB"] = str(Path(tmp) / "t.db")
        sys.path.insert(0, str(WS))
        for k in [k for k in sys.modules if k.startswith("tangled")]:
            del sys.modules[k]
        try:
            from tangled import db as d, pricing
            d.add_member("M1", "佐藤", "gold", "s@example.com")

            class F(datetime):
                @classmethod
                def now(cls, tz=None):
                    return datetime(2026, 12, 23, 12, 0)

            with patch("tangled.pricing.datetime", F):
                assert pricing.calc("M1", ["latte", "cake"], "LUNCH100") == (1000, 200, 800)
            d.CONN.close()
        finally:
            os.chdir(old)
            sys.path.remove(str(WS))
            del os.environ["CAFE_DB"]


sys.path.insert(0, str(ANS))
from cafe.domain import price  # noqa: E402


def domain_test():
    b = price(["latte", "cake"], "gold", "LUNCH100", hour=12, first_order=False)
    assert (b.subtotal, b.discount, b.total) == (1000, 200, 800)


def svc_test():
    from cafe.adapters import SqliteStore
    from cafe.domain import Member
    from cafe.service import OrderService
    s = SqliteStore(sqlite3.connect(":memory:"))
    s.add_member(Member("M1", "佐藤", "gold", "s@example.com"))
    clock = scenario.StepClock()
    clock.t = datetime(2026, 12, 23, 12, 0)
    assert OrderService(s, scenario.ListMailer(), clock).place("M1", ["latte", "cake"], "LUNCH100")["total"] == 800


for name, f, n in (("tangled", tangled_test, 200), ("cafe_service_memory_db", svc_test, 2000), ("cafe_domain", domain_test, 20000)):
    t0 = time.perf_counter()
    for _ in range(n):
        f()
    res.setdefault("per_test_us", {})[name] = round((time.perf_counter() - t0) / n * 1e6, 1)

(HERE / "design.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
