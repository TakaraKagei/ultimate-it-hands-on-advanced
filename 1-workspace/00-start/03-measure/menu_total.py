"""注文の合計金額を計算する（00-start/03-measure で、速さを測る対象にするコード）。

このファイルは最初からあります。「AIの仕事を確かめよう」で、Claude Code に速くしてもらいます。
"""

MENU = [(f"item-{i:03d}", 300 + (i * 37) % 500) for i in range(300)]  # (商品の名前, 税抜きの値段)
TAX_RATE = 0.08


def price_of(name: str) -> int:
    for item_name, price in MENU:
        if item_name == name:
            return price
    raise KeyError(name)


def total(lines: list[tuple[str, int]]) -> int:
    """注文の明細（商品の名前, 個数）から、税込みの合計を返す。税は明細ごとに切り捨てる。"""
    result = 0
    for name, qty in lines:
        subtotal = price_of(name) * qty
        result += subtotal + int(subtotal * TAX_RATE)
    return result


ORDERS = [[(f"item-{(o * 7 + k * 13) % 300:03d}", 1 + (o + k) % 3) for k in range(5)] for o in range(2000)]


def run() -> int:
    """測る対象：2,000件の注文の合計を全部計算する。"""
    return sum(total(lines) for lines in ORDERS)


if __name__ == "__main__":
    print(run())
