"""あなたの minibuild.py（uitho-points の中）で、プロジェクトを wheel にして中身を見る。

    python 04-prog/09-package/tools/build.py 04-prog/09-package/uitho-points
"""

import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "uitho-points"))
import minibuild  # noqa: E402

project = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "uitho-points").resolve()
out = HERE.parent / "out"
name = minibuild.build(project, out)
print(f"作った：out/{name}")
with zipfile.ZipFile(out / name) as z:
    for i in z.infolist():
        print(f"  {i.file_size:6} {i.filename}")
    meta = next(n for n in z.namelist() if n.endswith("/METADATA"))
    print("---- METADATA ----")
    print(z.read(meta).decode().strip())
