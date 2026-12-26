"""A01-PROG-005-H2 のチェック内容。"""

from helpers import load, mypy_check

MISUSE = '''from typed_shop import EmailNotifier, Order, apply_coupon, find_member, make_order, notify_all, receipt


class BadNotifier:
    def send(self, to: int) -> bool:
        return True


find_member("M001")["points"]
receipt({"member": "M001"})
o = make_order("M001", [("I1", 300, 2)])
o["totl"]
make_order("M001", [("I1", "300", 2)])
apply_coupon(o, "HALF")["total"] + "円"
notify_all([EmailNotifier(), BadNotifier()], "a", "b")
x: Order = {"member": "M1", "total": 1, "discount": 0.0, "extra": 1}
ok: Order = apply_coupon(make_order("M002", []), "NONE")
'''


def fresh():
    return load("typed_shop")


def test_1_会員():
    S = fresh()
    assert S.find_member("M001")["rank"] == "gold" and S.find_member("M999") is None
    assert S.add_points("M002", 5) == 35
    try:
        S.add_points("M999", 1)
    except KeyError:
        pass
    else:
        raise AssertionError("いない会員は KeyError")


def test_2_注文():
    S = fresh()
    o = S.make_order("M001", [("I1", 300, 2), ("I2", 150, 1)])
    assert o == {"member": "M001", "total": 750, "discount": 0.1}
    assert S.make_order("M002", [])["discount"] == 0.0 and S.make_order("M999", [])["discount"] == 0.0
    assert S.receipt(o) == "合計 750 円"
    h = S.apply_coupon(o, "HALF10")
    assert h["total"] == 375 and o["total"] == 750, "元の注文は変えない"
    assert S.apply_coupon(o, "X") == o


def test_3_外から来た値():
    S = fresh()
    assert S.parse_order({"member": "M1", "total": 10, "discount": 0}) == {"member": "M1", "total": 10, "discount": 0.0}
    for bad in ({"member": 1, "total": 1, "discount": 0}, {"member": "a", "total": "1", "discount": 0},
                {"member": "a", "total": -1, "discount": 0}, {"member": "a", "total": True, "discount": 0},
                {"member": "a", "total": 1, "discount": 1}, {"member": "a", "total": 1}):
        try:
            S.parse_order(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} は ValueError")


def test_4_知らせる():
    S = fresh()

    class Fail:
        def send(self, to: str, body: str) -> bool:
            return False

    e = S.EmailNotifier()
    assert S.notify_all([e, Fail(), e], "M001", "やあ") == 2
    assert e.sent == [("M001", "やあ"), ("M001", "やあ")]
    assert S.Notifier not in type(e).__mro__, "EmailNotifier は Notifier を継承しない（形が合えばよい）"


def test_5_strictで通り_まちがいを見つける():
    out = [x for x in mypy_check(["typed_shop.py"]) if ": error:" in x]
    assert out == [], "mypy --strict のエラー：\n" + "\n".join(out)
    out = mypy_check(["typed_shop.py"], {"misuse.py": MISUSE})
    lines = sorted({int(x.split(":")[1]) for x in out if ": error:" in x and x.startswith("misuse.py")})
    assert lines == [9, 10, 12, 13, 14, 15, 16], "mypy が見つけた行：" + str(lines) + "\n" + "\n".join(out)
