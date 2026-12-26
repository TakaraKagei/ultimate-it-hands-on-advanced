"""あなたの rules_parse.py と rules_eval.py で、ルールのファイルを読んで注文に当てる。

    python3 tools/try_rules.py rules/sample.rule
    python3 tools/try_rules.py rules/broken.rule
"""

import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from make_orders import orders  # noqa: E402
from rules_eval import apply_rules, check  # noqa: E402
from rules_parse import RuleSyntaxError, parse_rules  # noqa: E402

text = Path(sys.argv[1]).read_text(encoding="utf-8")
try:
    rules = parse_rules(text)
except RuleSyntaxError as e:
    line = text.splitlines()[e.line - 1]
    print(f"{sys.argv[1]}：{e}")
    print("   ", line)
    print("   ", " " * (e.col - 1) + "^")
    sys.exit(1)
problems = check(rules, {"total", "items", "rank", "hour", "weekday", "rain"})
if problems:
    print("\n".join(problems))
    sys.exit(1)
used, total = Counter(), 0
for o in orders(1000):
    yen, title = apply_rules(rules, o)
    used[title] += 1
    total += yen
print(f"ルール {len(rules)} 個、注文1000件の割引の合計 {total:,} 円")
for title, n in used.most_common():
    print(f"  {title or '（割引なし）'}：{n} 件")
