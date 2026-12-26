"""09-04 の実験：東京のつもりの DB（主）と、遠いリージョンのつもりの DB（複製）を、片道 DELAY ミリ秒の回線でつなぐ。
同期と非同期の複製で、注文1件を確定する時間と、主が突然止まったときに失う注文の数（RPO）を測る。

    python 09-cloud/04-regions/tools/region_lab.py

使うのは手元の postgres:18 と python:3.14-slim だけ。ポートは開けない。パスワードは練習用で、外からはつなげない。
名前は uitho-reg- で始まり、最後に必ず消す。
"""

import json
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
NET = "uitho-reg-net"
PG, PY = "postgres:18", "python:3.14-slim"
DELAY = 40          # 片道（ミリ秒）。往復で 80 ミリ秒
APP = L / "app"


def sh(*cmd, check=True, timeout=180):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd[:6])}...\n{r.stdout[-300:]}\n{r.stderr[-600:]}")
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-reg-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def psql(container, sql, host="localhost"):
    return sh("docker", "exec", container, "psql", "-h", host, "-U", "postgres", "-At", "-c", sql)


def wait_sql(container, sql="select 1", tries=100):
    for _ in range(tries):
        try:
            return psql(container, sql)
        except RuntimeError:
            time.sleep(0.2)
    raise RuntimeError(f"{container} が起動しない")


def setup(sync):
    cleanup()
    sh("docker", "network", "create", NET)
    sh("docker", "run", "-d", "--name", "uitho-reg-tokyo", "--network", NET, "-e", "POSTGRES_PASSWORD=practice-only",
       "-v", f"{APP / 'init-replication.sh'}:/docker-entrypoint-initdb.d/init-replication.sh:ro", PG,
       "-c", "wal_level=replica", "-c", "max_wal_senders=5")
    time.sleep(3)
    wait_sql("uitho-reg-tokyo")
    time.sleep(2)
    wait_sql("uitho-reg-tokyo")
    psql("uitho-reg-tokyo", "create table orders(id bigserial primary key, note text, at timestamptz default now())")
    sh("docker", "run", "-d", "--name", "uitho-reg-wan", "--network", NET, "-v", f"{APP}:/app:ro", PY,
       "python", "/app/wan.py", "5432", "uitho-reg-tokyo", "5432", str(DELAY))
    time.sleep(1)
    sh("docker", "run", "-d", "--name", "uitho-reg-far", "--network", NET, "--user", "postgres", PG, "bash", "-c",
       "pg_basebackup -h uitho-reg-wan -U postgres -D /tmp/rep -R -X stream -c fast && chmod 700 /tmp/rep "
       "&& exec postgres -D /tmp/rep -c hot_standby=on")
    wait_sql("uitho-reg-far", "select pg_is_in_recovery()")
    if sync:
        psql("uitho-reg-tokyo", "alter system set synchronous_standby_names = '*'")
        psql("uitho-reg-tokyo", "select pg_reload_conf()")
        for _ in range(50):
            if psql("uitho-reg-tokyo", "select sync_state from pg_stat_replication") == "sync":
                break
            time.sleep(0.2)


def pgbench(args, log=False):
    """主と同じネットワーク（同じリージョン）にいる注文のアプリのつもりで、pgbench を流す。"""
    cmd = ["docker", "run", "--rm", "--name", "uitho-reg-app", "--network", NET, "-e", "PGPASSWORD=practice-only",
           "-v", f"{APP}:/app:ro", "-w", "/tmp", PG, "bash", "-c",
           f"pgbench -h uitho-reg-tokyo -U postgres -n -f /app/insert.sql {args} postgres 2>&1"
           + ("; cat pgbench_log.* 2>/dev/null | wc -l" if log else "")]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300).stdout


def latency(out):
    for line in out.splitlines():
        if line.startswith("latency average"):
            return float(line.split("=")[1].split()[0])
    raise RuntimeError(out[-500:])


def crash_test(sync, run_s=12, cut_at=6):
    """注文を流しているあいだに、回線を切って主を止め、複製を昇格させる。確定した数と、複製に残った数を比べる。"""
    setup(sync)
    p = subprocess.Popen(["docker", "run", "--rm", "--name", "uitho-reg-app", "--network", NET, "-e", "PGPASSWORD=practice-only",
                          "-v", f"{APP}:/app:ro", "-w", "/tmp", PG, "bash", "-c",
                          f"pgbench -h uitho-reg-tokyo -U postgres -n -f /app/insert.sql -c 4 -T {run_s} -l postgres >/dev/null 2>&1;"
                          " cat pgbench_log.* | wc -l"], stdout=subprocess.PIPE, text=True)
    time.sleep(cut_at)
    sh("docker", "kill", "uitho-reg-wan", check=False)          # 回線が切れる
    sh("docker", "kill", "uitho-reg-tokyo", check=False)        # 東京が止まる
    acked = int(p.communicate(timeout=120)[0].strip() or 0)
    t0 = time.time()
    psql("uitho-reg-far", "select pg_promote(true, 60)")
    psql("uitho-reg-far", "insert into orders(note) values ('after-failover')")
    promote_s = time.time() - t0
    kept = int(psql("uitho-reg-far", "select count(*) from orders where note = 'order'"))
    return {"sync": sync, "acked": acked, "on_replica": kept, "lost": max(0, acked - kept),
            "extra": max(0, kept - acked), "promote_s": round(promote_s, 2), "cut_at_s": cut_at}


def main():
    res = {"delay_ms_one_way": DELAY}
    try:
        setup(sync=False)
        res["ping_far_ms"] = latency(sh("docker", "run", "--rm", "--network", NET, "-e", "PGPASSWORD=practice-only",
                                        "-v", f"{APP}:/app:ro", "-w", "/tmp", PG, "bash", "-c",
                                        "pgbench -h uitho-reg-wan -U postgres -n -f /app/select.sql -c 1 -t 50 postgres 2>&1"))
        res["async_commit_ms"] = latency(pgbench("-c 1 -t 300"))
        out = pgbench("-c 4 -T 5")
        res["async_c4_latency_ms"] = latency(out)
        res["async_c4_tps"] = float([x for x in out.splitlines() if x.startswith("tps")][0].split("=")[1].split()[0])
        lag = psql("uitho-reg-tokyo", "select coalesce(extract(epoch from replay_lag)*1000, 0) from pg_stat_replication")
        res["replay_lag_ms_after"] = round(float(lag or 0), 1)
        setup(sync=True)
        res["sync_commit_ms"] = latency(pgbench("-c 1 -t 100"))
        out = pgbench("-c 4 -T 5")
        res["sync_c4_latency_ms"] = latency(out)
        res["sync_c4_tps"] = float([x for x in out.splitlines() if x.startswith("tps")][0].split("=")[1].split()[0])
        res["crash_async"] = crash_test(False)
        res["crash_sync"] = crash_test(True)
    finally:
        cleanup()
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "region.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
