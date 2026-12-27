"""同じ調べものを、シェルの道具と、自分の logq.py・runner.py で行い、答えと時間を比べる。

    docker run --rm -v "$PWD/02-os/06-shell-python:/work" uitho-lab python3 /work/tools/bench.py

先に（パソコンの側か実験室で）python 02-os/06-shell-python/tools/make_logs.py でログを作っておく。
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import logq  # noqa: E402
import runner  # noqa: E402

os.chdir(L)
LOGS = L / "out" / "logs"


def bash(cmd):
    t = time.perf_counter()
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True)
    return time.perf_counter() - t, r


def timed(fn, *a):
    t = time.perf_counter()
    v = fn(*a)
    return time.perf_counter() - t, v


P95_SHELL = r"""jq -R -r 'fromjson? | "\(.path) \(.ms)"' out/logs/*.jsonl | sort -k1,1 -k2,2g | awk '
  {v[$1]=v[$1] " " $2; n[$1]++}
  END {for (k in n) {split(substr(v[k],2), a, " "); r=int(0.95*n[k]); if (r < 0.95*n[k]) r++; print k, a[r]}}' | sort"""

if __name__ == "__main__":
    files = runner.find_files(LOGS)
    out = {"files": len(files), "cpus": os.cpu_count()}
    print(f"ログ：{len(files)} ファイル、CPU {os.cpu_count()} 個")

    print("\n■ A. エラーの数")
    t, r = bash("cat out/logs/*.jsonl | grep '\"level\":\"error\"' | wc -l")
    a_grep = int(r.stdout.strip())
    t2, r2 = bash("jq -r 'select(.level==\"error\") | .store' out/logs/*.jsonl | wc -l")
    jq_err = (r2.stderr.strip().splitlines() or [""])[0][:90]
    t3, r3 = bash("jq -R -r 'fromjson? | select(.level==\"error\") | .store' out/logs/*.jsonl | wc -l")
    t4, (recs, bad) = timed(logq.read_records, files)
    t5, cnt = timed(logq.count_by, recs, "store", lambda x: x["level"] == "error")
    a_py = sum(cnt.values())
    print(f"  grep '\"level\":\"error\"'      ：{a_grep:,} 件（{t:.2f} 秒）")
    print(f"  jq（そのまま）               ：{int(r2.stdout.strip() or 0):,} 件で止まった（{t2:.2f} 秒）　{jq_err}")
    print(f"  jq -R 'fromjson? | …'        ：{int(r3.stdout.strip()):,} 件（{t3:.2f} 秒）")
    print(f"  Python（logq）               ：{a_py:,} 件（読む {t4:.2f} 秒＋数える {t5:.2f} 秒）、読めない行 {bad} 行")
    out["A"] = {"grep": a_grep, "jq_strict": int(r2.stdout.strip() or 0), "jq_strict_error": jq_err,
                "jq_robust": int(r3.stdout.strip()), "python": a_py, "bad": bad,
                "sec": {"grep": t, "jq_strict": t2, "jq_robust": t3, "python_read": t4, "python_count": t5}}

    print("\n■ B. エラーの多い店（上から 3 つ）")
    t, r = bash("jq -R -r 'fromjson? | select(.level==\"error\") | .store' out/logs/*.jsonl | sort | uniq -c | sort -k1,1rn -k2,2n | head -3")
    top_py = logq.top_n(cnt, 3)
    print("  シェル ：" + "、".join(f"店 {x.split()[1]} は {x.split()[0]} 件" for x in r.stdout.strip().splitlines()))
    print("  Python ：" + "、".join(f"店 {k} は {v} 件" for k, v in top_py))
    out["B"] = {"shell": r.stdout.strip().splitlines(), "python": top_py}

    print("\n■ C. 道ごとの 95% の応答時間（ミリ秒）")
    t, r = bash(P95_SHELL)
    shell_p95 = {line.split()[0]: float(line.split()[1]) for line in r.stdout.strip().splitlines()}
    tp, py_p95 = timed(logq.percentile_by, recs, "path", "ms", 95)
    same = shell_p95 == py_p95
    for k in py_p95:
        print(f"  {k:<12} シェル {shell_p95.get(k)}　Python {py_p95[k]}")
    print(f"  答えは{'一致' if same else '不一致'}。シェル（jq・sort・awk をつなぐ）は {t:.2f} 秒。"
          f"Python は、読んだあとの計算が {tp:.2f} 秒（読むのに A の {t4:.2f} 秒）")
    out["C"] = {"shell": shell_p95, "python": py_p95, "same": same, "sec": {"shell": t, "python": tp}}

    print("\n■ D. 空白の入ったファイル名")
    t, r = bash("for f in $(ls out/logs); do wc -l out/logs/$f; done 2>&1 | grep -c 'No such file'")
    t2, r2 = bash("find out/logs -name '*.jsonl' -print0 | xargs -0 wc -l | tail -1")
    t3, r3 = bash("find out/logs -name '*.jsonl' | xargs grep -c error 2>&1 | grep -c 'No such file'")
    print(f"  for f in $(ls …)          ：「No such file」が {r.stdout.strip()} 回（名前が空白で切れた）")
    print(f"  find … | xargs（-0 なし）   ：「No such file」が {r3.stdout.strip()} 回")
    print(f"  find -print0 | xargs -0   ：{r2.stdout.strip()}")
    out["D"] = {"ls_loop_errors": int(r.stdout.strip()), "xargs_no_null_errors": int(r3.stdout.strip()),
                "xargs0": r2.stdout.strip()}

    print("\n■ E. ファイルごとに同時に動かす（jq で、店ごとのエラーを数える）")
    E = {}
    for p in (1, 2, 4):
        t, r = bash(f"find out/logs -name '*.jsonl' -print0 | xargs -0 -P {p} -n 1 jq -R -r 'fromjson? | select(.level==\"error\") | .store' | wc -l")
        E[f"xargs_P{p}"] = round(t, 2)
    for w in (1, 2, 4):
        t, res = timed(runner.parallel_map, lambda f: len(runner.jq_lines('select(.level=="error") | .store', [f])), files, w)
        E[f"python_threads_{w}"] = round(t, 2)
        assert sum(res) == a_py
    print("  " + "、".join(f"{k} {v} 秒" for k, v in E.items()))
    out["E"] = E
    (L / "out" / "bench.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
