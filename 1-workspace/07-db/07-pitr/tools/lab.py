"""07-07 の実験室：WAL を保管する PostgreSQL・ある時点への復元・レプリカを、Docker のコンテナで作る。

    python 07-db/07-pitr/tools/lab.py up          # 主（primary）を作る。WAL を保管する設定
    python 07-db/07-pitr/tools/lab.py status      # 動いているコンテナと、保管した WAL の数
    python 07-db/07-pitr/tools/lab.py down        # この実験室のコンテナ・ボリューム・ネットワークを全部消す

ほかのプログラムからは `import lab` で使う（accident.py・replica.py）。
名前はどれも uitho-pitr- で始まる。ポートは外に開けない。イメージは 07章と同じ postgres:18。
"""

import subprocess
import sys
import time

IMAGE = "postgres:18"
NET = "uitho-pitr-net"
PRIMARY = "uitho-pitr-primary"
RESTORE = "uitho-pitr-restore"
REPLICA = "uitho-pitr-replica"
VOLUMES = ["uitho-pitr-primary-data", "uitho-pitr-archive", "uitho-pitr-backup", "uitho-pitr-restore-data",
           "uitho-pitr-replica-data"]
PGDATA = "/pgdata/data"
DB = "shop"
PRIMARY_ARGS = [
    "-c", "wal_level=replica",
    "-c", "archive_mode=on",
    "-c", "archive_command=test ! -f /archive/%f && cp %p /archive/%f",
    "-c", "archive_timeout=60",
    "-c", "max_wal_senders=5",
    "-c", "wal_keep_size=256MB",
]


def docker(*args, check=True, input=None):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, input=input)
    if check and r.returncode:
        raise RuntimeError(f"docker {' '.join(args[:4])}…: {r.stderr.strip()[-500:]}")
    return r


def exists(kind, name):
    return docker(kind, "inspect", name, check=False).returncode == 0


def wait_ready(name, db=DB, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if docker("exec", name, "pg_isready", "-U", "postgres", check=False).returncode == 0:
            if docker("exec", name, "psql", "-U", "postgres", "-d", db, "-Atc", "select 1", check=False).returncode == 0:
                return time.time() - t0
        time.sleep(0.3)
    raise RuntimeError(f"{name} が起動しませんでした（docker logs {name} で確かめる）")


def sql(name, text, db=DB):
    r = docker("exec", "-i", name, "psql", "-U", "postgres", "-d", db, "-X", "-q", "-A", "-t", "-F", "\t",
               "-v", "ON_ERROR_STOP=1", check=False, input=text)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def sh(name, script, user="postgres"):
    return docker("exec", "-u", user, name, "bash", "-c", script).stdout


def helper(script, *mounts, network=False):
    """使い捨てのコンテナで、ボリュームの中を準備する（root で動く）。"""
    args = ["run", "--rm"]
    if network:
        args += ["--network", NET]
    for m in mounts:
        args += ["-v", m]
    return docker(*args, IMAGE, "bash", "-c", script).stdout


def up():
    if not exists("network", NET):
        docker("network", "create", NET)
    if exists("container", PRIMARY):
        docker("start", PRIMARY)
    else:
        helper("mkdir -p /archive /backup && chown postgres:postgres /archive /backup",
               "uitho-pitr-archive:/archive", "uitho-pitr-backup:/backup")
        docker("run", "-d", "--name", PRIMARY, "--network", NET, "--shm-size=256m",
               "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "-e", f"POSTGRES_DB={DB}", "-e", f"PGDATA={PGDATA}",
               "-v", "uitho-pitr-primary-data:/pgdata", "-v", "uitho-pitr-archive:/archive",
               "-v", "uitho-pitr-backup:/backup", IMAGE, *PRIMARY_ARGS)
        wait_ready(PRIMARY)
        sh(PRIMARY, f"grep -q '^host replication' {PGDATA}/pg_hba.conf || echo 'host replication all all trust' >> {PGDATA}/pg_hba.conf")
        sql(PRIMARY, "select pg_reload_conf()")
    wait_ready(PRIMARY)


def base_backup(label="base"):
    """主の、いまの全体のコピー（ベースバックアップ）を /backup/<label> に作る。"""
    sh(PRIMARY, f"rm -rf /backup/{label} && pg_basebackup -U postgres -D /backup/{label} -X none -c fast")
    return sh(PRIMARY, f"du -sm /backup/{label} | cut -f1").strip()


def archived():
    out = sh(PRIMARY, "ls /archive | grep -v '\\.' ; true")
    return [x for x in out.split() if x]


def restore(target_settings, label="base"):
    """ベースバックアップと保管した WAL から、別のコンテナ（uitho-pitr-restore）に復元する。秒数を返す。"""
    docker("rm", "-f", RESTORE, check=False)
    docker("volume", "rm", "uitho-pitr-restore-data", check=False)
    conf = "\n".join(["restore_command = 'cp /archive/%f %p'", "recovery_target_action = 'promote'",
                      *[f"{k} = '{v}'" for k, v in target_settings.items()]])
    helper(f"mkdir -p /pgdata && cp -a /backup/{label} {PGDATA} && touch {PGDATA}/recovery.signal && "
           f"printf '%s\\n' \"{conf}\" >> {PGDATA}/postgresql.auto.conf && chown -R postgres:postgres /pgdata && "
           f"chmod 700 {PGDATA}",
           "uitho-pitr-backup:/backup", "uitho-pitr-restore-data:/pgdata")
    t0 = time.time()
    docker("run", "-d", "--name", RESTORE, "--network", NET, "-e", f"PGDATA={PGDATA}",
           "-v", "uitho-pitr-restore-data:/pgdata", "-v", "uitho-pitr-archive:/archive:ro", IMAGE)
    wait_ready(RESTORE, timeout=180)
    for _ in range(200):
        if sql(RESTORE, "select pg_is_in_recovery()") == "f":
            break
        time.sleep(0.2)
    return round(time.time() - t0, 2)


def replica_up(extra=()):
    """主から、ストリーミングで追いかけるレプリカ（uitho-pitr-replica）を作る。"""
    docker("rm", "-f", REPLICA, check=False)
    docker("volume", "rm", "uitho-pitr-replica-data", check=False)
    helper(f"mkdir -p /pgdata && pg_basebackup -h {PRIMARY} -U postgres -D {PGDATA} -R -X stream -c fast && "
           f"chown -R postgres:postgres /pgdata && chmod 700 {PGDATA}",
           "uitho-pitr-replica-data:/pgdata", network=True)
    docker("run", "-d", "--name", REPLICA, "--network", NET, "-e", f"PGDATA={PGDATA}",
           "-v", "uitho-pitr-replica-data:/pgdata", IMAGE, *extra)
    wait_ready(REPLICA)


def down():
    for c in (RESTORE, REPLICA, PRIMARY):
        docker("rm", "-f", c, check=False)
    for v in VOLUMES:
        docker("volume", "rm", v, check=False)
    docker("network", "rm", NET, check=False)


def status():
    for c in (PRIMARY, RESTORE, REPLICA):
        r = docker("inspect", "-f", "{{.State.Status}}", c, check=False)
        print(f"{c:22} {r.stdout.strip() if r.returncode == 0 else '—'}")
    if exists("container", PRIMARY):
        print(f"保管した WAL：{len(archived())} 本")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"up": up, "down": down, "status": status}.get(cmd, lambda: sys.exit(__doc__))()
    if cmd == "up":
        print(f"{PRIMARY} が動いています（データベース：{DB}）")
