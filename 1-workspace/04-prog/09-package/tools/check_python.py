"""requires-python の一番古い版の文法で、ファイルを読めるかを確かめる（ast.parse の feature_version）。

    python 04-prog/09-package/tools/check_python.py 04-prog/09-package/review/yamada-points
"""

import ast
import re
import sys
import tomllib
from pathlib import Path

root = Path(sys.argv[1])
rp = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"].get("requires-python", "")
m = re.search(r">=\s*3\.(\d+)", rp)
if not m:
    sys.exit(f"requires-python から一番古い版が読めない：{rp!r}")
minor = max(int(m.group(1)), 7)     # feature_version は 3.7 より古くは指定できない
print(f"requires-python = {rp!r} → 3.{minor} の文法で読む")
for f in sorted(root.rglob("*.py")):
    if f.name == "minibuild.py":
        continue
    try:
        ast.parse(f.read_text(encoding="utf-8"), filename=str(f), feature_version=(3, minor))
    except SyntaxError as e:
        print(f"  読めない：{f.relative_to(root)}:{e.lineno}  {e.msg}")
    else:
        print(f"  読める　：{f.relative_to(root)}")
