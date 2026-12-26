"""直したテスト（R1 の答え合わせ用）。points.py を、ふるまいで確かめる。"""

import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import create_autospec

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, os.environ.get("PROPTEST_DIR", str(HERE.parent)))
import points  # noqa: E402
import proptest as pt  # noqa: E402


class FixedClock:
    def __init__(self, when):
        self.when = when

    def now(self):
        return self.when


class Recorder:
    """知らせを記録するにせもの（フェイク）。"""

    def __init__(self):
        self.sent = []

    def send(self, to, body):
        self.sent.append((to, body))


WED = datetime(2026, 12, 23, 12, 0)   # 水曜日
THU = datetime(2026, 12, 24, 12, 0)


def service(rank="gold", when=THU):
    repo = points.open_repo()
    repo.put(points.Member("M1", rank, 0))
    rec = Recorder()
    return points.PointService(repo, FixedClock(when), rec), repo, rec


def test_earn_examples():
    assert points.earn(0, "gold") == 0              # 0円は付かないがエラーではない
    assert points.earn(1000, "normal") == 10
    assert points.earn(999, "normal") == 9          # 切り捨て
    assert points.earn(1000, "gold", campaign=True) == 100
    assert points.earn(10000, "gold") == 500 and points.earn(9980, "gold") == 499
    assert points.earn(20000, "gold", campaign=True) == 500


def test_earn_negative():
    try:
        points.earn(-1, "gold")
    except ValueError:
        return
    raise AssertionError("負の total は ValueError")


def test_earn_properties():
    def prop(total, rank, campaign):
        p = points.earn(total, rank, campaign)
        assert 0 <= p <= 500
        assert p >= points.earn(total, rank, False)          # キャンペーンで減らない
        assert points.earn(total + 100, rank, campaign) >= p  # 多く払って減らない
        return True
    assert pt.check(prop, pt.integers(0, 50000), pt.sampled_from(["normal", "gold"]),
                    pt.sampled_from([False, True])) is None


def test_redeem_examples():
    assert points.redeem(500, 300, 1000) == (300, 200, 700)
    assert points.redeem(500, 350, 1000) == (300, 200, 700)   # 100単位
    assert points.redeem(250, 300, 1000) == (200, 50, 800)    # 残高まで
    assert points.redeem(1000, 900, 450) == (400, 600, 50)    # 支払いまで


def test_redeem_properties():
    def prop(balance, use, total):
        used, b, t = points.redeem(balance, use, total)
        assert used % 100 == 0 and 0 <= used <= min(use, balance, total)
        assert b == balance - used >= 0 and t == total - used >= 0
        return True
    f = pt.check(prop, pt.integers(0, 3000), pt.integers(0, 3000), pt.integers(0, 5000))
    assert f is None, f


def test_repo_real_database():
    repo = points.open_repo()
    repo.put(points.Member("M1", "gold", 5))
    repo.add("M1", 10)
    assert repo.get("M1") == points.Member("M1", "gold", 15)
    assert repo.get("M9") is None


def test_checkout_campaign_and_notice():
    s, repo, rec = service(when=WED)
    assert s.checkout("M1", 1000) == 100                       # 水曜は2倍
    assert repo.get("M1").points == 100
    assert rec.sent == [("M1", "100ポイント付きました")]


def test_checkout_no_campaign_no_notice():
    s, repo, rec = service(when=THU)
    assert s.checkout("M1", 1980) == 99
    assert repo.get("M1").points == 99 and rec.sent == []
    assert s.checkout("M1", 2000) == 100 and len(rec.sent) == 1   # 100 ちょうどで知らせる


def test_checkout_unknown_member():
    s, _, _ = service()
    try:
        s.checkout("M9", 100)
    except KeyError:
        return
    raise AssertionError("いない会員は KeyError")


def test_checkout_with_autospec():
    """モックを使うなら、本物と同じ形（autospec）にする。"""
    repo = create_autospec(points.SqliteRepo, instance=True)
    repo.get.return_value = points.Member("M1", "normal", 0)
    notifier = create_autospec(Recorder, instance=True)
    s = points.PointService(repo, FixedClock(THU), notifier)
    assert s.checkout("M1", 500) == 5
    repo.add.assert_called_once_with("M1", 5)
    notifier.send.assert_not_called()
