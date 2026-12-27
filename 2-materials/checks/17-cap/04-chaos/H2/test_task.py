"""A01-CAP-004-H2 のチェック内容。"""

import sys
import tempfile
from pathlib import Path

from helpers import TARGET

sys.path.insert(0, str(TARGET))


def _setup(d, n=5):
    from app.store import Store
    s = Store(Path(d) / "day.db")
    s.seed("b", 100)
    for i in range(n):
        s.place_order(f"u{i % 2}", f"key-{i:05d}", "b", 1 + i % 3)
    return s


def test_1_古い順に送って印を付ける():
    from app.relay import relay_once
    with tempfile.TemporaryDirectory() as d:
        s = _setup(d)
        got = []
        assert relay_once(s, got.append) == 5
        assert [e["id"] for e in got] == sorted(e["id"] for e in got)
        assert s.pending_events() == [] and relay_once(s, got.append) == 0


def test_2_失敗したら止めて残す():
    from app.relay import relay_once
    with tempfile.TemporaryDirectory() as d:
        s = _setup(d)
        got = []

        def publish(e):
            if len(got) == 2:
                raise ConnectionError()
            got.append(e)
        assert relay_once(s, publish) == 2
        assert len(s.pending_events()) == 3, "送れなかったイベントに、印を付けてはいけない"
        assert relay_once(s, got.append) == 3 and len(got) == 5


def test_3_同じイベントは1回だけ数える():
    from app.relay import Inbox
    with tempfile.TemporaryDirectory() as d:
        s = _setup(d)
        inbox = Inbox(Path(d) / "inbox.db")
        ev = s.pending_events()
        assert [inbox.handle(e) for e in ev] == [True] * 5
        assert [inbox.handle(e) for e in ev] == [False] * 5
        assert inbox.total() == sum(1 + i % 3 for i in range(5))
        assert inbox.total("u0") == 1 + 3 + 2 and inbox.total("nobody") == 0


def test_4_受け手が再起動しても覚えている():
    from app.relay import Inbox
    with tempfile.TemporaryDirectory() as d:
        s = _setup(d)
        ev = s.pending_events()
        Inbox(Path(d) / "inbox.db").handle(ev[0])
        again = Inbox(Path(d) / "inbox.db")
        assert again.handle(ev[0]) is False and again.total() == 1


def test_5_送ったあと落ちても合計は合う():
    from app.relay import Inbox, relay_once
    with tempfile.TemporaryDirectory() as d:
        s = _setup(d, n=20)
        inbox = Inbox(Path(d) / "inbox.db")
        n = [0]

        class Crash(Exception):
            pass

        def publish(e):
            n[0] += 1
            inbox.handle(e)
            if n[0] % 3 == 0:
                raise Crash()       # 送れたが、印を付ける前に落ちた
        for _ in range(100):
            try:
                if relay_once(s, publish) == 0 and not s.pending_events():
                    break
            except Crash:
                pass
        assert s.pending_events() == []
        assert inbox.total() == sum(1 + i % 3 for i in range(20)), "2 回届いたイベントを、2 回数えていないか"
