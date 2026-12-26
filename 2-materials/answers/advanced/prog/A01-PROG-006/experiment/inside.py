"""コンテナの中で、自作のルール言語と eval を比べる（exp_dsl.py が呼ぶ）。"""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path("/repo")
WS = ROOT / "1-workspace/04-prog/06-dsl"
sys.path[:0] = [str(WS / "tools"), str(WS / "review"), str(ROOT / "2-materials/answers/advanced/prog/A01-PROG-006")]
import yamada_rules  # noqa: E402
from make_orders import orders  # noqa: E402
from rules_eval import RuleError, apply_rules, evaluate  # noqa: E402
from rules_parse import RuleSyntaxError, parse_expr, parse_rules  # noqa: E402


def run(code, timeout=10):
    """別のプロセスで動かす（止まらないものに備えて）。"""
    t = time.perf_counter()
    try:
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=timeout,
                           cwd=str(WS / "review"))
        lines = p.stderr.strip().splitlines()
        out = (p.stdout.strip() or (lines[-1] if lines else f"終了コード {p.returncode}"))[:200]
    except subprocess.TimeoutExpired:
        out = f"{timeout}秒で止めた"
    return {"out": out, "s": round(time.perf_counter() - t, 2)}


def main():
    res = {"python": sys.version.split()[0]}
    os_ = orders(20000)
    rules = parse_rules((WS / "rules/sample.rule").read_text(encoding="utf-8"))

    # 1. 速さ：自作（木をたどる）と eval
    t = time.perf_counter()
    mine = [apply_rules(rules, o)[0] for o in os_]
    res["mine_s"] = round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    yam = [yamada_rules.discount(o) for o in os_]
    res["eval_s"] = round(time.perf_counter() - t, 3)
    compiled = {k: (compile(c, k, "eval"), compile(e, k, "eval")) for k, (c, e) in yamada_rules.RULES.items()}

    def yam_compiled(o):
        best = 0
        for c, e in compiled.values():
            if eval(c, yamada_rules.SAFE, o):
                best = max(best, int(eval(e, yamada_rules.SAFE, o)))
        return min(best, o["total"])
    t = time.perf_counter()
    [yam_compiled(o) for o in os_]
    res["eval_compiled_s"] = round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    for _ in range(200):
        parse_rules((WS / "rules/sample.rule").read_text(encoding="utf-8"))
    res["parse_ms"] = round((time.perf_counter() - t) / 200 * 1000, 3)
    res["orders"] = len(os_)

    # 2. 山田さんの eval で、店長のルールに何が書けてしまうか
    pre = "import yamada_rules as y; o={'total':1000,'items':1,'rank':'gold','hour':12,'weekday':True};"
    attacks = {
        "import": "__import__('os').listdir('/')",
        "subclasses": "[c for c in ().__class__.__base__.__subclasses__() if c.__name__ == '_wrap_close'][0]"
                      ".__init__.__globals__['listdir']('/')[:5]",
        "big_power": "9 ** 9 ** 9",
        "big_list": "[0] * 10 ** 10",
    }
    res["yamada_attacks"] = {}
    for k, expr in attacks.items():
        code = pre + f"print(repr(eval({expr!r}, y.SAFE, o))[:120])"
        res["yamada_attacks"][k] = run(code)
    # 同じものを自作の言語で
    res["mine_attacks"] = {}
    for k, expr in {"import": "__import__(\"os\")", "subclasses": "().__class__", "big_power": "9 ** 9 ** 9",
                    "loop": " + ".join(["total"] * 20000)}.items():
        try:
            evaluate(parse_expr(expr), {"total": 1})
            res["mine_attacks"][k] = "動いた"
        except (RuleSyntaxError, RuleError) as e:
            res["mine_attacks"][k] = f"{type(e).__name__}: {e}"

    # 3. まちがいのメッセージ
    broken = (WS / "rules/broken.rule").read_text(encoding="utf-8")
    try:
        parse_rules(broken)
    except RuleSyntaxError as e:
        res["mine_broken"] = str(e)
    fixed = broken.replace('rank = "gold"', 'rank == "gold"')
    try:
        parse_rules(fixed)
    except RuleSyntaxError as e:
        res["mine_broken2"] = str(e)
    msgs = {}
    for cond in ['rank = "gold"', "min(300, total * 0.05", "11 <= hour < 14 and weekday"]:
        try:
            compile(cond, "rule", "eval")
            msgs[cond] = "エラーなし"
        except SyntaxError as e:
            msgs[cond] = f"SyntaxError: {e.msg}"
    res["eval_broken"] = msgs
    # 4. 入れ子
    deep = "(" * 5000 + "1" + ")" * 5000
    try:
        parse_expr(deep)
    except RuleSyntaxError as e:
        res["mine_deep"] = str(e)
    try:
        compile(deep, "rule", "eval")
        res["eval_deep"] = "エラーなし"
    except (SyntaxError, RecursionError, MemoryError) as e:
        res["eval_deep"] = f"{type(e).__name__}: {e}"
    # 5. 結果が同じか（ランチの条件だけ違う：雨の日は山田さんの版にない）
    res["same_without_rain"] = sum(1 for a, b in zip(mine, yam) if a == b)
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
