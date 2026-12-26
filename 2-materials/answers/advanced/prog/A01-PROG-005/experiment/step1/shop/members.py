"""会員（型が付いていない、昔からのコード）。"""

MEMBERS = {
    "M001": {"name": "佐藤", "points": 120, "rank": "gold"},
    "M002": {"name": "鈴木", "points": 30, "rank": "normal"},
}


def find_member(mid: str) -> dict[str, object] | None:
    return MEMBERS.get(mid)


def add_points(mid, amount):
    m = find_member(mid)
    m["points"] += amount
    return m["points"]
