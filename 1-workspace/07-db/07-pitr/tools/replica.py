"""07-07 の実験：レプリカを作り、遅れ（lag）を測る。レプリカがバックアップの代わりにならないことも確かめる。

    python 07-db/07-pitr/tools/lab.py up
    python 07-db/07-pitr/tools/replica.py          # 1分ほど

結果は画面と out/replica.json に、遅れの記録（0.1秒ごと）は out/lag_samples.json に出す（H2 で読む）。
"""

import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402

sys.path.insert(0, str(HERE.parents[1]))
from pgsession import Session  # noqa: E402

P, R = lab.PRIMARY, lab.REPLICA


def until_visible(r, sql_check, expect, t0, timeout=10):
    """r（レプリカにつないだ Session）で、結果が expect になるまで読み続ける。t0 からのミリ秒を返す。"""
    while time.perf_counter() - t0 < timeout:
        if r.run(sql_check).rows == [expect]:
            return round((time.perf_counter() - t0) * 1000, 1)
    return None


def sample(s):
    row = s.run("select extract(epoch from clock_timestamp()), pg_current_wal_lsn(),"
                     " coalesce(sent_lsn::text, ''), coalesce(replay_lsn::text, ''),"
                     " coalesce(extract(epoch from replay_lag)::text, '')"
                     " from pg_stat_replication right join (select 1) x on true limit 1").rows[0]
    t, cur, sent, replay, lag = row.split("\t")
    return {"t": float(t), "current": cur, "sent": sent or None, "replay": replay or None,
            "replay_lag": float(lag) if lag else None}


class Sampler:
    def __init__(self):
        self.s = Session("sampler", lab.DB, container=P)
        self.rows, self.stop = [], threading.Event()
        self.th = threading.Thread(target=self.loop)

    def loop(self):
        while not self.stop.is_set():
            self.rows.append(sample(self.s))
            time.sleep(0.1)

    def __enter__(self):
        self.th.start()
        return self

    def __exit__(self, *e):
        self.stop.set()
        self.th.join()


def main():
    lab.up()
    res = {}
    lab.sql(P, "drop table if exists events; create table events (id bigserial primary key, body text, at timestamptz default clock_timestamp())")
    lab.replica_up()
    res["replica_in_recovery"] = lab.sql(R, "select pg_is_in_recovery()")
    try:
        lab.sql(R, "insert into events (body) values ('x')")
        res["write_on_replica"] = "ok"
    except RuntimeError as e:
        res["write_on_replica"] = str(e).splitlines()[0]

    # 書いたものが、レプリカに見えるまで（確定してから）
    p, r = Session("P", lab.DB, container=P), Session("R", lab.DB, container=R)
    times = []
    for i in range(20):
        p.run(f"insert into events (id, body) values ({1000 + i}, 'hello')")
        times.append(until_visible(r, f"select count(*) from events where id = {1000 + i}", "1", time.perf_counter()))
    res["visible_ms"] = {"min": min(times), "median": sorted(times)[10], "max": max(times)}

    # 事故もすぐ伝わる
    p.run("delete from events")
    res["delete_reached_replica_ms"] = until_visible(r, "select count(*) from events", "0", time.perf_counter())

    # 重い書きこみと、レプリカを 4 秒止めたとき
    with Sampler() as s:
        time.sleep(0.5)
        lab.sql(P, "insert into events (body) select repeat('x', 200) from generate_series(1, 1000000)")
        time.sleep(1.0)
        lab.docker("pause", R)
        paused_at = time.time()
        lab.sql(P, "insert into events (body) select repeat('y', 200) from generate_series(1, 500000)")
        while time.time() - paused_at < 4:
            time.sleep(0.1)
        lab.docker("unpause", R)
        res["paused_sec"] = round(time.time() - paused_at, 1)
        for _ in range(300):
            x = sample(p)
            if x["replay"] == x["current"]:
                break
            time.sleep(0.1)
        time.sleep(0.5)
    res["samples"] = len(s.rows)
    res["rows_primary"] = lab.sql(P, "select count(*) from events")
    res["rows_replica"] = lab.sql(R, "select count(*) from events")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "lag_samples.json").write_text(json.dumps(s.rows, indent=0) + "\n")
    (out / "replica.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
