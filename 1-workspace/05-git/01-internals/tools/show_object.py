"""オブジェクトのファイルを zlib でほどいて、そのまま見せる（本物のリポジトリでも使える）。

    python 05-git/01-internals/tools/show_object.py <リポジトリのフォルダ> <オブジェクトの ID>
"""

import sys
import zlib
from pathlib import Path

repo, oid = Path(sys.argv[1]), sys.argv[2]
path = repo / ".git" / "objects" / oid[:2] / oid[2:]
if not path.exists():
    sys.exit(f"{path} がない（パックファイルに入っているかもしれない：git cat-file -p {oid} で見る）")
raw = zlib.decompress(path.read_bytes())
header, _, data = raw.partition(b"\0")
print(f"ファイル：{path}（{path.stat().st_size} バイト、ほどくと {len(raw)} バイト）")
print(f"見出し　：{header!r}")
print("中身　　：")
if not header.startswith(b"tree"):
    print(data.decode(errors="replace"))
else:
    i = 0
    while i < len(data):                       # 「mode 名前\0」のあとに ID の20バイト
        nul = data.index(b"\0", i)
        mode, name = data[i:nul].decode().split(" ", 1)
        print(f"  {mode:>6} {name:<16} {data[nul + 1:nul + 21].hex()}   ← バイトのまま：{data[i:nul + 21][:24]!r}…")
        i = nul + 21
