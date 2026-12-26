"""A01-DEVOPS-005-H2 のチェック内容。fixtures/builds.json は、コンテナの中で openssl で署名した来歴と、すりかえの見本。"""

import base64
import json

from helpers import TARGET, load

D = json.loads((TARGET / "fixtures" / "builds.json").read_text())
IX = json.loads((TARGET / "fixtures" / "indexes.json").read_text())


def test_1_来歴():
    p = load("provenance")
    got = {c: p.check(base64.b64decode(b["artifact"]), b["envelope"], D["trusted_keys"], D["expected"]) for c, b in D["cases"].items()}
    assert got == {"ci": [], "laptop": ["signature"], "fork": ["builder", "repository"], "swapped_artifact": ["digest"],
                   "edited_statement": ["signature"]}


def test_2_置き場():
    p = load("provenance")
    assert p.resolve(IX, "komorebi-utils") == ("public", "99.0.0"), "置き場に優先はなく、いちばん新しい版が選ばれる"
    assert p.resolve(IX, "komorebi-utils", "pinned", {"komorebi-utils": "internal"}) == ("internal", "1.4.0")
    assert p.resolve(IX, "nothing") is None
    assert p.vkey("1.10.0") > p.vkey("1.9.9")


def test_3_似た名前():
    p = load("provenance")
    assert p.distance("tinyhttp", "tinyhtp") == 1 and p.distance("abcd", "abdc") == 1 and p.distance("same", "same") == 0
    names = set(IX["public"]) | set(IX["internal"])
    assert p.lookalikes(names, IX["popular"]) == [("fastjson-lyte", "fastjson-lite"), ("tinyhtp", "tinyhttp")]
