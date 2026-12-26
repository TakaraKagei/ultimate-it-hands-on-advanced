"""10-02 の実験：CI の時間を、コンテナで本当に測る。

1. テスト 24 ファイルを 1 つのコンテナで順に動かす（ファイルごとの時間も測る）
2. 4 つのコンテナに分けて同時に動かす：名前の順に 6 個ずつ ／ 1. の時間を使って、長いものから空いている所へ
3. 依存を入れる手順を、キャッシュなし・キャッシュありで動かす

    python 10-devops/02-workflow/tools/ci_lab.py

使うのは手元の python:3.14-slim だけ。ネットワークもポートも使わない。名前は uitho-ci- で始まり、最後に消す。
"""

import json
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PROJ = L / "project"
PY = "python:3.14-slim"


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-500:])
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-ci-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)


def run_tests(name, files):
    t = time.perf_counter()
    out = sh("docker", "run", "--rm", "--name", f"uitho-ci-{name}", "--network", "none", "-v", f"{PROJ}:/w:ro",
             "-v", f"{L / 'tools'}:/tools:ro", "-w", "/w", PY, "python", "/tools/run_tests.py", *[f"tests/{f}" for f in files])
    return {"wall": round(time.perf_counter() - t, 2), "files": json.loads(out)}


def parallel(shards):
    with ThreadPoolExecutor(len(shards)) as ex:
        t = time.perf_counter()
        res = list(ex.map(lambda a: run_tests(*a), [(f"s{i}", s) for i, s in enumerate(shards)]))
        return {"wall": round(time.perf_counter() - t, 2), "shards": res}


def main():
    cleanup()
    files = sorted(p.name for p in (PROJ / "tests").glob("test_*.py"))
    res = {}
    cache = L / "out" / "cache"
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True)
    try:
        res["serial"] = run_tests("serial", files)
        k = len(files) // 4
        naive = [files[i * k:(i + 1) * k] for i in range(4)]
        res["naive4"] = parallel(naive)
        timing = {f: v["seconds"] for f, v in res["serial"]["files"].items()}
        lpt = [[] for _ in range(4)]
        load = [0.0] * 4
        for f in sorted(files, key=lambda f: (-timing[f], f)):
            i = load.index(min(load))
            lpt[i].append(f)
            load[i] += timing[f]
        res["lpt4"] = parallel(lpt)
        for run in ("miss", "hit"):
            t = time.perf_counter()
            out = sh("docker", "run", "--rm", "--name", f"uitho-ci-build-{run}", "--network", "none",
                     "-v", f"{PROJ}:/w:ro", "-v", f"{L / 'tools'}:/tools:ro", "-v", f"{cache}:/cache", PY,
                     "python", "/tools/fake_build.py", "/w/requirements.lock", "/cache")
            res[f"build_{run}"] = dict(json.loads(out), wall=round(time.perf_counter() - t, 2))
    finally:
        cleanup()
        shutil.rmtree(L / "out", ignore_errors=True)
    (L / "fixtures").mkdir(exist_ok=True)
    (L / "fixtures" / "ci_measured.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print("順に：", res["serial"]["wall"], "秒")
    print("名前の順に 4 つ：", res["naive4"]["wall"], "秒", [s["wall"] for s in res["naive4"]["shards"]])
    print("長い順に 4 つ：", res["lpt4"]["wall"], "秒", [s["wall"] for s in res["lpt4"]["shards"]])
    print("依存：キャッシュなし", res["build_miss"]["wall"], "秒 ／ あり", res["build_hit"]["wall"], "秒")


if __name__ == "__main__":
    main()
