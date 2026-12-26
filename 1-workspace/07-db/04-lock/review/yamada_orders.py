"""クリスマスケーキの予約と、店どうしの在庫の移しかえ（山田）。

db.query / db.execute は、PostgreSQL につなぐ部品（作りもの）。分離レベルは既定（READ COMMITTED）。
年末に「在庫がマイナスになった」「たまに注文が止まる」と言われたので、最後に対策を足しました。
"""

import time


def reserve_cake(db, member_id, item_id, qty):
    db.execute("begin")
    stock = db.query("select stock from item where id = %s", item_id)
    if stock < qty:
        db.execute("rollback")
        return "売り切れ"
    points = call_point_service(member_id, qty)        # 外のポイントのサービスを呼ぶ（0.2〜3秒）
    db.execute("update item set stock = %s where id = %s", stock - qty, item_id)
    db.execute("update member set points = points + %s where id = %s", points, member_id)
    db.execute("commit")
    return "予約しました"


def move_stock(db, from_store, to_store, item_id, qty):
    """店から店へ在庫を移す。from と to は、そのときによって入れかわる。"""
    db.execute("begin")
    db.execute("update store_stock set stock = stock - %s where store_id = %s and item_id = %s",
               qty, from_store, item_id)
    db.execute("update store_stock set stock = stock + %s where store_id = %s and item_id = %s",
               qty, to_store, item_id)
    db.execute("commit")


# ---- 対策（12月24日に追加）
# 1. エラーが出たら、お客さんの画面に「混み合っています。もう一度お試しください」と出す。
# 2. 注文が止まらないように、reserve_cake の最初で `lock table item in exclusive mode` を流す。


def call_point_service(member_id, qty):
    time.sleep(0.2)
    return 10 * qty
