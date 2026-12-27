"""A01-AIDEV-005-H1 模範解答：調べものを分けて、並べて動かし、短い報告だけを受け取る。"""

from concurrent.futures import ThreadPoolExecutor, wait


def plan(files, sizes, n):
    """ファイルを n 個の仕事に分ける。大きい順に、いちばん軽い仕事へ足す。空の仕事は作らない。"""
    if n < 1:
        raise ValueError("n は 1 以上にしてください")
    n = min(n, len(files))
    groups = [{"id": f"t{i + 1}", "files": [], "size": 0} for i in range(n)]
    for f in sorted(files, key=lambda f: (-sizes[f], f)):
        g = min(groups, key=lambda g: (g["size"], g["id"]))
        g["files"].append(f)
        g["size"] += sizes[f]
    for g in groups:
        g["files"].sort()
    return groups


def run_all(tasks, factory, max_workers=4, timeout=60):
    """仕事を並べて動かす。結果は仕事の順。失敗や時間切れは {"id", "error"} にして、ほかは止めない。"""
    out = [None] * len(tasks)
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {ex.submit(factory(i).run, t): i for i, t in enumerate(tasks)}
        done, pending = wait(futs, timeout=timeout)
        for fu, i in futs.items():
            tid = tasks[i]["id"]
            if fu in pending:
                fu.cancel()
                out[i] = {"id": tid, "error": f"{timeout} 秒で終わりませんでした"}
            elif fu.exception() is not None:
                out[i] = {"id": tid, "error": f"{type(fu.exception()).__name__}: {fu.exception()}"}
            else:
                out[i] = fu.result()
    return out


def brief(result, limit=600):
    """係の結果を、会話に戻す短い文にする。主張は「file:line 時刻 本文」。limit 文字を超えない。"""
    if "error" in result:
        return f"[{result['id']}] 失敗：{result['error']}"[:limit]
    head = f"[{result['id']}] 主張 {len(result['claims'])} 件"
    lines = [head]
    for c in sorted(result["claims"], key=lambda c: c["time"]):
        line = f"{c['file']}:{c['line']} {c['time'][11:]} {c['level']} {c['text']}"
        if len("\n".join(lines + [line])) > limit - 12:
            lines.append(f"…ほか {len(result['claims']) - (len(lines) - 1)} 件")
            break
        lines.append(line)
    return "\n".join(lines)[:limit]


def accounting(results, briefs):
    """会話に積もる文字数（報告の合計）と、係が読んだ文字数の合計。"""
    return {"main_chars": sum(len(b) for b in briefs),
            "worker_chars": sum(r.get("read_chars", 0) for r in results),
            "failed": [r["id"] for r in results if "error" in r]}
