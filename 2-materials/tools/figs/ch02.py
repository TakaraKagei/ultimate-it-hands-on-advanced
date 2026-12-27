"""02章の図を作る。 python 2-materials/tools/figs/ch02.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/02-os/img"
ANS = ROOT / "2-materials/answers/advanced/os"


# ---------------------------------------------------------------- 001 システムコール
def l001():
    info = json.loads((ANS / "A01-OS-001/experiment/syscall.json").read_text(encoding="utf-8"))

    # 1. ユーザー空間とカーネル（figlib）
    f = Fig(940, 400, "open() を呼ぶと、どこまで降りていくか")
    f.rect(20, 56, 900, 150, fill=C.TEAL_L, stroke=C.TEAL, rx=8)
    f.text(36, 80, "ユーザー空間（あなたのプログラム）", size=13, anchor="start", color=C.TEAL, weight="bold")
    f.rect(20, 236, 900, 120, fill=C.CORAL_L, stroke=C.CORAL, rx=8)
    f.text(36, 260, "カーネル（OS の中心）", size=13, anchor="start", color=C.CORAL, weight="bold")
    f.box(50, 100, 200, 80, "Python", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="open(\"r00001.json\")")
    f.box(330, 100, 200, 80, "C のライブラリ", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="libc の openat()")
    f.arrow(254, 140, 326, 140)
    f.box(330, 270, 200, 70, "システムコール", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="openat → 番号 3 を返す")
    f.box(610, 270, 280, 70, "ファイルシステム・キャッシュ", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="名前を探す・権限を確かめる")
    f.arrow(430, 184, 430, 266)
    f.arrow(534, 305, 606, 305)
    f.text(444, 222, "境目をまたぐ（ここで時間がかかる）", size=12, anchor="start", color=C.INK)
    f.note(600, 96, 300, 92, f"この教材の実験室（Linux の VM）で\n関数の呼び出し：{info['c_call_ns']:.2f} ナノ秒\nシステムコール1回：{info['c_syscall_ns']:.0f} ナノ秒\n（約{info['c_syscall_ns'] / info['c_call_ns']:.0f}倍）")
    f.text(30, 384, "strace は、この境目を通る呼び出しを、1つずつ記録する道具", size=12.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "sc-boundary.svg", "Pythonのopenが、Cのライブラリを通ってシステムコールになり、カーネルのファイルシステムまで降りていく図。システムコール1回は関数の呼び出しよりずっと遅い")

    # 2. ログを1行書く（figlib）
    seq = [("openat", "b.log を開く"), ("fstat", "大きさを調べる"), ("lseek", "最後へ移る"), ("lseek", "位置を確かめる"),
           ("lseek", "位置を確かめる"), ("write", "1行を書く"), ("close", "閉じる")]
    f = Fig(940, 330, "ログを「開いて・1行書いて・閉じる」と、7回のシステムコールになる")
    x = 24
    for i, (name, what) in enumerate(seq):
        f.box(x, 70, 118, 64, name, fill=C.MUSTARD_L if name == "write" else C.WHITE, stroke=C.GRAY_D, size=13.5, mono=True, sub=what)
        x += 128
    f.text(24, 166, "with open(\"b.log\", \"a\") as f: f.write(\"x\\n\") を strace で見た結果（Python 3.14・Linux）", size=12, anchor="start", color=C.GRAY_D)
    w = {r["mode"]: r for r in info["writes"]}
    f.text(24, 210, "10万行を書くと：", size=13.5, anchor="start", weight="bold")
    rows = [("1行ごとに開いて閉じる", w["reopen"]), ("開いたまま、1行ごとに flush", w["flush"]), ("開いたまま、ふつうに書く", w["buffered"])]
    y = 236
    for lab, r in rows:
        f.text(40, y, lab, size=13, anchor="start")
        f.text(360, y, f"システムコール {r['syscalls']:,} 回", size=13, anchor="start", mono=True)
        f.text(640, y, f"{r['time'] * 1000:.0f} ミリ秒", size=13, anchor="start", mono=True, color=C.CORAL if r is w["reopen"] else C.INK)
        y += 26
    f.save(OUT / "sc-append.svg", "ログを1行書くと、openat、fstat、lseekを3回、write、closeの7回のシステムコールになる図と、10万行を3つの書き方で書いたときの回数と時間")

    plt = mpl_setup()
    # 3. 1段ずつ直す（matplotlib）
    v = info["variants"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharey=True)
    names = [x["name"] for x in v][::-1]
    yy = list(range(len(v)))
    ax = axes[0]
    vals = [x["syscalls"] for x in v][::-1]
    ax.barh(yy, vals, color=C.TEAL, height=0.6)
    for y, val in zip(yy, vals):
        ax.text(val + 5000, y, f"{val:,}", va="center", fontsize=9)
    ax.set_yticks(yy, names, fontsize=9.5)
    ax.set_xlim(0, max(vals) * 1.3)
    ax.set_xlabel("システムコールの回数（strace -c）")
    ax.set_title(f"レシート {info['n']:,} 件の集計", loc="left", fontsize=10.5)
    ax = axes[1]
    vals = [x["time"] for x in v][::-1]
    ax.barh(yy, vals, color=C.CORAL, height=0.6)
    for y, val in zip(yy, vals):
        ax.text(val + 0.005, y, f"{val:.2f} 秒", va="center", fontsize=9)
    ax.set_xlim(0, max(vals) * 1.3)
    ax.set_xlabel("時間（strace なしで5回測った最短）")
    ax.set_title("最後の1段は、回数が同じなのに速くなった", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "sc-steps.svg")


# ---------------------------------------------------------------- 002 仮想メモリ
def l002():
    info = json.loads((ANS / "A01-OS-002/experiment/memory.json").read_text(encoding="utf-8"))
    b, o = info["basic"], info["oom"]

    # 1. 仮想アドレスと物理メモリ（figlib）
    f = Fig(940, 400, "仮想メモリ：借りた場所と、本当に使っている場所")
    f.text(40, 70, "プロセスから見える場所（仮想アドレス）", size=13, anchor="start", weight="bold", color=C.TEAL)
    f.text(600, 70, "本物のメモリ（物理メモリ）", size=13, anchor="start", weight="bold", color=C.CORAL)
    touched = {0, 1, 2, 5}
    for i in range(10):
        y = 86 + i * 26
        fill = C.TEAL_L if i in touched else C.WHITE
        f.rect(40, y, 200, 22, fill=fill, stroke=C.GRAY_D, rx=3)
        f.text(140, y + 15, f"ページ {i}" + ("（さわった）" if i in touched else ""), size=11)
    f.text(140, 86 + 10 * 26 + 18, "…（10GB 分つづく）", size=11, color=C.GRAY_D)
    f.box(300, 150, 200, 90, "ページテーブル", fill=C.MUSTARD_L, stroke=C.GRAY_D, size=14, sub="どのページが、どこにあるか")
    frames = {0: 1, 1: 4, 2: 0, 5: 3}
    for i in range(6):
        y = 100 + i * 34
        used = i in frames.values()
        f.rect(600, y, 180, 28, fill=C.CORAL_L if used else C.WHITE, stroke=C.GRAY_D, rx=3)
        f.text(690, y + 19, f"枠 {i}" + ("（使用中）" if used else ""), size=11)
    for pg, fr in frames.items():
        f.line(244, 97 + pg * 26, 296, 195, color=C.GRAY, sw=1)
        f.line(504, 195, 596, 114 + fr * 34, color=C.GRAY, sw=1)
    f.note(560, 316, 360, 66, f"10GB を借りても（VmSize）、\n本物のメモリ（VmRSS）は {b['map10g']['after']['VmRSS'] / 1024:.0f}MB のまま。\nさわったページだけに、枠が割り当てられる")
    f.save(OUT / "vm-map.svg", "プロセスが借りた仮想アドレスのページのうち、さわったページだけが、ページテーブルを通して物理メモリの枠に割り当てられる図")

    plt = mpl_setup()
    # 2. さわった量と RSS・フォールト
    c = b["curve"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.0))
    ax = axes[0]
    x = [r["touched_mb"] for r in c]
    ax.plot(x, [r["rss_kb"] / 1024 for r in c], "o-", color=C.CORAL, lw=2, label="VmRSS（本当に使っている量）")
    ax.plot(x, x, ":", color=C.GRAY_D, lw=1, label="さわった量")
    ax.set_xlabel("さわった量（MB）"); ax.set_ylabel("MB")
    ax.set_title(f"10GB を借りて（VmSize {c[0]['vsz_kb'] / 1024 ** 2:.1f}GB のまま）、少しずつさわる", loc="left", fontsize=10.5)
    ax.legend(fontsize=9, loc="upper left")
    ax = axes[1]
    ax.plot(x, [r["minflt"] for r in c], "s-", color=C.TEAL, lw=2)
    ax.set_xlabel("さわった量（MB）"); ax.set_ylabel("マイナーフォールトの回数")
    last = c[-1]
    ax.annotate(f"{last['minflt']:,} 回\n（4096バイトのページ1枚に1回）", (last["touched_mb"], last["minflt"]), (-150, -30), textcoords="offset points", fontsize=9,
                arrowprops=dict(arrowstyle="->", color=C.GRAY_D))
    ax.set_title(f"はじめてさわると1ページ約{b['first_ns']:.0f}ナノ秒、2回目は約{b['again_ns']:.0f}ナノ秒（C で測定）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "vm-touch.svg")

    # 3. 読み込み方ごとの、いちばん多いときのメモリ
    pk = b["peak_kb"]
    rows = [("1行ずつ読んで足す", pk["stream"]), ("数の列だけ array に", pk["array"]),
            ("全部をタプルのリストに", pk["tuples"]), ("全部を辞書のリストに（山田さん）", pk["dicts"])]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    yy = list(range(len(rows)))
    for y, (name, kb) in zip(yy, rows):
        mb = kb / 1024
        ax.barh(y, mb, color=C.CORAL if mb > 256 else C.TEAL, height=0.6)
        ax.text(mb + 5, y, f"{mb:.0f} MB", va="center", fontsize=9.5)
    ax.axvline(256, color=C.CORAL, ls="--", lw=1.2)
    ax.text(260, 1.5, "コンテナの上限 256MB", fontsize=9, color=C.CORAL)
    ax.axvline(b["csv_mb"], color=C.GRAY_D, ls=":", lw=1)
    ax.text(b["csv_mb"] + 3, 2.5, f"← ファイルの大きさ {b['csv_mb']:.0f}MB", fontsize=9, color=C.GRAY_D)
    ax.set_yticks(yy, [r[0] for r in rows], fontsize=9.5)
    ax.set_xlim(0, 520)
    ax.set_xlabel("いちばん多いときのメモリ（VmHWM、MB）")
    ax.set_title("同じ100万行のCSVでも、読み込み方でメモリが50倍変わる", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "vm-peak.svg")

    # 4. 2つの止まり方（figlib）
    f = Fig(940, 300, "メモリが足りないとき、Python はどう止まるか")
    f.rect(30, 70, 420, 150, fill=C.CORAL_L, stroke=C.CORAL, rx=8)
    f.text(240, 102, "コンテナの上限（cgroup）を超えた", size=14, weight="bold")
    f.text(240, 140, f"{o['grab']['last']}MB まで借りたところで、", size=12.5)
    f.text(240, 162, "OS が SIGKILL で止めた（終了コード 137）", size=12.5)
    f.text(240, 184, "MemoryError は出ない。メッセージもなし", size=12.5, color=C.CORAL)
    f.text(240, 206, f"memory.events の oom_kill が {o['grab']['oom_kill']} 増えた", size=12, color=C.GRAY_D)
    f.rect(490, 70, 420, 150, fill=C.TEAL_L, stroke=C.TEAL, rx=8)
    f.text(700, 102, "プロセスの上限（ulimit -v）を超えた", size=14, weight="bold")
    f.text(700, 140, "借りる時点で、OS が断った", size=12.5)
    f.text(700, 162, f"Python に MemoryError が出た（{o['grab_ulimit']['last'].split()[-1]}MB）", size=12.5)
    f.text(700, 184, "try / except で受け止められる", size=12.5, color=C.TEAL)
    f.note(24, 240, 890, 44, "コンテナの上限では、借りるときは断られず、さわってページが足りなくなった時点で、プロセスごと止められる。\nだから「MemoryError を受け止めたから安心」にはならない")
    f.save(OUT / "vm-oom.svg", "コンテナの上限を超えるとSIGKILLで止められてMemoryErrorが出ない場合と、ulimitの上限ではMemoryErrorが出る場合をくらべた図")


# ---------------------------------------------------------------- 003 ファイルと I/O
def l003():
    d = json.loads((ANS / "A01-OS-003/experiment/fileio.json").read_text(encoding="utf-8"))

    # 1. 書いたデータの通り道（figlib）
    f = Fig(940, 360, "write したデータは、どこにあるか")
    f.box(40, 80, 200, 70, "Python のバッファ", fill=C.TEAL_L, stroke=C.TEAL, size=14, sub="プロセスの中")
    f.box(370, 80, 200, 70, "ページキャッシュ", fill=C.MUSTARD_L, stroke=C.GRAY_D, size=14, sub="OS のメモリ（Dirty）")
    f.box(700, 80, 200, 70, "ディスク", fill=C.CORAL_L, stroke=C.CORAL, size=14, sub="電源が切れても残る")
    f.arrow(244, 115, 366, 115)
    f.text(305, 104, "flush()", size=12, mono=True)
    f.text(305, 135, "write の", size=10.5, color=C.GRAY_D)
    f.text(305, 148, "システムコール", size=10.5, color=C.GRAY_D)
    f.arrow(574, 115, 696, 115)
    f.text(635, 104, "fsync()", size=12, mono=True)
    f.text(635, 140, "（OS もあとで書く）", size=10.5, color=C.GRAY_D)
    f.rect(40, 190, 200, 44, fill=C.WHITE, stroke=C.CORAL, rx=6)
    f.text(140, 217, "プロセスが落ちると消える", size=12, color=C.CORAL)
    f.rect(370, 190, 200, 44, fill=C.WHITE, stroke=C.CORAL, rx=6)
    f.text(470, 217, "停電で消える", size=12, color=C.CORAL)
    f.rect(700, 190, 200, 44, fill=C.WHITE, stroke=C.TEAL, rx=6)
    f.text(800, 217, "残る", size=12, color=C.TEAL)
    w = d["write256"]
    f.note(40, 262, 860, 76, f"256MB を書いて flush しても、{w['write_s'] * 1000:.0f}ミリ秒で戻ってくる。そのとき OS の Dirty（まだディスクに書いていない量）は\n"
           f"{w['dirty_kb'][0] / 1024:.0f}MB から {w['dirty_kb'][1] / 1024:.0f}MB に増えた。fsync すると {w['dirty_kb'][2] / 1024:.0f}MB に戻った（fsync {w['fsync_s'] * 1000:.0f}ミリ秒）。\n"
           "write が戻っても、データはまだディスクにない")
    f.save(OUT / "fio-path.svg", "書いたデータが、Pythonのバッファ、OSのページキャッシュ、ディスクの順に進み、flushとfsyncでそれぞれ次へ進む図")

    plt = mpl_setup()
    # 2. fsync のコスト
    u = d["us_per_record"]
    rows = [("fsync なし", u["none"]), ("100件ごとに fsync", u["every100"]), ("10件ごとに fsync", u["every10"]),
            ("1件ごとに fdatasync", u["fdatasync"]), ("1件ごとに fsync", u["fsync"])]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    for y, (name, v) in enumerate(rows):
        ax.barh(y, v, color=C.CORAL if v > 100 else C.TEAL, height=0.6)
        ax.text(v * 1.15, y, f"{v:.1f} マイクロ秒" if v < 10 else f"{v:.0f} マイクロ秒", va="center", fontsize=9.5)
    ax.set_xscale("log")
    ax.set_xlim(0.1, 5000)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlabel("1件あたりの時間（マイクロ秒、目盛りは10倍ずつ）")
    ax.set_title(f"約70バイトの記録を2000件書く：1件ごとの fsync は、fsync なしの約{round(u['fsync'] / u['none'], -2):,.0f}倍", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "fio-cost.svg")

    # 3. 落としたときに壊れた回数
    c = d["crash"]
    names = [("書き直す（山田さん）", c["naive"]), ("入れかえて保存", c["atomic"]), ("1行ずつ足す", c["append"])]
    fig, ax = plt.subplots(figsize=(11, 3.0))
    for y, (name, r) in enumerate(names):
        ok = r["ok"]
        bad = r["broken"] + r["empty"]
        ax.barh(y, ok, color=C.TEAL, height=0.55)
        ax.barh(y, r["empty"], left=ok, color=C.MUSTARD, height=0.55)
        ax.barh(y, r["broken"], left=ok + r["empty"], color=C.CORAL, height=0.55)
        ax.text(41, y, f"読めた {ok}回・空 {r['empty']}回・壊れた {r['broken']}回", va="center", fontsize=9.5)
    ax.set_yticks(range(len(names)), [n[0] for n in names], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 70)
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.set_xlabel("保存を続けるプロセスを、ランダムな時間で SIGKILL した回数（40回ずつ）")
    ax.set_title("プロセスが落ちたあと、ファイルは読めたか", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "fio-crash.svg")

    # 4. 入れかえて保存の手順（figlib）
    f = Fig(940, 300, "入れかえて保存する（atomic write）の手順")
    steps = [("1", "一時ファイルに書く", ".orders.json.tmp"), ("2", "fsync", "一時ファイルの中身を\nディスクへ"),
             ("3", "os.replace", "名前を入れかえる\n（一瞬で切りかわる）"), ("4", "フォルダを fsync", "入れかえを\nディスクへ")]
    for i, (n, t, sub) in enumerate(steps):
        x = 30 + i * 228
        f.box(x, 80, 196, 110, t, fill=C.TEAL_L if i != 2 else C.MUSTARD_L, stroke=C.GRAY_D, size=14, sub=sub)
        f.circle(x + 18, 98, 13, fill=C.INK)
        f.text(x + 18, 103, n, size=12, color=C.WHITE, weight="bold")
        if i < 3:
            f.arrow(x + 198, 135, x + 226, 135)
    f.note(30, 214, 880, 66, "どこで落ちても、orders.json は「前の中身」か「新しい中身」のどちらか。書きかけの中身にはならない。\n一時ファイルは同じフォルダに作る（違うファイルシステムの間では、名前の入れかえができない）")
    f.save(OUT / "fio-atomic.svg", "一時ファイルに書き、fsyncし、os.replaceで名前を入れかえ、フォルダをfsyncする4つの手順の図")


# ---------------------------------------------------------------- 004 systemd
def l004():
    lab = json.loads((ANS / "A01-OS-004/experiment/lab.json").read_text(encoding="utf-8"))

    # 1. 部品の関係
    f = Fig(1000, 470, "タイマーがサービスを起こし、systemd が見張る")
    f.box(30, 90, 190, 110, "nightly.timer", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13,
          sub="OnCalendar=02:30\nPersistent=true\nRandomizedDelaySec")
    f.arrow(222, 145, 300, 145, label="起こす", label_size=10.5)
    f.rect(300, 60, 440, 300, fill=C.TEAL_L, stroke=C.TEAL, rx=10)
    f.text(316, 84, "nightly.service（Type=oneshot・User=batch）", size=12, anchor="start", weight="bold", color=C.TEAL)
    f.rect(320, 100, 400, 70, fill=C.WHITE, stroke=C.CORAL, rx=6)
    f.text(336, 122, "cgroup（使ってよい量）", size=11.5, anchor="start", weight="bold", color=C.CORAL)
    f.text(336, 146, "MemoryMax=200M・CPUQuota=50%・TimeoutStartSec", size=10.5, anchor="start", mono=True)
    f.rect(320, 180, 400, 90, fill=C.WHITE, stroke=C.CORAL, rx=6)
    f.text(336, 202, "サンドボックス（触ってよい場所）", size=11.5, anchor="start", weight="bold", color=C.CORAL)
    f.text(336, 226, "ProtectSystem=strict・PrivateTmp", size=10.5, anchor="start", mono=True)
    f.text(336, 248, "NoNewPrivileges・SystemCallFilter …", size=10.5, anchor="start", mono=True)
    f.rect(320, 280, 400, 64, fill=C.WHITE, stroke=C.GRAY_D, rx=6)
    f.text(336, 302, "python3 /work/jobs/nightly.py", size=10.5, anchor="start", mono=True)
    f.text(336, 326, "書けるのは StateDirectory（/var/lib/uitho）だけ", size=10.5, anchor="start")
    f.box(800, 70, 180, 70, "journal", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="出力と終わり方")
    f.arrow(742, 120, 798, 105)
    f.box(800, 170, 180, 70, "LoadCredential", fill=C.WHITE, stroke=C.GRAY_D, size=12, sub="秘密はファイルで渡す")
    f.arrow(798, 205, 742, 205)
    f.box(800, 280, 180, 70, "notify@.service", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="OnFailure= で知らせる")
    f.arrow(742, 315, 798, 315, label="失敗", label_size=10.5)
    f.note(30, 385, 940, 60, "cron は「時刻に起こす」だけ。systemd は、起こしたあとも、使う量・触る場所・失敗・逃した回を見張る。"
           "\n設定は、すべてユニットファイルに書く（読める・レビューできる）", size=11)
    f.save(OUT / "systemd-parts.svg", "タイマーがサービスを起こす。サービスは使ってよい量と触ってよい場所の中で動き、出力はjournalへ、失敗はnotifyへ知らせる")

    # 2. 実験の結果
    y_, m_ = lab["yamada"], lab["mine"]
    rows = [
        ("動かす利用者", f"root（{y_['ok']['user']}）", f"batch（{m_['ok']['user']}）", False),
        ("ふつうに動かす", f"再起動 {y_['ok']['restarts']} 回で止まる", "1 回で終わる", False),
        ("ほかの人がパスワードを見る", "見える", "見えない", False),
        ("失敗させる", "知らせなし", "知らせが届く", False),
        ("メモリを使いすぎる", f"{y_['hog']['memory_peak_mb']} MB まで使う", f"{m_['hog']['memory_peak_mb']} MB で止める", False),
        ("終わらない", "動き続ける", "5 秒で止める", False),
        ("/etc に書く", "書けてしまう", "書けない", False),
        ("2 日止まったあと", "逃した分は動かない", "1 回だけ取り戻す", False),
        ("systemd-analyze security", f"{y_['exposure'][0]} {y_['exposure'][1]}", f"{m_['exposure'][0]} {m_['exposure'][1]}", False),
    ]
    f = Fig(1000, 470, "同じ仕事を、山田さんの案と、守りを固めたユニットで動かした（実験室で測った結果）")
    f.text(360, 70, "山田さんの案", size=12.5, weight="bold", color=C.CORAL)
    f.text(760, 70, "守りを固めたユニット", size=12.5, weight="bold", color=C.TEAL)
    for i, (lab_, a, b, _) in enumerate(rows):
        y = 84 + i * 40
        f.text(200, y + 23, lab_, size=11.5, anchor="end")
        f.rect(215, y + 4, 290, 30, fill=C.CORAL_L, stroke=C.CORAL, rx=4)
        f.text(360, y + 24, a, size=11.5)
        f.rect(615, y + 4, 290, 30, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
        f.text(760, y + 24, b, size=11.5)
    f.save(OUT / "systemd-lab.svg", "山田さんの案はrootで動き、再起動をくり返し、パスワードが見え、メモリも/etcも制限がない。守りを固めたユニットは、それぞれを止め、失敗を知らせ、逃した回を1回取り戻す")

    # 3. Persistent= と RandomizedDelaySec=
    f = Fig(1000, 330, "パソコンが止まっていた夜の分はどうなる？（Persistent=）")
    X = lambda d: 90 + d * 200
    f.line(X(0), 120, X(4.2), 120, color=C.GRAY_D)
    for d, lab_ in enumerate(["12/24", "12/25", "12/26", "12/27", "12/28"]):
        f.line(X(d), 114, X(d), 126, color=C.GRAY_D)
        f.text(X(d), 106, lab_, size=10.5, color=C.GRAY_D)
    f.rect(X(0.3), 132, X(3.375) - X(0.3), 26, fill=C.GRAY, stroke=C.GRAY, rx=3)
    f.text((X(0.3) + X(3.375)) / 2, 150, "止まっていた", size=10.5, color=C.WHITE)
    for d in (1, 2, 3):
        f.circle(X(d + 0.104), 120, 6, fill=C.WHITE, stroke=C.CORAL)
    f.text(X(2.1), 184, "02:30 が 3 回来たが、動けなかった", size=10.5, color=C.CORAL)
    f.circle(X(0.104), 120, 6, fill=C.TEAL, stroke=C.TEAL)
    f.text(60, 232, "Persistent=true", size=11.5, anchor="start", weight="bold", color=C.TEAL)
    f.circle(X(3.45), 226, 7, fill=C.TEAL, stroke=C.TEAL)
    f.text(X(3.45) - 14, 222, "起きたら 1 回だけ取り戻す", size=10.5, anchor="end", color=C.TEAL)
    f.text(X(3.45) - 14, 240, "（RandomizedDelaySec の分だけずらす）", size=10, anchor="end", color=C.GRAY_D)
    f.circle(X(4.104), 226, 6, fill=C.TEAL, stroke=C.TEAL)
    f.text(60, 282, "Persistent なし", size=11.5, anchor="start", weight="bold", color=C.CORAL)
    f.circle(X(4.104), 276, 6, fill=C.CORAL, stroke=C.CORAL)
    f.text(X(4.104) - 12, 280, "次の 02:30 まで待つ（3 晩分が抜ける）", size=10.5, anchor="end", color=C.CORAL)
    f.save(OUT / "systemd-persistent.svg", "パソコンが3晩止まっていたとき、Persistent=trueなら起きたあと1回だけ取り戻す。Persistentがなければ次の2時半まで待ち、3晩分が抜ける")


# ---------------------------------------------------------------- 005 権限
def l005():
    sudo = json.loads((ANS / "A01-OS-005/experiment/sudo.json").read_text(encoding="utf-8"))

    # 1. 判定の順番
    f = Fig(1000, 480, "Linux は、上から順に 1 つだけ当てはめる（POSIX ACL の判定）")
    steps = [("持ち主か？", "user:: の許可で決まる", C.TEAL_L, C.TEAL),
             ("名前付きの利用者か？", "user:名前: と mask の両方にあれば許す", C.TEAL_L, C.TEAL),
             ("グループに当たるか？", "当たったどれか（mask つき）にあれば許す。\nなければ断る。other には進まない", C.CORAL_L, C.CORAL),
             ("どれでもない", "other:: の許可で決まる", C.MUSTARD_L, C.MUSTARD)]
    for i, (q, a, fill, stroke) in enumerate(steps):
        y = 60 + i * 102
        f.box(40, y, 250, 64, q, fill=fill, stroke=stroke, size=13)
        f.arrow(292, y + 32, 360, y + 32, label="はい", label_size=10)
        f.box(362, y, 330, 64, "", fill=C.WHITE, stroke=stroke)
        for j, part in enumerate(a.split("\n")):
            f.text(527, y + (36 if "\n" not in a else 28 + j * 18), part, size=11)
        if i < 3:
            f.arrow(165, y + 66, 165, y + 100)
            f.text(175, y + 88, "いいえ", size=10, anchor="start")
    f.note(730, 70, 240, 130, "例：menu.txt\nモード 604・グループ store\n田中さん（store）→ グループに\n当たり、許可 0 → 読めない\n黒田さん → other で読める", size=10.5)
    f.note(730, 230, 240, 110, "mask は、名前付きの利用者と\nグループの許可の上限。\nrw- を付けても mask が r-- なら\n読むだけ", size=10.5)
    f.save(OUT / "perms-order.svg", "持ち主、名前付きの利用者、グループ、otherの順に1つだけ当てはめる。グループに当たって許可がなければ、otherには進まず断る")

    # 2. 新しいファイル
    f = Fig(1000, 380, "鈴木さんが共有フォルダに a.csv を作ると、どうなる？（本物の Linux で確かめた）")
    cols = [("ふつうの 770", "umask 022", "グループ suzuki", "rw-r--r--", "山田さんは書けない", C.CORAL),
            ("setgid（2770）", "umask 002", "グループ data", "rw-rw-r--", "データの係が書ける", C.TEAL),
            ("既定の ACL", "umask 077", "グループ data", "rw-rwx---\n田中さん r-x・mask rw-", "umask は使われず、\n田中さんは読むだけ", C.TEAL)]
    for i, (t, um, g, mode, res, col) in enumerate(cols):
        x = 40 + i * 320
        f.rect(x, 60, 290, 280, fill=C.WHITE, stroke=col, rx=8)
        f.text(x + 145, 88, t, size=13.5, weight="bold", color=col)
        f.text(x + 145, 118, um, size=11, color=C.GRAY_D)
        f.text(x + 145, 160, g, size=12.5)
        for j, part in enumerate(mode.split("\n")):
            f.text(x + 145, 196 + j * 22, part, size=12, mono=True)
        for j, part in enumerate(res.split("\n")):
            f.text(x + 145, 270 + j * 20, part, size=11.5, color=col)
    f.save(OUT / "perms-create.svg", "ふつうのフォルダではグループが作った人のものになり、setgidならフォルダのグループを引きつぐ。既定のACLがあるとumaskは使われず、田中さんの許可も付く")

    # 3. sudo の判定
    rows_y, rows_m = sudo["yamada"], sudo["mine"]
    f = Fig(1000, 560, "sudo の決まりで、何が root でできるか（本物の sudo -l -U で確かめた）")
    f.text(640, 62, "山田さんの案", size=12, weight="bold", color=C.CORAL)
    f.text(830, 62, "役割ごとの決まり", size=12, weight="bold", color=C.TEAL)
    for i, (a, b) in enumerate(zip(rows_y, rows_m)):
        y = 76 + i * 34
        f.text(40, y + 20, f"{a['user']}：", size=10.5, anchor="start", color=C.GRAY_D)
        f.text(100, y + 20, a["command"].replace("/usr/bin/", "").replace("/usr/local/sbin/", ""), size=10.5, anchor="start", mono=True)
        for x, r, col in ((640, a["real"], C.CORAL), (830, b["real"], C.TEAL)):
            f.rect(x - 70, y + 4, 140, 24, fill=(C.CORAL_L if r else C.WHITE) if col == C.CORAL else (C.TEAL_L if r else C.WHITE),
                   stroke=col, rx=4)
            f.text(x, y + 21, "できる" if r else "できない", size=10.5)
    f.text(40, 500, "山田さんの案では、データの係が sudo find … -exec id -u で root（0）になれた。* は空白にも合うので、", size=10.5, anchor="start", color=C.GRAY_D)
    f.text(40, 520, "systemctl restart nightly.service ssh.service も、less /var/log/../../etc/shadow も許されてしまう", size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "perms-sudo.svg", "山田さんの案では、別のサービスの再起動やshadowの閲覧やbashまで許される。役割ごとの決まりでは、決めた1つの命令だけが許される")


# ---------------------------------------------------------------- 006 シェルから Python へ
def l006():
    b = json.loads((ANS / "A01-OS-006/experiment/bench.json").read_text(encoding="utf-8"))
    A = b["A"]

    # 1. エラーの数
    f = Fig(1000, 400, "同じ「エラーの数」なのに、調べ方で答えが変わった（42 万行）")
    rows = [("grep '\"level\":\"error\"'", A["grep"], C.CORAL, "空白の入った書き方の行を数えていない"),
            ("jq（そのまま）", A["jq_strict"], C.CORAL, "途中で切れた行で止まった"),
            ("jq -R 'fromjson? | …'", A["jq_robust"], C.TEAL, "壊れた行を飛ばして読む"),
            ("Python（logq）", A["python"], C.TEAL, f"読めない行 {A['bad']} 行を数えて報告")]
    for i, (lab, v, col, note) in enumerate(rows):
        y = 70 + i * 70
        f.text(250, y + 24, lab, size=11.5, anchor="end", mono=True)
        w = max(3, v / 10000 * 430)
        f.rect(262, y + 6, w, 28, fill=col, stroke=col, rx=3)
        f.text(270 + w, y + 25, f"{v:,} 件", size=11.5, anchor="start")
        f.text(262, y + 54, note, size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "shpy-count.svg", "grepは5083件、そのままのjqは途中で止まり、壊れた行を飛ばすjqとPythonは9562件で一致した")

    # 2. ファイル名の空白
    f = Fig(1000, 330, "for f in $(ls) は、名前を空白で切ってしまう")
    f.text(40, 70, "ファイルの名前", size=12, anchor="start", weight="bold")
    f.rect(180, 50, 250, 32, fill=C.WHITE, stroke=C.GRAY_D, rx=4)
    f.text(305, 72, "store 41 (old).jsonl", size=12, mono=True)
    f.text(40, 140, "$(ls) の結果", size=12, anchor="start", weight="bold")
    for i, part in enumerate(["store", "41", "(old).jsonl"]):
        x = 180 + i * 140
        f.rect(x, 120, 120, 32, fill=C.CORAL_L, stroke=C.CORAL, rx=4)
        f.text(x + 60, 142, part, size=12, mono=True)
    f.text(620, 142, "→ 3 つの別のファイルとして扱われ、「No such file」", size=11, anchor="start", color=C.CORAL)
    f.text(40, 210, "-print0 と -0", size=12, anchor="start", weight="bold")
    f.rect(180, 190, 300, 32, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
    f.text(330, 212, "store 41 (old).jsonl\\0", size=12, mono=True)
    f.text(500, 212, "→ 区切りは NUL（名前に入らない文字）だけ", size=11, anchor="start", color=C.TEAL)
    f.note(40, 250, 920, 50, f"実験：for f in $(ls) も、-0 なしの xargs も「No such file」が {b['D']['ls_loop_errors']} 回。"
           f"find -print0 | xargs -0 は 42 万行を正しく数えた", size=11)
    f.save(OUT / "shpy-names.svg", "空白とかっこのある名前は、ls の結果では3つに切れる。find -print0 と xargs -0 は NUL で区切るので切れない")

    # 3. 移す判断
    C_ = b["C"]
    f = Fig(1000, 400, "どこでシェルから Python に移すか（このログで測った）")
    head = ["調べること", "シェル", "Python", "向く方"]
    rows = [("1 つの条件で数える", f"jq -R：{A['sec']['jq_robust']:.2f} 秒", f"読む {A['sec']['python_read']:.2f} 秒", "どちらでも"),
            ("上から 3 つ", "jq・sort・uniq で 1 行", "top_n で 1 行", "どちらでも"),
            ("道ごとの 95%", f"jq・sort・awk：{C_['sec']['shell']:.2f} 秒", f"計算 {C_['sec']['python']:.2f} 秒", "Python"),
            ("壊れた行を数えて報告", "数えにくい", "bad を返す", "Python"),
            ("ファイルを同時に", f"xargs -0 -P 2：{b['E']['xargs_P2']} 秒", f"スレッド 2：{b['E']['python_threads_2']} 秒", "どちらでも")]
    xs = [40, 300, 560, 800]
    for j, h in enumerate(head):
        f.text(xs[j], 70, h, size=12, anchor="start", weight="bold")
    for i, row in enumerate(rows):
        y = 84 + i * 52
        f.rect(30, y, 940, 44, fill=C.WHITE if i % 2 else C.BOARD, stroke=C.GRAY, rx=4)
        for j, cell in enumerate(row):
            col = C.TEAL if (j == 3 and cell == "Python") else C.INK
            f.text(xs[j], y + 28, cell, size=11, anchor="start", color=col, weight="bold" if j == 3 else "normal")
    f.text(40, 372, f"実験室の CPU は {b['cpus']} 個。同時に動かしても 2 倍ほどで止まった", size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "shpy-decide.svg", "1つの条件で数えるのはどちらでもよい。百分位や壊れた行の報告はPythonが向く。ファイルを同時に動かすのは、どちらも2倍ほど速くなった")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
