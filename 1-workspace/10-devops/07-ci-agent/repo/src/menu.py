"""こもれびのメニューの値段の計算（教材用の小さなコード）。"""


def total(items, tax=0.1):
    return round(sum(p * n for p, n in items) * (1 + tax))
