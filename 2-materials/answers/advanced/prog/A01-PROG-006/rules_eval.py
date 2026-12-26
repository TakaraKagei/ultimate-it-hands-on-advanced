"""割引ルールの評価（A01-PROG-006-H2 の模範解答）。"""

import math

ARITH = {"+", "-", "*", "/"}
ORDER = {"<", "<=", ">", ">="}
FUNCS = {"min": (2, min), "max": (2, max), "floor": (1, math.floor)}


class RuleError(Exception):
    pass


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def evaluate(node, env, budget=10000):
    steps = [budget]

    def ev(n):
        steps[0] -= 1
        if steps[0] < 0:
            raise RuleError("計算が多すぎる")
        kind = n[0]
        if kind in ("num", "str", "bool"):
            return n[1]
        if kind == "name":
            if n[1] not in env:
                raise RuleError(f"知らない名前 {n[1]}")
            return env[n[1]]
        if kind == "neg":
            v = ev(n[1])
            if not _is_num(v):
                raise RuleError("- は数にだけ使える")
            return -v
        if kind == "not":
            v = ev(n[1])
            if not isinstance(v, bool):
                raise RuleError("not は true/false にだけ使える")
            return not v
        if kind == "call":
            name, args = n[1], n[2]
            if name not in FUNCS:
                raise RuleError(f"知らない関数 {name}")
            want, fn = FUNCS[name]
            if len(args) != want:
                raise RuleError(f"{name} の引数は {want} 個")
            vals = [ev(a) for a in args]
            if not all(_is_num(v) for v in vals):
                raise RuleError(f"{name} には数を渡す")
            return fn(*vals)
        if kind == "bin":
            op = n[1]
            if op in ("and", "or"):
                left = ev(n[2])
                if not isinstance(left, bool):
                    raise RuleError(f"{op} は true/false にだけ使える")
                if (op == "and" and not left) or (op == "or" and left):
                    return left
                right = ev(n[3])
                if not isinstance(right, bool):
                    raise RuleError(f"{op} は true/false にだけ使える")
                return right
            a, b = ev(n[2]), ev(n[3])
            if op in ARITH:
                if not (_is_num(a) and _is_num(b)):
                    raise RuleError(f"{op} は数どうしにだけ使える")
                if op == "/":
                    if b == 0:
                        raise RuleError("0で割った")
                    return a / b
                return a + b if op == "+" else a - b if op == "-" else a * b
            if op in ("==", "!="):
                same = (_is_num(a) and _is_num(b)) or type(a) is type(b)
                if not same:
                    raise RuleError(f"{op} は同じ種類どうしで比べる")
                return (a == b) if op == "==" else (a != b)
            if op in ORDER:
                if not ((_is_num(a) and _is_num(b)) or (isinstance(a, str) and isinstance(b, str))):
                    raise RuleError(f"{op} は数どうしか、文字どうしで比べる")
                return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
        raise RuleError(f"知らない形 {kind}")

    return ev(node)


def names_in(node):
    """式の中で使っている変数の名前（関数の名前は除く）。"""
    if node[0] == "name":
        return {node[1]}
    out = set()
    for part in node[1:]:
        if isinstance(part, tuple):
            out |= names_in(part)
        elif isinstance(part, list):
            for x in part:
                out |= names_in(x)
    return out


def check(rules, allowed):
    """動かす前に見つけられるまちがい（知らない名前・知らない関数）を、ルールの名前つきで返す。"""
    problems = []
    for _, title, cond, expr in rules:
        for name in sorted(names_in(cond) | names_in(expr)):
            if name not in allowed:
                problems.append(f"{title}：知らない名前 {name}")
        for fn in sorted(_calls(cond) | _calls(expr)):
            if fn not in FUNCS:
                problems.append(f"{title}：知らない関数 {fn}")
    return problems


def _calls(node):
    out = {node[1]} if node[0] == "call" else set()
    for part in node[1:]:
        if isinstance(part, tuple):
            out |= _calls(part)
        elif isinstance(part, list):
            for x in part:
                out |= _calls(x)
    return out


def apply_rules(rules, env, budget=10000):
    """当てはまるルールのうち、割引がいちばん大きいものの (割引の円, 名前)。なければ (0, None)。
    割引は切り捨てて整数にし、0〜total の範囲におさめる。"""
    best, best_title = 0, None
    for _, title, cond, expr in rules:
        ok = evaluate(cond, env, budget)
        if not isinstance(ok, bool):
            raise RuleError(f"{title}：when のあとは true/false になる式")
        if not ok:
            continue
        v = evaluate(expr, env, budget)
        if not _is_num(v):
            raise RuleError(f"{title}：then のあとは数になる式")
        yen = max(0, min(int(env["total"]), math.floor(v)))
        if yen > best:
            best, best_title = yen, title
    return best, best_title
