"""外とつなぐ口（何ができればよいか）だけを決める。"""

from datetime import date, datetime
from typing import Protocol

from cafe.domain import Member


class Store(Protocol):
    def get_member(self, member_id: str) -> Member | None: ...
    def count_orders(self, member_id: str) -> int: ...
    def add_order(self, member_id: str, total: int, at: datetime) -> None: ...
    def sales_on(self, day: date) -> int: ...


class Mailer(Protocol):
    def send(self, to: str, body: str) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
