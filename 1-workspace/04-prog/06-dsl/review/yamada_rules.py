"""山田さんの「割引ルール」（店長がルールを Python の式で書き、eval で動かす）。

山田さんのメモ：
- 自分で言語を作るのは大変なので、Python の eval を使った。1行で書ける
- __builtins__ を空にしたので、危ない関数は呼べない。安全
- 文法のまちがいは、Python の SyntaxError が教えてくれる
- 店長は Python の式を覚えればよい（rank == "gold" and total >= 1000 など）
"""

RULES = {
    "ランチ": ("11 <= hour < 14 and weekday", "100"),
    "ゴールド会員": ('rank == "gold"', "total * 0.1"),
    "まとめ買い": ("items >= 5", "min(300, total * 0.05)"),
}

SAFE = {"__builtins__": {}, "min": min, "max": max}


def discount(order, rules=RULES):
    best = 0
    for cond, expr in rules.values():
        if eval(cond, SAFE, order):
            best = max(best, int(eval(expr, SAFE, order)))
    return min(best, order["total"])
