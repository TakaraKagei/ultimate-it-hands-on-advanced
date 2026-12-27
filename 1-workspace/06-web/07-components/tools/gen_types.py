"""自分の schema_ts.py で、schema から lab/src/api.ts を作る。古い schema との違いも見せる。

    python 06-web/07-components/tools/gen_types.py v1     # v1 の型を作る
    python 06-web/07-components/tools/gen_types.py v2     # v2 の型を作り、v1 からの壊れる変更を見せる
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import schema_ts  # noqa: E402

ver = sys.argv[1] if len(sys.argv) > 1 else "v1"
schema = json.loads((L / "api" / f"menu.{ver}.schema.json").read_text())
(L / "lab" / "src" / "api.ts").write_text(schema_ts.to_typescript(schema))
print(f"lab/src/api.ts を menu.{ver} から作りました")
if ver != "v1":
    old = json.loads((L / "api" / "menu.v1.schema.json").read_text())
    for t, f, kind in schema_ts.breaking_changes(old, schema):
        print(f"  壊れる変更：{t}.{f} {kind}")
