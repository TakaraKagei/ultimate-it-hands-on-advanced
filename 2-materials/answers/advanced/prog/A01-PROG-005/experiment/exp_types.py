"""ホストの .venv で動かす：mypy の強さと型の付け方を変えてエラーを数え、実行時の動きも確かめて types.json に書く。"""

import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from typing import cast

from mypy import api

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/04-prog/05-types"
MODES = {"default": [], "untyped_defs": ["--check-untyped-defs"], "strict": ["--strict"]}


def mypy(target, flags):
    out, _, _ = api.run([*flags, "--no-incremental", "--cache-dir", "/dev/null", "--python-version", "3.14",
                         str(target)])
    errs = [x.split(": error: ")[1] for x in out.splitlines() if ": error: " in x]
    return errs


res = {"mypy": api.run(["--version"])[0].strip()}
steps = {"step0（型なし）": WS / "shop", "step1（find_member だけ）": HERE / "step1/shop",
         "step2（型だけ付けた）": HERE / "step2/shop"}
res["steps"] = {name: {m: mypy(t, f) for m, f in MODES.items()} for name, t in steps.items()}
res["yamada"] = {m: mypy(WS / "review/yamada_types.py", f) for m, f in MODES.items()}

# 実行時の動き
sys.path.insert(0, str(WS / "review"))
import yamada_types as y  # noqa: E402

rt = {}
rt["isinstance_line_is_notifier"] = isinstance(y.LineNotifier(), y.Notifier)
try:
    with redirect_stdout(io.StringIO()):
        y.notify(y.LineNotifier(), "M001", "ポイントが付きました")
    rt["notify_line"] = "ok"
except TypeError as e:
    rt["notify_line"] = f"TypeError: {e}"
v = cast(int, "120")
rt["cast_result"] = [repr(v), type(v).__name__]
row = y.parse({"price": "120", "qty": 2})
rt["price_of_str"] = repr(y.price_of(row))
try:
    rt["total_str_price"] = repr(y.total([row]))
except TypeError as e:
    rt["total_str_price"] = f"TypeError: {e}"
sys.path.insert(0, str(HERE.parent))
import typed_shop as ts  # noqa: E402

try:
    ts.receipt({"member": "M001"})  # type: ignore[typeddict-item]
except KeyError as e:
    rt["receipt_missing_key"] = f"KeyError: {e}"
rt["annotations_not_enforced"] = repr(ts.add_points("M002", 0.5))  # type: ignore[arg-type]
res["runtime"] = rt
(HERE / "types.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
