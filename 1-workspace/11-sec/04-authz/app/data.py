"""11-04 の練習用のデータ（すべて架空）。"""

STORES = {"s1": {"name": "本店", "region": "east"}, "s2": {"name": "駅前店", "region": "east"},
          "s3": {"name": "空港店", "region": "west"}}
USERS = {   # トークン → 利用者
    "tok-sato": {"id": "sato", "role": "staff", "store": "s1"},
    "tok-kimura": {"id": "kimura", "role": "manager", "store": "s1"},
    "tok-tanaka": {"id": "tanaka", "role": "manager", "store": "s3"},
    "tok-area": {"id": "area_east", "role": "area_manager", "store": None},
    "tok-hq": {"id": "hq", "role": "hq_admin", "store": None},
    "tok-audit": {"id": "audit", "role": "auditor", "store": None},
}
ORDERS = {"o1": {"store": "s1", "amount": 1200}, "o2": {"store": "s2", "amount": 8000}, "o3": {"store": "s3", "amount": 3000},
          "o4": {"store": "s1", "amount": 9000}}
EMPLOYEES = {"e1": {"store": "s1", "salary": 230000}, "e2": {"store": "s2", "salary": 240000},
             "e3": {"store": "s3", "salary": 250000}}


def resource(kind, rid):
    """API の対象を、認可で使う形の辞書にする。ないときは None。"""
    if kind == "store" and rid in STORES:
        return {"type": "store", "id": rid, "store": rid, "region": STORES[rid]["region"]}
    if kind == "order" and rid in ORDERS:
        return {"type": "order", "id": rid, **ORDERS[rid]}
    if kind == "employee" and rid in EMPLOYEES:
        return {"type": "employee", "id": rid, "store": EMPLOYEES[rid]["store"]}
    return None
