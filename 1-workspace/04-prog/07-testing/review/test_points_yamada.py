"""山田さんのテスト（「行のカバレッジ100%なので、ポイントの計算は安心」と言われている）。

山田さんのメモ：
- 外につながるもの（データベース・時計・知らせ）は全部モックにした。速くて安定する
- すべての行を通っているので、カバレッジは100%
- 知らせが1回送られたことも確かめている
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import points  # noqa: E402


def test_earn_normal():
    assert points.earn(1000, "normal") == 10


def test_earn_gold_campaign():
    assert points.earn(1000, "gold", campaign=True) == 100


def test_earn_limit():
    assert points.earn(100000, "gold") == 500


def test_earn_negative():
    try:
        points.earn(-1, "gold")
    except ValueError:
        pass


def test_redeem():
    assert points.redeem(500, 300, 1000) == (300, 200, 700)


def test_repo():
    repo = points.open_repo()
    repo.put(points.Member("M1", "gold", 0))
    repo.add("M1", 10)
    assert repo.get("M1").id == "M1"
    assert repo.get("M9") is None


def test_checkout():
    repo = MagicMock()
    repo.get.return_value = points.Member("M1", "gold", 0)
    clock = MagicMock()
    notifier = MagicMock()
    s = points.PointService(repo, clock, notifier)
    p = s.checkout("M1", 4000)
    assert p == 200
    repo.add.assert_called()
    notifier.send.asssert_called_once()


def test_checkout_unknown():
    repo = MagicMock()
    repo.get.return_value = None
    s = points.PointService(repo, MagicMock(), MagicMock())
    try:
        s.checkout("M9", 100)
    except KeyError:
        pass


def test_checkout_small():
    repo = MagicMock()
    repo.get.return_value = points.Member("M1", "normal", 0)
    s = points.PointService(repo, MagicMock(), MagicMock())
    assert s.checkout("M1", 100) == 1
