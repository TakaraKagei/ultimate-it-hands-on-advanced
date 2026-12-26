"""A01-NET-008-H1 のチェック内容。ログは、実験室で障害を再現したときの本物の記録（incident/ と同じもの）。"""

from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent


def lines(name):
    return (HERE.parent / name).read_text(encoding="utf-8").splitlines()


def all_pos(L):
    out = []
    for n in ("001", "012", "007"):
        out += L.load(lines(f"pos-{n}.log"), L.parse_pos)
    return out


def test_1_レジのログを読む():
    L = load("logscan")
    ok = L.parse_pos("2026-12-25T12:00:01.123 store-007 req=007-0001 GET /menu?size=1200 result=ok status=200 bytes=1200 ms=3.2")
    assert ok == {"ts": "2026-12-25T12:00:01.123", "store": "store-007", "req": "007-0001", "size": 1200,
                  "result": "ok", "status": 200, "bytes": 1200, "ms": 3.2, "after": None}
    to = L.parse_pos("2026-12-25T12:00:02.456 store-007 req=007-0002 GET /menu?size=24000 result=timeout after=5.0s")
    assert to["result"] == "timeout" and to["after"] == 5.0 and to["status"] is None and to["size"] == 24000
    er = L.parse_pos("2026-12-25T12:00:03.000 store-001 req=001-0003 GET /menu?size=300 result=error ConnectionRefusedError")
    assert er["result"] == "error" and er["status"] is None
    assert L.parse_pos("これはログではない") is None
    assert L.parse_server('{"req": "a", "status": 200}') == {"req": "a", "status": 200}
    assert L.parse_server("{こわれた") is None


def test_2_突き合わせる():
    L = load("logscan")
    pos = all_pos(L)
    srv = L.load(lines("server.log"), L.parse_server)
    assert len(pos) == 54 and len(srv) == 54
    j = L.join(pos, srv)
    assert len(j) == 54
    one = [x for x in j if x["req"] == "007-0005"][0]
    assert one["store"] == "store-007" and one["size"] == 1400 and one["client"] == "timeout" and one["server_status"] == 200
    j2 = L.join(pos[:1], [])
    assert j2[0]["server_status"] is None and j2[0]["server_ms"] is None


def test_3_サーバーは成功と書いたのに():
    L = load("logscan")
    j = L.join(all_pos(L), L.load(lines("server.log"), L.parse_server))
    sf = L.silent_failures(j)
    assert len(sf) == 10
    assert {x["store"] for x in sf} == {"store-007"}
    assert min(x["size"] for x in sf) == 1400


def test_4_店と大きさで分ける():
    L = load("logscan")
    j = L.join(all_pos(L), L.load(lines("server.log"), L.parse_server))
    t = L.by_store_size(j)
    assert t["store-007"][1300] == [2, 0] and t["store-007"][1400] == [0, 2] and t["store-007"][80000] == [0, 2]
    assert t["store-012"][80000] == [2, 0] and t["store-001"][24000] == [2, 0]
    assert L.threshold(j, "store-007") == {"max_ok": 1300, "min_fail": 1400}
    assert L.threshold(j, "store-012") == {"max_ok": 80000, "min_fail": None}
