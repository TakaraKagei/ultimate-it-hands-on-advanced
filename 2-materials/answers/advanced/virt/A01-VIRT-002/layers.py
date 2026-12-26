"""A01-VIRT-002-H1 の模範解答：docker save の tar を読み、層を重ね、秘密を探す。

docker save の tar には manifest.json があり、[{"Config": 設定のファイル, "Layers": [層の tar, …]}] と書かれている。
層は下から順。層の中の .wh.名前 は「消した印」、.wh..wh..opq は「下の層の中身を隠す印」（OCI の決まり）。
"""

import io
import json
import re
import tarfile

WH, OPQ = ".wh.", ".wh..wh..opq"

DEFAULT_PATTERNS = [
    r"AKIA[0-9A-Z]{16}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?i)(api[_-]?token|api[_-]?key|password|secret)\s*[=:]\s*\S+",
]


def read_image(path):
    """{"config": 設定の辞書, "layers": [{パス: 中身のバイト列（ディレクトリは None）}, …]}。パスの先頭の ./ と / は取る。"""
    with tarfile.open(path) as outer:
        manifest = json.load(outer.extractfile("manifest.json"))[0]
        config = json.load(outer.extractfile(manifest["Config"]))
        layers = []
        for name in manifest["Layers"]:
            files = {}
            with tarfile.open(fileobj=io.BytesIO(outer.extractfile(name).read())) as lt:
                for m in lt.getmembers():
                    p = m.name.lstrip("./").lstrip("/") if m.name not in (".", "./") else ""
                    if not p:
                        continue
                    files[p] = lt.extractfile(m).read() if m.isfile() else None
            layers.append(files)
    return {"config": config, "layers": layers}


def _parent(p):
    return p.rsplit("/", 1)[0] if "/" in p else ""


def merged(image):
    """層を下から重ねた結果 {パス: 中身}。印のファイルそのものは入れない。"""
    view = {}
    for layer in image["layers"]:
        for p in layer:
            name, d = p.rsplit("/", 1)[-1], _parent(p)
            if name == OPQ:
                for q in [q for q in view if q.startswith(d + "/")]:
                    del view[q]
            elif name.startswith(WH):
                t = (d + "/" if d else "") + name[len(WH):]
                for q in [q for q in view if q == t or q.startswith(t + "/")]:
                    del view[q]
        for p, data in layer.items():
            if not p.rsplit("/", 1)[-1].startswith(WH):
                view[p] = data
    return dict(sorted(view.items()))


def find_secrets(image, patterns=None):
    """すべての層のファイルを探す。{"layer", "path", "pattern", "visible"} のリスト（層・パス・パターンの順）。
    visible は、重ねた結果にも同じ中身で残っているか。"""
    pats = [re.compile(p.encode() if isinstance(p, str) else p) for p in (patterns or DEFAULT_PATTERNS)]
    view = merged(image)
    out = []
    for i, layer in enumerate(image["layers"]):
        for p in sorted(layer):
            data = layer[p]
            if data is None:
                continue
            for pat in pats:
                if pat.search(data):
                    out.append({"layer": i, "path": p, "pattern": pat.pattern.decode(), "visible": view.get(p) == data})
    return out


def history_secrets(image, patterns=None):
    """設定の history の created_by に秘密が出ていないか。{"step", "created_by"} のリスト。"""
    pats = [re.compile(p) for p in (patterns or DEFAULT_PATTERNS)]
    out = []
    for i, h in enumerate(image["config"].get("history", [])):
        c = h.get("created_by", "")
        if any(p.search(c) for p in pats):
            out.append({"step": i, "created_by": c})
    return out
