"""07-07 の実験：注文を入れ続けている途中で、where を忘れた delete で全部消してしまう。そのあと、消す直前に戻す。

    python 07-db/07-pitr/tools/lab.py up
    python 07-db/07-pitr/tools/accident.py          # 1〜2分

1. 注文の表を作り、ベースバックアップを取る
2. 注文を入れ続ける → 事故（delete from orders） → そのあとも注文が入る
3. 保管した WAL を pg_waldump で読み、out/waldump.txt に書く（H1 で読む）
4. 3つの目標（時刻・トランザクション番号・最後まで）で、別のコンテナに復元して比べる
5. 消えた注文だけを、復元したコンテナから主に戻す
結果は画面と out/accident.json に出す。
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402

P = lab.PRIMARY


def orders(n_batches, per=20, pause=0.05):
    for _ in range(n_batches):
        lab.sql(P, f"insert into orders (store_id, total) select 1 + (random() * 9)::int, 100 + (random() * 900)::int"
                   f" from generate_series(1, {per})")
        time.sleep(pause)


def count(name):
    return int(lab.sql(name, "select count(*) from orders"))


def main():
    lab.up()
    res = {}
    lab.sql(P, "drop table if exists events; drop table if exists orders; create table orders (id bigserial primary key, store_id int not null,"
               " total int not null, created_at timestamptz not null default clock_timestamp())")
    orders(30)                                                   # 600 件
    res["base_backup_mb"] = lab.base_backup()
    res["rows_at_backup"] = count(P)
    orders(30)                                                   # さらに 600 件（ここまで 1200 件）
    res["rows_before_accident"] = count(P)
    res["time_before_accident"] = lab.sql(P, "select clock_timestamp()")   # 店長が覚えていた「このころ」
    orders(5)                                                    # そのあとも 100 件入っていた
    res["rows_just_before_accident"] = count(P)
    out = lab.sql(P, "begin; select pg_current_xact_id(); delete from orders; select clock_timestamp(); commit;")
    xid, at = out.splitlines()
    res["accident_xid"], res["accident_time"] = xid, at
    time.sleep(1.0)
    orders(10)                                                   # 事故のあとも 200 件
    res["rows_after_accident"] = count(P)
    lab.sql(P, "select pg_switch_wal()")
    time.sleep(2.0)
    wal = lab.archived()
    res["archived_wal_files"] = len(wal)

    # pg_waldump（ベースバックアップのあとの WAL）
    start = lab.sh(P, "grep -a 'START WAL LOCATION' /backup/base/backup_label | sed 's/.*file \\(.*\\))/\\1/'").strip()
    files = [f for f in wal if f >= start]
    dump = lab.sh(P, " ; ".join(f"/usr/lib/postgresql/18/bin/pg_waldump /archive/{f} 2>/dev/null" for f in files) + " ; true")
    keep = [ln for ln in dump.splitlines() if ln.startswith(("rmgr: Heap ", "rmgr: Transaction "))]
    (HERE.parent / "out").mkdir(exist_ok=True)
    (HERE.parent / "out" / "waldump.txt").write_text("\n".join(keep) + "\n")
    res["waldump_lines"] = len(keep)

    # 3つの目標で復元
    res["restore"] = {}
    for label, target in [("time", {"recovery_target_time": res["time_before_accident"]}),
                          ("xid", {"recovery_target_xid": xid, "recovery_target_inclusive": "false"}),
                          ("end", {})]:
        sec = lab.restore(target)
        res["restore"][label] = {"target": target, "sec": sec, "rows": count(lab.RESTORE)}
        print(f"復元（{label}）：{res['restore'][label]}")

    # xid で戻したコンテナから、消えた注文を主に戻す
    lab.restore({"recovery_target_xid": xid, "recovery_target_inclusive": "false"})
    data = lab.docker("exec", lab.RESTORE, "psql", "-U", "postgres", "-d", lab.DB, "-Atc",
                      "copy (select id, store_id, total, created_at from orders) to stdout").stdout
    lab.sql(P, "create temp table back (like orders); copy back from stdin;\n" + data + "\\.\n"
               "insert into orders select * from back on conflict (id) do nothing;")
    res["rows_after_merge"] = count(P)
    lab.docker("rm", "-f", lab.RESTORE, check=False)
    (HERE.parent / "out" / "accident.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "restore"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
