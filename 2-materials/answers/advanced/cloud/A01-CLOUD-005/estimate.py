"""A01-CLOUD-005-H1 の模範解答：使う量から、1か月の費用を見積もる。"""

import math


def tiered(qty, tiers):
    """段階の単価。tiers は [(この段の上限の量 か None, 単価)]。上限は前の段からの「累計」。"""
    cost, prev = 0.0, 0.0
    for upto, price in tiers:
        top = math.inf if upto is None else upto
        if qty > prev:
            cost += (min(qty, top) - prev) * price
        prev = top
    return cost


def bytes_per_visit(measured, mode, per_visit, returning):
    """1回の訪問で外へ出るバイト数（本文 + ヘッダー）。
    mode "plain"：毎回全部取る。"tuned"：初めての人は全部（圧縮あり）、戻ってきた人は 304 の返事だけ。"""
    m = measured[mode]
    total = 0.0
    for f, n in per_visit.items():
        first = m[f"{f}/first"]["body"] + m[f"{f}/first"]["header"]
        if mode == "tuned" and returning:
            again = m[f"{f}/revalidate"]["body"] + m[f"{f}/revalidate"]["header"]
        else:
            again = first
        total += n * again if returning else n * first
    return total


def monthly_transfer_gb(measured, mode, traffic):
    """1か月に外へ出る GB（1 GB = 1024³ バイト）。"""
    v, r = traffic["visits"], traffic["returning_share"]
    b = (v * (1 - r) * bytes_per_visit(measured, mode, traffic["per_visit"], False)
         + v * r * bytes_per_visit(measured, mode, traffic["per_visit"], True))
    return b / 1024 ** 3


def monthly_log_gb(bytes_per_request, requests):
    return bytes_per_request * requests / 1024 ** 3


def estimate(usage, prices):
    """usage：compute_hours（{種類: 時間}）・nat_hours・nat_gb・transfer_gb・log_gb・storage_gb。
    {"items": {項目: 円}, "total": 円}（どちらも整数に丸める）。ログは取りこみと、その月の保存の両方。"""
    items = {}
    for kind, h in usage.get("compute_hours", {}).items():
        items[f"compute:{kind}"] = h * prices["compute_hour"][kind]
    items["nat"] = usage.get("nat_hours", 0) * prices["nat_hour"] + usage.get("nat_gb", 0) * prices["nat_gb"]
    items["transfer"] = tiered(usage.get("transfer_gb", 0), prices["transfer_out_tiers"])
    lg = usage.get("log_gb", 0)
    items["logs"] = lg * (prices["logs_ingest_gb"] + prices["logs_store_gb_month"])
    items["storage"] = usage.get("storage_gb", 0) * prices["storage_gb_month"]
    items = {k: round(v) for k, v in items.items()}
    return {"items": items, "total": sum(items.values())}
