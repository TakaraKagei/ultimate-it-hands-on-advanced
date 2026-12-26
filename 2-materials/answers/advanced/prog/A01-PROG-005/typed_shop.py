"""型を入れた会員と注文（A01-PROG-005-H2 の模範解答）。"""

from collections.abc import Iterable, Mapping
from typing import Literal, Protocol, TypedDict

type Rank = Literal["gold", "normal"]
type Item = tuple[str, int, int]          # (品のコード, 単価, 個数)


class Member(TypedDict):
    name: str
    points: int
    rank: Rank


class Order(TypedDict):
    member: str
    total: int
    discount: float


MEMBERS: dict[str, Member] = {
    "M001": {"name": "佐藤", "points": 120, "rank": "gold"},
    "M002": {"name": "鈴木", "points": 30, "rank": "normal"},
}


def find_member(mid: str) -> Member | None:
    return MEMBERS.get(mid)


def add_points(mid: str, amount: int) -> int:
    m = find_member(mid)
    if m is None:
        raise KeyError(mid)
    m["points"] += amount
    return m["points"]


def make_order(mid: str, items: Iterable[Item]) -> Order:
    total = sum(price * qty for _, price, qty in items)
    m = find_member(mid)
    discount = 0.1 if m is not None and m["rank"] == "gold" else 0.0
    return {"member": mid, "total": total, "discount": discount}


def receipt(order: Order) -> str:
    return f"合計 {order['total']} 円"


def apply_coupon(order: Order, code: str) -> Order:
    if code.startswith("HALF"):
        return {**order, "total": order["total"] // 2}
    return order


def parse_order(raw: Mapping[str, object]) -> Order:
    """外から来た値を確かめて Order にする（型の注釈は、実行時には確かめられない）。"""
    member, total, discount = raw.get("member"), raw.get("total"), raw.get("discount")
    if not isinstance(member, str):
        raise ValueError("member は文字")
    if not isinstance(total, int) or isinstance(total, bool) or total < 0:
        raise ValueError("total は0以上の整数")
    if not isinstance(discount, (int, float)) or isinstance(discount, bool) or not 0 <= discount < 1:
        raise ValueError("discount は0以上1未満")
    return {"member": member, "total": total, "discount": float(discount)}


class Notifier(Protocol):
    def send(self, to: str, body: str) -> bool: ...


class EmailNotifier:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, body: str) -> bool:
        self.sent.append((to, body))
        return True


def notify_all(notifiers: Iterable[Notifier], to: str, body: str) -> int:
    return sum(1 for n in notifiers if n.send(to, body))
