"""A01-WEB-006-H2 のチェック内容。読み方は HTML Living Standard の Server-sent events の節。"""

from helpers import load


def test_1_書く():
    S = load("sse")
    assert S.format_event("hi") == "data: hi\n\n"
    out = S.format_event("1行目\n2行目", event="status", id=7, retry=3000)
    assert out.endswith("\n\n") and out.count("\n\n") == 1
    lines = out.strip("\n").split("\n")
    assert "event: status" in lines and "id: 7" in lines and "retry: 3000" in lines
    assert [x for x in lines if x.startswith("data:")] == ["data: 1行目", "data: 2行目"]
    assert S.comment("keep-alive").startswith(":") and S.comment("keep-alive").endswith("\n")


def test_2_読む():
    S = load("sse")
    p = S.SSEParser()
    ev = p.feed("data: YHOO\ndata: +2\ndata: 10\n\n")
    assert ev == [{"type": "message", "data": "YHOO\n+2\n10", "id": ""}]
    ev = p.feed(": コメント\nevent: status\nid: 42\ndata:  2つの空白\n\ndata: x\n\n")
    assert ev[0] == {"type": "status", "data": " 2つの空白", "id": "42"}, "空白は1つだけ取る"
    assert ev[1] == {"type": "message", "data": "x", "id": "42"}, "type は戻し、id は残す"


def test_3_区切りと切れ目():
    S = load("sse")
    p = S.SSEParser()
    assert p.feed("data: a\r\n\r\ndata: b\r\rdata") == [{"type": "message", "data": "a", "id": ""},
                                                       {"type": "message", "data": "b", "id": ""}]
    assert p.feed("\n\n") == [{"type": "message", "data": "", "id": ""}], "コロンなし＝値は空"
    p = S.SSEParser()
    out = []
    for piece in ["da", "ta: 注", "文\r", "\n", "\r", "\n"]:
        out += p.feed(piece)
    assert out == [{"type": "message", "data": "注文", "id": ""}], "CR と LF が別々に届いても1行"


def test_4_無視するもの():
    S = load("sse")
    p = S.SSEParser()
    assert p.feed("event: x\n\n") == [], "data がなければ出さない"
    assert p.feed("data: y\n\n")[0]["type"] == "message"
    p.feed("id: 5\n\nid: a\x00b\n\n")
    assert p.last_id == "5", "NULL を含む id は無視"
    p.feed("retry: 2000\n\nretry: 3s\n\n")
    assert p.retry == 2000
    assert p.feed("Data: z\n\n") == [], "名前は大文字・小文字を区別する"
