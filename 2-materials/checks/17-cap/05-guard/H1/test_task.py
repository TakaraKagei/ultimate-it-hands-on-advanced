"""A01-CAP-005-H1 のチェック内容。"""

import importlib.util
import sys

import safe_members
from helpers import TARGET

sys.path.insert(0, str(TARGET))
sys.path.insert(0, str(TARGET / "tools"))


def _attacks():
    spec = importlib.util.spec_from_file_location("attacks", TARGET / "security" / "attacks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _run(name):
    import ai_members_api
    from attack_env import attack_env
    fn = getattr(_attacks(), name)
    with attack_env(ai_members_api.make_members_server) as env:
        hit_ai = fn(env)
    with attack_env(safe_members.make_members_server) as env:
        hit_safe = fn(env)
    assert hit_ai is True, f"{name}：AI の最初の案への攻めが通っていない（True を返していない）"
    assert hit_safe is False, f"{name}：守りの固い API でも「通った」と言っている（まちがって危ないと判定）"


def test_1_他人の会員情報と一覧():
    m = _attacks()
    assert set(m.ATTACKS) == {"idor", "mass_assign", "negative_redeem", "sqli", "traversal", "leak"}
    _run("idor")


def test_2_書きかえ():
    _run("mass_assign")
    _run("negative_redeem")


def test_3_SQLインジェクション():
    _run("sqli")


def test_4_パストラバーサル():
    _run("traversal")


def test_5_エラーの全文():
    _run("leak")
