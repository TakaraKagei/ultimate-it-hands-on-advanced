"""A01-ARCH-001-H1 模範解答：前提から、頼みの数・山の高さ・保存する量・台数を見積もる。"""

import csv
import json
import math
from pathlib import Path

DAY = 86400


def load_assumptions(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_series(path):
    """CSV（時刻, 数）を読んで、数のリストを返す。"""
    with open(path, encoding="utf-8") as f:
        return [int(r["requests"]) for r in csv.DictReader(f)]


def daily_requests(a):
    """1 日の頼みの数 ＝ 会員 × 使う人の割合 × (注文 × 1 注文の頼み ＋ 見るだけの頼み)。"""
    active = a["members"] * a["active_ratio"]
    return active * (a["orders_per_active"] * a["requests_per_order"] + a["browse_requests_per_active"])


def avg_rps(daily):
    return daily / DAY


def percentile(values, p):
    """最も近い順位の方法（nearest-rank）。p は 0〜100。"""
    if not values:
        raise ValueError("値がありません")
    s = sorted(values)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]


def peak_rps(series, seconds_per_point):
    """いちばん忙しい点の、1 秒あたりの数。"""
    return max(series) / seconds_per_point


def storage_bytes(a, years=None):
    """注文とログを、保存する年数と複製の数まで含めて何バイトか。"""
    years = a["retention_years"] if years is None else years
    d = daily_requests(a)
    orders = a["members"] * a["active_ratio"] * a["orders_per_active"]
    per_day = orders * a["order_bytes"] + d * a["log_bytes_per_request"]
    return per_day * 365 * years * a["replicas"]


def servers_needed(peak, per_server_rps, target_util=0.6, spare=1):
    """山の高さを、1 台の上限の target_util までで受ける台数。1 台落ちても足りるよう spare を足す。"""
    return math.ceil(peak / (per_server_rps * target_util)) + spare


def human(n):
    for unit, size in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= size:
            return f"{n / size:.1f} {unit}"
    return f"{n:.0f} B"
