"""レプリカの遅れの記録を読み、止まっていた時間と追いつく速さ、復元にかかる時間を見積もる（A01-DB-007-H2 の模範解答）。"""


def lsn(text):
    hi, lo = text.split("/")
    return (int(hi, 16) << 32) + int(lo, 16)


def lag_bytes(s):
    """主の書いた位置と、レプリカが反映した位置の差（バイト）。反映の位置がなければ None。"""
    if not s.get("replay"):
        return None
    return lsn(s["current"]) - lsn(s["replay"])


def stalls(samples, min_sec=1.0):
    """遅れがあるのに、レプリカの反映の位置が進まなかった期間。

    [{"start", "end", "sec", "max_bytes", "reported_lag_mid"}]。start は進まなくなった最初の記録の時刻、
    end は再び進んだ（か記録が終わった）時刻。reported_lag_mid は、期間のまん中の記録の replay_lag（None なら 0）。
    sec が min_sec 未満の期間は入れない。
    """
    out = []
    i = 0
    n = len(samples)
    while i < n - 1:
        a = samples[i]
        if not a.get("replay") or not lag_bytes(a):
            i += 1
            continue
        j = i
        while j + 1 < n and samples[j + 1].get("replay") == a["replay"]:
            j += 1
        end = samples[j + 1]["t"] if j + 1 < n else samples[j]["t"]
        sec = end - a["t"]
        if j > i and sec >= min_sec:
            part = samples[i:j + 1]
            out.append({"start": a["t"], "end": end, "sec": round(sec, 2),
                        "max_bytes": max(lag_bytes(s) for s in part),
                        "reported_lag_mid": part[len(part) // 2]["replay_lag"] or 0})
        i = j + 1
    return out


def replay_rate(samples):
    """となり合う記録で、反映の位置が進んだ速さの最大（バイト／秒）。"""
    best = 0.0
    for a, b in zip(samples, samples[1:]):
        if a.get("replay") and b.get("replay") and b["t"] > a["t"]:
            best = max(best, (lsn(b["replay"]) - lsn(a["replay"])) / (b["t"] - a["t"]))
    return best


def recovery_time(base_gb, copy_mb_s, wal_mb_per_h, hours_since_base, replay_mb_s):
    """ベースバックアップを戻す秒数と、そのあとの WAL を流す秒数、その合計。"""
    copy = base_gb * 1024 / copy_mb_s
    replay = wal_mb_per_h * hours_since_base / replay_mb_s
    return {"copy_sec": round(copy, 1), "replay_sec": round(replay, 1), "total_sec": round(copy + replay, 1)}


def worst_loss_sec(archive_timeout_s, replica=False, replica_lag_s=0.0):
    """主が壊れたとき、失いうる時間の最悪。保管だけなら archive_timeout、レプリカがあればその遅れ。"""
    return replica_lag_s if replica else float(archive_timeout_s)
