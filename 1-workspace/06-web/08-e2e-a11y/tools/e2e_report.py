"""コンテナの中で動く。2 つのテストを N 回ずつ動かし、合格の数と、描いたあとの画面の問題を out/ に書く。"""

import json
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
out = {}
for name in ("test_yamada.py", "test_role.py"):
    ok, secs = 0, []
    for _ in range(N):
        t = time.perf_counter()
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"e2e/{name}"],
                           cwd=L, capture_output=True, text=True)
        secs.append(time.perf_counter() - t)
        ok += r.returncode == 0
    out[name] = {"runs": N, "passed": ok, "mean_s": round(sum(secs) / N, 2)}
    print(f"{name:<16} {ok}/{N} 合格　平均 {sum(secs) / N:.2f} 秒", flush=True)

# 描いたあとの画面（JavaScript が足した部品も入る）を取り出して、自分の a11y.py で調べる
from playwright.sync_api import sync_playwright  # noqa: E402

sys.path.insert(0, str(L))
rendered = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    for f in ("yamada.html", "good.html"):
        pg.goto(f"http://127.0.0.1:8765/{f}")
        pg.wait_for_load_state("networkidle")
        rendered[f] = pg.content()
        snap = pg.locator("body").aria_snapshot()
        (L / "out").mkdir(exist_ok=True)
        (L / "out" / f"{f}.aria.yml").write_text(snap)
        (L / "out" / f"{f}.rendered.html").write_text(rendered[f])
        print(f"\n{f} の、画面読み上げが見る木（aria_snapshot）：\n{snap}")
        # キーボードだけで「注文する」に届くか
        pg.goto(f"http://127.0.0.1:8765/{f}")
        pg.wait_for_load_state("networkidle")
        seen = []
        for _ in range(12):
            pg.keyboard.press("Tab")
            seen.append(pg.evaluate("(() => { const e = document.activeElement; return e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' ' + (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 12); })()"))
        out[f"tab:{f}"] = seen
        print(f"Tab キーで移る順：{seen}")
    b.close()
try:
    import a11y
    for f, h in rendered.items():
        out[f"audit:{f}"] = a11y.audit(h)
        print(f"a11y.audit（描いたあと）{f}：{a11y.audit(h)}")
except ImportError:
    print("（a11y.py がまだないので、描いたあとの画面の検査は飛ばしました）")
(L / "out" / "e2e.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
