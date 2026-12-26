"""A01-START-003 の図とデータを作るための実験（制作用）。"""
import importlib.util, json, platform, subprocess, sys, time, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[6]
spec = importlib.util.spec_from_file_location("mt", ROOT / "1-workspace/00-start/03-measure/menu_total.py")
mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)

# 山田さんの「高速化」：税率をローカル変数に入れただけ
def total_small(lines, price_of=mt.price_of, rate=mt.TAX_RATE):
    result = 0
    for name, qty in lines:
        subtotal = price_of(name) * qty
        result += subtotal + int(subtotal * rate)
    return result
def run_small(): return sum(total_small(l) for l in mt.ORDERS)
# 辞書で値段を引く版
PRICE = dict(mt.MENU)
def total_dict(lines):
    result = 0
    for name, qty in lines:
        subtotal = PRICE[name] * qty
        result += subtotal + int(subtotal * mt.TAX_RATE)
    return result
def run_dict(): return sum(total_dict(l) for l in mt.ORDERS)
assert run_small() == mt.run() == run_dict()

def t(f):
    s = time.perf_counter(); f(); return time.perf_counter() - s

mode = sys.argv[1]
if mode == "cold":
    print(json.dumps([t(mt.run) for _ in range(40)]))
elif mode == "main":
    fs = {"before": mt.run, "again": mt.run, "small": run_small, "dict": run_dict}
    out = {k: [] for k in fs}
    for f in fs.values(): f()  # 空回し
    rng = random.Random(1)
    for r in range(200):
        keys = list(fs); rng.shuffle(keys)  # 順番の偏りをなくす
        for k in keys: out[k].append(t(fs[k]))
    print(json.dumps(out))
