"""A01-DEVOPS-001-H1 のチェック内容。fixtures/deploy_log.json の split10 は、nginx が実際に振り分けた結果。"""

import json

from helpers import TARGET, load

LOG = TARGET / "fixtures" / "deploy_log.json"


def test_1_ハッシュ():
    s = load("split")
    assert s.murmur2(b"") == 0
    assert s.murmur2(b"u0000") == 1238380561
    assert s.murmur2(b"abcd") == 646393889
    assert s.murmur2(b"abc") == 324500635


def test_2_nginxと同じ振り分け():
    s = load("split")
    assert s.boundaries([(0.5, "one"), (2, "two"), (None, "three")]) == [(21474836, "one"), (107374182, "two"), (4294967296, "three")], \
        "nginx の文書の例では、0.5% はハッシュが 0〜21474835"
    d = json.loads(LOG.read_text())
    sp = [(10, "v2"), (None, "v1")]
    wrong = [u for u, v in d["split10"].items() if s.pool(u, sp) != v]
    assert not wrong, f"nginx と違う人：{wrong[:5]}"
    assert s.pool("u0000", [(5, "a")]) in ("a", None)


def test_3_割合と動く人():
    s = load("split")
    users = [f"u{i:04d}" for i in range(5000)]
    assert s.share(users, [(25, "green"), (None, "blue")], "green") == 0.2522
    assert s.moved(users, [(5, "green"), (None, "blue")], [(25, "green"), (None, "blue")]) == {"in": 1022, "out": 0}, \
        "割合を増やしても、すでに新しい版の人は古い版に戻らない"
    plan = [(5, 8), (25, 8), (50, 8), (100, 8)]
    assert s.expected_failures(plan, 100, 0.08) == 115.2
    assert s.expected_failures(plan, 100, 0.08, stop_after=1) == 3.2
    assert s.expected_failures([(100, 32)], 100, 0.08) == 256.0
