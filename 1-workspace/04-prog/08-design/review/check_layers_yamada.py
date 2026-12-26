"""山田さんの層のチェック。各ファイルの「from yamada_cafe.〇〇 import」の行を見て、下から上への import を探す。"""

import re
from pathlib import Path

LAYERS = ["service", "domain", "infra"]   # 上から下
ROOT = Path(__file__).resolve().parent / "yamada_cafe"

bad = 0
for f in sorted(ROOT.rglob("*.py")):
    me = f.relative_to(ROOT).parts[0]
    if me not in LAYERS:
        continue
    for no, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"^from yamada_cafe\.(\w+)", line)
        if m and m.group(1) in LAYERS and LAYERS.index(m.group(1)) < LAYERS.index(me):
            print(f"違反：{f.relative_to(ROOT)}:{no} {me} → {m.group(1)}")
            bad += 1
print(f"違反は {bad} 件")
