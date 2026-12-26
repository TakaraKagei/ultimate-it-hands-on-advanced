"""会員（型だけ付けた。中身は元のまま）。"""

from typing import Literal, TypedDict


class Member(TypedDict):
    name: str
    points: int
    rank: Literal["gold", "normal"]


MEMBERS: dict[str, Member] = {
    "M001": {"name": "佐藤", "points": 120, "rank": "gold"},
    "M002": {"name": "鈴木", "points": 30, "rank": "normal"},
}


def find_member(mid: str) -> Member | None:
    return MEMBERS.get(mid)


def add_points(mid: str, amount: int) -> int:
    m = find_member(mid)
    m["points"] += amount
    return m["points"]
