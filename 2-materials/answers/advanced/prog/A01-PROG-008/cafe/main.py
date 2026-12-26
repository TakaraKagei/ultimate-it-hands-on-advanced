"""組み立てる場所。本物の部品をつないで、OrderService を作る。"""

import sqlite3

from cafe.adapters import FileMailer, SqliteStore, SystemClock
from cafe.service import OrderService


def build(db_path="cafe.db", mail_log="out/mail.log"):
    store = SqliteStore(sqlite3.connect(db_path))
    return OrderService(store, FileMailer(mail_log), SystemClock()), store
