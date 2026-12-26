"""山田さんの「型を入れた」プルリクエスト。

山田さんのメモ：
- mypy --strict でエラーが0件になった。これで型は安全
- 分からないところは Any にした。Any も型なので問題ない
- cast で値を int に変換している
- Notifier は runtime_checkable にしたので、isinstance で引数の型まで確かめてくれる
- 古い関数は、行に type: ignore を付けておけば安心
"""

from typing import Any, Protocol, cast, runtime_checkable


@runtime_checkable
class Notifier(Protocol):
    def send(self, to: str, body: str) -> bool: ...


class LineNotifier:
    def send(self, to):  # type: ignore
        print("LINE:", to)
        return True


def parse(raw: Any) -> dict[str, Any]:
    return dict(raw)


def price_of(row: dict[str, Any]) -> int:
    return cast(int, row["price"])


def total(rows: list[dict[str, Any]]) -> int:
    return sum(price_of(r) * r["qty"] for r in rows)


def notify(n: object, to: str, body: str) -> bool:
    if isinstance(n, Notifier):
        return n.send(to, body)
    return False


def legacy_discount(total, rank):  # type: ignore
    return total * 0.9 if rank == "gold" else total
