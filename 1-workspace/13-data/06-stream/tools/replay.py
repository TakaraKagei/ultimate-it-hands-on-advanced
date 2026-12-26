"""注文のストリームを、届いた順に流しなおし、自分の windows.py・stream.py で集計する。

    python 13-data/06-stream/tools/replay.py                    # 待ち時間を変えて比べる
    python 13-data/06-stream/tools/replay.py --watch 30 900     # 待ち 30 秒・遅れ 900 秒で、出した結果を順に表示
"""

import argparse
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import stream as S   # noqa: E402
import windows as W  # noqa: E402


def mmss(t):
    t = int(t)
    return f"12:{t // 60:02d}:{t % 60:02d}" if t < 3600 else f"13:{(t - 3600) // 60:02d}:{t % 60:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", nargs=2, type=int, metavar=("DELAY", "LATENESS"))
    a = ap.parse_args()
    ev = W.load(L / "fixtures" / "orders_stream.jsonl")
    truth = W.batch_totals(ev, 60)
    print(f"届いた知らせ {len(ev):,} 通。重複を除くと注文 {sum(c for c, _ in truth.values()):,} 件")

    if a.watch:
        p = S.run(ev, 60, *a.watch)
        for now, w, c, s, kind in p.emitted:
            if 1140 <= w < 2220:
                mark = "  ← 出し直し" if kind == "update" else ""
                print(f"  {mmss(now)} に出した：{mmss(w)} の 1 分 {c:4d} 件 {s:>9,} 円（{kind}）{mark}")
        return

    proc = W.batch_totals(ev, 60, "arrival_time")
    print("\n届いた時刻で数えると（12:19〜12:36、注文した時刻での正しい件数と比べる）：")
    for w in range(1140, 2220, 60):
        c, t = proc.get(w, (0, 0))[0], truth[w][0]
        print(f"  {mmss(w)}  正しい {t:4d}  届いた時刻で {c:4d}  {c - t:+d}")

    print("\nウォーターマークの待ち時間と、遅れの受けつけを変えると（1 分の窓、60 個）：")
    print("   待ち  遅れ  捨てた注文  正しい窓  結果までの平均  出し直し  持っていた窓の最大")
    for d, lt in ((0, 0), (10, 0), (30, 0), (120, 0), (900, 0), (30, 900)):
        p = S.run(ev, 60, d, lt)
        ok, n, _ = S.accuracy(p.results(), truth)
        print(f"  {d:4d}秒 {lt:4d}秒  {len(p.late):6d} 件  {ok:3d}/{n}  {S.first_emit_delay(p, 60):9.1f} 秒  "
              f"{sum(1 for x in p.emitted if x[4] == 'update'):6d} 回  {p.max_state:4d}")
    a17 = [e["arrival_time"] for e in W.dedup(ev) if e["store"] == 17]
    print("\n店 17 の知らせが届いた時刻を、300 秒あいたところで切ると：", [(mmss(s), mmss(t)) for s, t in W.sessions(a17, 300)])


if __name__ == "__main__":
    main()
