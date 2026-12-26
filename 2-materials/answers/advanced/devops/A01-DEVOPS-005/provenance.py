"""A01-DEVOPS-005-H2 の模範解答：成果物と来歴を確かめる。パッケージの置き場の選び方の危うさも調べる。"""

import base64
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import ed25519  # noqa: E402  tools/ed25519.py（最初からある）

STATEMENT = "https://in-toto.io/Statement/v1"
SLSA = "https://slsa.dev/provenance/v1"


def check(artifact, envelope, trusted_keys, expected):
    """問題の一覧（なければ []）。確かめる順に：
    signature（信頼する鍵の署名がない）→ type（_type か predicateType が違う）→ digest（成果物の SHA-256 が subject と違う）
    → builder（ビルドした側が違う）→ repository（ソースのリポジトリが違う）。署名が合わなければ、そこで止める。"""
    payload = base64.b64decode(envelope["payload"])
    ok = False
    for s in envelope["signatures"]:
        key = trusted_keys.get(s["keyid"])
        if key and ed25519.verify(bytes.fromhex(key), payload, base64.b64decode(s["sig"])):
            ok = True
    if not ok:
        return ["signature"]
    st = json.loads(payload)
    out = []
    if st.get("_type") != STATEMENT or st.get("predicateType") != SLSA:
        out.append("type")
    digest = hashlib.sha256(artifact).hexdigest()
    if not any(sub.get("digest", {}).get("sha256") == digest for sub in st.get("subject", [])):
        out.append("digest")
    pred = st.get("predicate", {})
    if pred.get("runDetails", {}).get("builder", {}).get("id") != expected["builder"]:
        out.append("builder")
    if pred.get("buildDefinition", {}).get("externalParameters", {}).get("repository") != expected["repository"]:
        out.append("repository")
    return out


def vkey(v):
    return tuple(int(x) for x in v.split("."))


def resolve(indexes, name, mode="best", pins=None):
    """(置き場, 版)。mode "best"：すべての置き場から、いちばん新しい版（pip の --extra-index-url と同じ考え）。
    mode "pinned"：pins に書いた置き場だけから選ぶ（書いていなければ public）。見つからなければ None。"""
    cands = []
    for idx, pkgs in indexes.items():
        if idx in ("note", "popular", "private_names"):
            continue
        if mode == "pinned" and idx != (pins or {}).get(name, "public"):
            continue
        for v in pkgs.get(name, []):
            cands.append((vkey(v), idx, v))
    if not cands:
        return None
    _, idx, v = max(cands)
    return (idx, v)


def distance(a, b):
    """編集距離（1 文字の追加・削除・置きかえ、隣どうしの入れかえを 1 回と数える）。"""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def lookalikes(names, popular, max_d=2):
    """popular のどれかに似ている（距離 1〜max_d）名前 [(名前, 似ている相手)]（名前の順）。"""
    out = []
    for n in sorted(names):
        for p in popular:
            if n != p and 0 < distance(n, p) <= max_d:
                out.append((n, p))
                break
    return out
