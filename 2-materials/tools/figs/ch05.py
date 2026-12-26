"""05章の図を作る。 python 2-materials/tools/figs/ch05.py [レッスン番号...]"""

import json
import shutil
import sys
import tempfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/05-git/img"
ANS = ROOT / "2-materials/answers/advanced/git"
WS = ROOT / "1-workspace/05-git"


# ---------------------------------------------------------------- 001 Gitの中身
def l001():
    d = json.loads((ANS / "A01-GIT-001/experiment/git.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(ANS / "A01-GIT-001"))
    import minigit as m

    tmp = Path(tempfile.mkdtemp())
    repo = tmp / "r"
    shutil.copytree(WS / "01-internals/sample", repo)
    m.init(repo)
    tree = m.write_tree(repo, repo)
    com = m.commit(repo, tree, [], "最初のメニュー")
    ents = {n: (md, k, s) for md, k, s, n in m.ls_tree(repo, tree)}
    src = {n: (md, k, s) for md, k, s, n in m.ls_tree(repo, ents["src"][2])}

    # 1. オブジェクトのつながり（figlib）
    f = Fig(980, 470, "コミットの中身：参照 → コミット → ツリー → ブロブ（IDは中身のハッシュ）")
    f.box(30, 70, 170, 50, "refs/heads/main", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12, mono=True, sub="中身は ID だけ")
    f.box(250, 60, 230, 120, "", fill=C.CORAL_L, stroke=C.CORAL)
    f.text(365, 82, f"commit {com[:7]}", size=12.5, mono=True, weight="bold")
    for i, t in enumerate([f"tree {tree[:7]}", "author … 1798178400 +0900", "committer …", "", "最初のメニュー"]):
        f.text(262, 104 + i * 15, t, size=10, anchor="start", mono=True, color=C.GRAY_D)
    f.arrow(200, 95, 250, 95)
    f.box(540, 60, 200, 130, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(640, 82, f"tree {tree[:7]}", size=12.5, mono=True, weight="bold")
    for i, n in enumerate(["docs/", "menu.txt", "notes/", "run.sh", "src/"]):
        key = n.rstrip("/")
        f.text(552, 104 + i * 17, f"{ents[key][0]:>6} {n}", size=10, anchor="start", mono=True, color=C.GRAY_D)
    f.arrow(480, 110, 540, 110)
    blob_menu = ents["menu.txt"][2]
    f.box(800, 60, 160, 50, f"blob {blob_menu[:7]}", fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True, sub="coffee,450 …")
    f.box(800, 140, 160, 50, f"blob {ents['run.sh'][2][:7]}", fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True, sub="#!/bin/sh …（100755）")
    f.arrow(740, 120, 800, 88, color=C.TEAL)
    f.arrow(740, 155, 800, 165, color=C.TEAL)
    f.box(540, 260, 200, 100, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(640, 282, f"tree {ents['src'][2][:7]}（src）", size=11.5, mono=True, weight="bold")
    for i, n in enumerate(["app.py", "menu-copy.txt", "util.py"]):
        f.text(552, 304 + i * 17, f"100644 {n}", size=10, anchor="start", mono=True, color=C.GRAY_D)
    f.arrow(640, 190, 640, 260, color=C.TEAL)
    f.arrow(740, 320, 870, 110, color=C.CORAL, dash="5 4")
    f.text(880, 270, "中身が同じなら", size=11, color=C.CORAL)
    f.text(880, 286, "同じブロブ（1つだけ）", size=11, color=C.CORAL)
    f.note(30, 230, 460, 115, f"オブジェクトのファイル = zlib（「種類 大きさ\\0」＋中身）\n"
                              f"置き場所 = .git/objects/ID の先頭2文字/残り38文字\n"
                              f"ID = SHA-1（同じ形で SHA-256 も選べる）\n\n"
                              f"ファイル {d['match']['files']} 個 → オブジェクト {d['match']['objects']} 個\n"
                              f"（ブロブ6・ツリー4・コミット1）", size=11.5)
    f.text(490, 440, "自作の minigit で書いた ID は、本物の git write-tree / commit-tree と一致した", size=11.5, color=C.TEAL)
    f.save(OUT / "git-objects.svg", "ブランチの参照がコミットをさし、コミットがツリーを、ツリーがブロブと下のツリーをさす様子と、中身が同じ2つのファイルが1つのブロブを共有する様子を表した図")

    # 2. 1文字変えると（figlib）
    repo2 = tmp / "r2"
    shutil.copytree(repo, repo2, ignore=shutil.ignore_patterns(".git"))
    m.init(repo2)
    (repo2 / "src/util.py").write_text((repo2 / "src/util.py").read_text().replace("a + b", "a + b "))
    t2 = m.write_tree(repo2, repo2)
    c2 = m.commit(repo2, t2, [com], "util を直す")
    e2 = {n: s for md, k, s, n in m.ls_tree(repo2, t2)}
    s2 = {n: s for md, k, s, n in m.ls_tree(repo2, e2["src"])}
    f = Fig(980, 380, "1文字変えると：変えたブロブから上へ、ID が順に変わる（ほかはそのまま使い回す）")
    cols = [("commit", com, c2), ("tree（一番上）", tree, t2), ("tree（src）", ents["src"][2], e2["src"]),
            ("blob（src/util.py）", src["util.py"][2], s2["util.py"])]
    for i, (name, a, b) in enumerate(cols):
        x = 30 + i * 240
        f.text(x + 100, 75, name, size=12, weight="bold")
        f.box(x, 90, 200, 40, a[:12], fill=C.WHITE, stroke=C.GRAY_D, size=12, mono=True)
        f.box(x, 170, 200, 40, b[:12], fill=C.CORAL_L, stroke=C.CORAL, size=12, mono=True)
        f.arrow(x + 100, 130, x + 100, 170, color=C.CORAL)
    for i in range(3):
        f.arrow(30 + (i + 1) * 240, 190, 30 + i * 240 + 200, 190, color=C.CORAL)
    f.text(130, 240, "新しいコミットは", size=11, color=C.GRAY_D)
    f.text(130, 256, "前のコミットを parent に持つ", size=11, color=C.GRAY_D)
    same = [n for n in ("docs", "notes") if e2[n] == ents[n][2]] + [n for n in ("app.py", "menu-copy.txt") if s2[n] == src[n][2]]
    f.note(300, 280, 650, 70, "変わらなかったもの（同じ ID のまま使い回す）：\n" + "、".join(same) + "、menu.txt、run.sh", size=11.5)
    f.save(OUT / "git-chain.svg", "src/util.pyを1文字変えると、そのブロブ、srcのツリー、一番上のツリー、コミットのIDが順に変わり、ほかのファイルとフォルダは同じIDのまま使い回される様子を表した図")

    # 3. オブジェクトの大きさ（matplotlib）
    plt = mpl_setup()
    rows = []
    for p in sorted((repo / ".git/objects").rglob("*")):
        if p.is_file():
            raw = zlib.decompress(p.read_bytes())
            kind = raw.split(b" ")[0].decode()
            rows.append((kind, len(raw), p.stat().st_size))
    rows.sort(key=lambda r: ("commit", "tree", "blob").index(r[0]))
    fig, ax = plt.subplots(figsize=(10, 3.0))
    xs = range(len(rows))
    ax.bar([x - 0.2 for x in xs], [r[1] for r in rows], width=0.4, color=C.GRAY, label="ほどいた大きさ（見出し＋中身）")
    ax.bar([x + 0.2 for x in xs], [r[2] for r in rows], width=0.4, color=C.TEAL, label="ファイルの大きさ（zlib）")
    ax.set_xticks(list(xs), [r[0] for r in rows], fontsize=8.5)
    ax.set_ylabel("バイト", fontsize=9)
    ax.legend(fontsize=8.5, frameon=False)
    ax.set_title("sample の11個のオブジェクト：小さいものは、zlib でかえって大きくなることもある（1つにつき1ファイル）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "git-bytes.svg")
    shutil.rmtree(tmp)


# ---------------------------------------------------------------- 002 事故への対応
def l002():
    d = json.loads((ANS / "A01-GIT-002/experiment/leak.json").read_text(encoding="utf-8"))
    rw = d["right_way"]

    # 1. どこに残るか（figlib）
    f = Fig(980, 425, "push した秘密が残る場所：履歴を書きかえても、名札（参照）が1つでも指していれば残る")
    groups = [
        (30, "自分の手元", C.TEAL_L, C.TEAL, ["ほかのブランチ・タグ", "refs/original（filter-branch の控え）", "reflog（90日・30日）", "索引（git add の置き場）", "リモートの追跡ブランチ"]),
        (350, "共有のリポジトリ", C.MUSTARD_L, C.MUSTARD, ["ほかのブランチ・タグ", "どこからも届かないオブジェクト", "　（gc で消えるまで ID で読める）"]),
        (670, "ほかの人・ほかの場所", C.CORAL_L, C.CORAL, ["同僚のクローン（pull で戻る）", "フォーク", "CI のログ・キャッシュ", "ホスティングの表示・PR の参照"]),
    ]
    for x, title, fill, stroke, items in groups:
        f.rect(x, 60, 280, 240, fill=fill, stroke=stroke)
        f.text(x + 140, 85, title, size=13.5, weight="bold")
        for i, t in enumerate(items):
            f.text(x + 18, 120 + i * 34, t if t.startswith("　") else "・" + t, size=11.5, anchor="start")
    f.arrow(310, 195, 350, 195)
    f.arrow(630, 195, 670, 195)
    f.text(330, 180, "push", size=10.5, color=C.GRAY_D)
    f.text(650, 180, "clone", size=10.5, color=C.GRAY_D)
    f.note(30, 325, 920, 70, "自分で消せるのは、左と真ん中（共有のリポジトリの gc は管理する人が行う）。右は消せないこともある。\n"
                             "だから、秘密そのものを使えなくする（鍵を無効にして新しい鍵にする）のが先。書きかえは、そのあとの掃除。", size=12)
    f.save(OUT / "leak-where.svg", "push した秘密が、自分の手元のほかのブランチ・控え・reflog・索引、共有のリポジトリの届かないオブジェクト、同僚のクローン・フォーク・CIのログに残ることを、3つの場所に分けて表した図")

    # 2. 時間の流れと、対応の順番（figlib）
    tl = d["timeline_min"]
    f = Fig(980, 400, f"push から {tl['push_to_unknown_use']} 分で、知らない場所から鍵が使われた（作りものの記録）")
    f.line(60, 120, 920, 120, color=C.GRAY_D)
    marks = [(60, "15:51", "店のサーバーが使う", C.TEAL), (150, "16:01", "push", C.CORAL), (240, "16:07", "知らない場所から照会", C.CORAL),
             (320, "16:10", "返金を試す", C.CORAL), (880, "22:10", "気づく", C.INK)]
    for i, (x, t, lab, col) in enumerate(marks):
        f.line(x, 110, x, 130, color=col)
        f.text(x, 100, t, size=11, mono=True, color=col)
        f.text(x, 150 + (18 if i == 3 else 0), lab, size=10.5, color=col)
    f.text(600, 150, "……6時間……", size=11, color=C.GRAY_D)
    steps = [("1 止める", "鍵を無効にする・新しい鍵にする", C.CORAL_L, C.CORAL), ("2 調べる", "いつから・誰が・何に使ったか", C.MUSTARD_L, C.MUSTARD),
             ("3 消す", "全部の参照を書きかえ、共有の場所も gc", C.TEAL_L, C.TEAL), ("4 知らせる", "報告・取り直しを頼む・再発防止", C.WHITE, C.GRAY_D)]
    for i, (a, b, fill, stroke) in enumerate(steps):
        x = 30 + i * 238
        f.rect(x, 210, 218, 90, fill=fill, stroke=stroke)
        f.text(x + 109, 240, a, size=13.5, weight="bold")
        f.text(x + 109, 268, b, size=10.5)
        if i < 3:
            f.arrow(x + 218, 255, x + 238, 255)
    f.text(490, 345, "書きかえ（3）を先にしても、もう読まれた鍵は使える。1を最初に、できるだけ早く", size=12, color=C.CORAL)
    f.save(OUT / "leak-order.svg", "push の6分後に知らない場所から鍵が使われ、6時間後に気づいた時間の流れと、止める・調べる・消す・知らせるの4つの順番を表した図")

    # 3. 正しい手順の各段階で、どこに残っているか（figlib）
    def cell(v):
        return bool(v)
    rows = [("自分の手元", [True, cell(rw["yamada_before_forget"]), cell(rw["yamada_after_push_and_forget"]), False, False]),
            ("共有のリポジトリ", [True, True, cell(rw["origin_after_push"]), cell(rw["origin_after_gc"]), False]),
            ("新しいクローン", [True, True, cell(rw["clone_before_gc_file_url"]), cell(rw["fresh_clone"]), cell(rw["fresh_clone"])]),
            ("前からある同僚のクローン", [True, True, True, cell(rw["old_bob_clone_still"]), False])]
    cols = ["はじめ", "全部の参照を\n書きかえた", "push して\n手元を消した", "共有の場所で\ngc", "同僚が\n取り直した"]
    f = Fig(980, 350, "正しい手順で、どこから消えたか（実験：秘密3つ・コミット5つの場面）")
    for j, c in enumerate(cols):
        for k, part in enumerate(c.split("\n")):
            f.text(300 + j * 135 + 60, 68 + k * 16, part, size=10.5)
    for i, (name, vals) in enumerate(rows):
        y = 105 + i * 50
        f.text(30, y + 22, name, size=12, anchor="start")
        for j, v in enumerate(vals):
            f.box(300 + j * 135, y, 120, 38, "残る" if v else "なし", fill=C.CORAL_L if v else C.TEAL_L,
                  stroke=C.CORAL if v else C.TEAL, size=11.5)
    f.text(490, 318, "共有の場所では、push のあとも「どこからも届かないオブジェクト」として残り、gc で消えた。最後の列は、同僚がクローンし直した場合", size=10.5, color=C.GRAY_D)
    f.text(490, 336, "新しいクローンは file:// で取った（パスを指定すると objects ごと写すので、gc の前は届かないものも来た）", size=10.5, color=C.GRAY_D)
    f.save(OUT / "leak-steps.svg", "正しい手順の各段階で、自分の手元・共有のリポジトリ・新しいクローン・前からある同僚のクローンに秘密が残っているかを表にした図")


# ---------------------------------------------------------------- 003 bisect とブランチ戦略
def l003():
    d = json.loads((ANS / "A01-GIT-003/experiment/bisect.json").read_text(encoding="utf-8"))

    # 1. 半分ずつ（figlib）
    f = Fig(980, 360, f"半分ずつ調べる：{d['history']['between']}個のコミットでも、約{round(d['history']['log2'])}回で最初の悪いコミットに届く")
    n = 32
    x0, w = 40, 900 / n
    bad_at = 21
    rows = [(0, 31, 15), (16, 31, 23), (16, 23, 19), (20, 23, 21), (20, 21, 20)]
    for r, (lo, hi, mid) in enumerate(rows):
        y = 62 + r * 52
        for i in range(n):
            inside = lo <= i <= hi
            col = (C.CORAL_L if i >= bad_at else C.TEAL_L) if inside else C.WHITE
            f.rect(x0 + i * w, y, w - 3, 26, fill=col, stroke=C.GRAY if not inside else (C.CORAL if i >= bad_at else C.TEAL))
        f.rect(x0 + mid * w - 2, y - 3, w + 1, 32, fill="none", stroke=C.INK)
        res = "悪い" if mid >= bad_at else "良い"
        f.text(x0 + mid * w + w / 2, y + 42, f"{r + 1}回め：{res}", size=10, color=C.INK)
    f.text(490, 342, "□ 黒い枠 = その回に調べたコミット。緑 = 良い（速い）、赤 = 悪い（遅い）、白 = もう調べなくてよい", size=11, color=C.GRAY_D)
    f.save(OUT / "bisect-halves.svg", "一列に並んだ32個のコミットを、真ん中を調べて良いか悪いかで半分に絞ることを5回繰り返し、最初の悪いコミットにたどり着く様子を表した図")

    # 2. 邪魔が入るとき（matplotlib）
    plt = mpl_setup()
    nz = d["noise"]
    names = [("1回だけ測る", "once"), ("5回の中央値", "median5"), ("5回の最小値", "min5")]
    fig, ax = plt.subplots(figsize=(10, 2.8))
    vals = [nz[k]["correct"] for _, k in names]
    ax.barh(range(3), vals, color=[C.GRAY, C.MUSTARD, C.TEAL])
    for i, (v, (_, k)) in enumerate(zip(vals, names)):
        ax.text(v + 0.3, i, f"{v} / {nz['trials']} 回（1回の bisect に {nz[k]['sec_per_run']} 秒）", va="center", fontsize=9)
    ax.set_yticks(range(3), [a for a, _ in names], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 30)
    ax.set_title(f"測るたびに {int(nz['p'] * 100)}% の割合で遅れが足されるとき、git bisect run が正しいコミットを見つけた回数", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "bisect-noise.svg")

    # 3. 履歴の形と、見つかるものの大きさ（figlib）
    sq = d["squash"]
    fp = d["mybisect"]["first_parent"]
    f = Fig(980, 360, "履歴の形で、bisect が指すものの大きさが変わる")
    f.rect(30, 60, 450, 260, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(255, 85, f"小さなコミット＋マージ（{d['history']['commits']}個）", size=13, weight="bold")
    for i in range(7):
        f.line(60 + i * 55, 140, 115 + i * 55, 140, color=C.INK) if i < 6 else None
        f.rect(52 + i * 55, 132, 16, 16, fill=C.WHITE, stroke=C.INK)
    f.line(115, 148, 140, 189, color=C.GRAY_D)
    f.line(147, 189, 227, 189, color=C.GRAY_D)
    for i in range(3):
        f.rect(140 + i * 40, 182, 14, 14, fill=C.CORAL_L if i == 2 else C.WHITE, stroke=C.CORAL if i == 2 else C.GRAY_D)
    f.line(234, 189, 280, 148, color=C.GRAY_D)
    f.text(255, 230, f"全部をたどる：{d['mybisect']['tests']}回で、変更1つのコミット", size=11.5)
    f.text(255, 252, f"（{sq['normal_stat']}）", size=10.5, color=C.GRAY_D)
    f.text(255, 280, f"最初の親だけ：{fp['tests']}回でマージを見つけ、中を{fp['then_inside']['tests']}回", size=11.5)
    f.rect(500, 60, 450, 260, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(725, 85, f"機能ごとに squash（{sq['commits']}個）", size=13, weight="bold")
    f.line(530, 140, 860, 140, color=C.INK)
    for i in range(7):
        f.rect(522 + i * 55, 132, 16 + (6 if i == 3 else 0), 16 + (6 if i == 3 else 0), fill=C.CORAL_L if i == 3 else C.WHITE, stroke=C.CORAL if i == 3 else C.INK)
    f.text(725, 230, f"{sq['steps']}回で見つかるが、指すのは機能1つ分", size=11.5)
    f.text(725, 252, f"（{sq['found_stat']}）", size=10.5, color=C.GRAY_D)
    f.text(725, 280, "その中のどの変更かは、自分で探す", size=11.5)
    f.text(490, 345, "最後のツリーは、どちらも同じ（中身は同じで、履歴の刻み方だけが違う）", size=11, color=C.GRAY_D)
    f.save(OUT / "bisect-shape.svg", "小さなコミットとマージの履歴ではbisectが変更1つのコミットを指し、機能ごとにsquashした履歴では機能1つ分のコミットを指すことを比べた図")


# ---------------------------------------------------------------- 004 Rulesets・署名・リリース
def l004():
    d = json.loads((ANS / "A01-GIT-004/experiment/release.json").read_text(encoding="utf-8"))

    # 1. 共有の場所の門番（figlib）
    f = Fig(980, 400, "push は、共有のリポジトリの門番（pre-receive・Rulesets）を通ってから入る")
    f.box(30, 70, 170, 60, "手元のリポジトリ", fill=C.WHITE, stroke=C.GRAY_D, size=12.5, sub="git push")
    f.arrow(200, 100, 260, 100)
    f.text(230, 150, "古いID", size=10, color=C.GRAY_D)
    f.text(230, 165, "新しいID", size=10, color=C.GRAY_D)
    f.text(230, 180, "参照", size=10, color=C.GRAY_D)
    f.rect(260, 60, 400, 270, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(460, 85, "pre-receive（rules.py）", size=13.5, weight="bold")
    rules = [("main", ["消せない", "force push できない（古い先が新しい先の祖先）", "新しいコミットは全部、許した人の署名"]),
             ("refs/tags/v*", ["一度作ったら動かせない・消せない", "main の上のコミットにだけ付けられる"]),
             ("ほかのブランチ", ["自由（作業の途中を保存できる）"])]
    y = 115
    for name, items in rules:
        f.text(280, y, name, size=12, anchor="start", weight="bold", mono=True)
        y += 22
        for it in items:
            f.text(296, y, "・" + it, size=11, anchor="start")
            y += 20
        y += 10
    f.arrow(660, 150, 740, 150, color=C.TEAL)
    f.box(740, 120, 210, 60, "全部よければ参照を更新", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.arrow(660, 280, 740, 280, color=C.CORAL)
    f.box(740, 250, 210, 60, "1つでも反すれば全部断る", fill=C.CORAL_L, stroke=C.CORAL, size=12, sub="理由を remote: で返す")
    ok = sum(1 for x in d["pushes"] if x["expected"] == x["accepted"])
    f.text(490, 370, f"試した{len(d['pushes'])}通りの push は、{ok}通りが決まりどおり。署名つきコミット50個の確かめに {d['push_50_signed_sec']['with_rules']} 秒（門番なしは {d['push_50_signed_sec']['no_hook']} 秒）", size=11, color=C.GRAY_D)
    f.save(OUT / "rel-guard.svg", "pushが共有のリポジトリのpre-receiveの決まり（mainの削除・force push・署名、タグの固定）を通り、よければ更新され、反すれば全部断られる様子を表した図")

    # 2. 署名が確かめること（figlib）
    f = Fig(980, 360, "コミットの作者名は、ただの文字。署名は「許した鍵で書いたか」を確かめる")
    for i, (who, key, okk) in enumerate([("アリス", "アリスの鍵", True), ("マロリー", "マロリーの鍵", False)]):
        y = 70 + i * 140
        f.box(30, y, 140, 50, who, fill=C.WHITE, stroke=C.GRAY_D, size=13)
        f.rect(220, y - 10, 300, 110, fill=C.WHITE, stroke=C.INK)
        f.text(232, y + 12, "author Alice <alice@example.com>", size=10.5, anchor="start", mono=True)
        f.text(232, y + 34, "gpgsig -----BEGIN SSH SIGNATURE-----", size=10.5, anchor="start", mono=True)
        f.text(232, y + 56, f"   （{key}で署名）", size=10.5, anchor="start", color=C.GRAY_D)
        f.text(232, y + 80, "feat: …", size=10.5, anchor="start", mono=True)
        f.arrow(170, y + 25, 220, y + 25)
        f.arrow(520, y + 45, 600, y + 45)
        f.box(600, y + 15, 340, 60, "Good signature for alice@example.com" if okk else "No principal matched（断る）",
              fill=C.TEAL_L if okk else C.CORAL_L, stroke=C.TEAL if okk else C.CORAL, size=11.5, mono=True)
    f.note(600, 300, 340, 45, "allowed_signers：許した人の名前と公開鍵の一覧", size=11)
    f.save(OUT / "rel-signature.svg", "アリスとマロリーがどちらも作者名をAliceにしたコミットを書き、アリスの鍵の署名は許した鍵の一覧と合って通り、マロリーの鍵の署名は合わずに断られる様子を表した図")

    # 3. メッセージから版とノートへ（figlib）
    rel = d["release"]
    f = Fig(980, 380, "決まった形のメッセージから、次の版の番号とリリースノートを作る（Conventional Commits）")
    msgs = ["feat(menu): 並べ替えを足す", "fix: 全角の空白で検索できない", "docs: 使い方を書く", "検索を少し速くした",
            "feat(points)!: ポイントの計算を税こみ…", "chore: 道具の版を上げる", "fix(menu): 並べ替えで同じ名前…", "refactor: …（BREAKING CHANGE:）"]
    f.text(30, 70, f"{rel['latest_tag']} からのコミット", size=12, anchor="start", weight="bold")
    for i, m in enumerate(msgs):
        col = C.CORAL if ("!" in m or "BREAKING" in m) else (C.TEAL if m.startswith(("feat", "fix")) else C.GRAY_D)
        f.text(30, 98 + i * 26, m, size=11, anchor="start", mono=True, color=col)
    f.arrow(380, 200, 440, 200)
    f.rect(440, 80, 230, 240, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(555, 105, "いちばん大きい変化で決める", size=12, weight="bold")
    for i, (a, b) in enumerate([("! か BREAKING CHANGE:", "MAJOR"), ("feat", "MINOR"), ("fix", "PATCH"), ("docs・chore など", "上げない")]):
        f.text(455, 140 + i * 30, a, size=11, anchor="start")
        f.text(655, 140 + i * 30, b, size=11, anchor="end", weight="bold")
    f.text(555, 285, f"{rel['latest_tag']} → {rel['next_all']}", size=15, weight="bold", color=C.CORAL)
    f.arrow(670, 200, 720, 200)
    f.rect(720, 80, 230, 240, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(835, 105, f"## {rel['next_all']}", size=12, weight="bold", mono=True)
    for i, t in enumerate(["互換性のない変更 2", "新しい機能 1", "直したこと 2", "", "形に合わない 1 個は", "入れずに知らせる"]):
        f.text(740, 140 + i * 26, t, size=11, anchor="start")
    f.save(OUT / "rel-notes.svg", "v1.0.0からの8個のコミットのメッセージを、互換性のない変更・新しい機能・直したことに分け、いちばん大きい変化でv2.0.0に決めてリリースノートを作る流れを表した図")


# ---------------------------------------------------------------- 005 設計レビューと大きなPR
def l005():
    d = json.loads((ANS / "A01-GIT-005/experiment/review.json").read_text(encoding="utf-8"))
    sm = d["summary"]

    # 1. 何を読むべきか（matplotlib）
    plt = mpl_setup()
    names = {"format": "整形だけ（空白）", "generated": "自動で作ったファイル", "rename": "名前の変更だけ", "test": "テスト", "code": "コード"}
    order = ["format", "generated", "rename", "test", "code"]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    vals = [sm["by_kind"].get(k, {"lines": 0})["lines"] for k in order]
    cols = [C.GRAY, C.GRAY, C.GRAY, C.MUSTARD, C.CORAL]
    ax.barh(range(len(order)), vals, color=cols)
    for i, k in enumerate(order):
        f_ = sm["by_kind"].get(k, {"files": 0})["files"]
        ax.text(vals[i] + 25, i, f"{vals[i]:,}行（{f_}ファイル）", va="center", fontsize=9)
    ax.set_yticks(range(len(order)), [names[k] for k in order], fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 2900)
    ax.set_xlabel("変更した行（足した＋消した）", fontsize=9)
    ax.set_title(f"{sm['total']:,}行のプルリクエストのうち、じっくり読むのはコードとテストの {sm['review_lines']} 行", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "review-kinds.svg")

    # 2. 積み重ねたプルリクエスト（figlib）
    sp = d["split"]
    f = Fig(980, 330, f"1つの大きなプルリクエストを、{len(sp)}つの積み重なるプルリクエストに分ける")
    f.box(20, 120, 90, 60, "main", fill=C.WHITE, stroke=C.GRAY_D, size=13, mono=True)
    x = 130
    labels = {"rename": "名前の変更", "format": "整形", "generated": "自動で作った", "code-orders": "注文", "code-points": "ポイント"}
    for i, row in enumerate(sp):
        key = row["branch"].split("-", 1)[1]
        heavy = key.startswith("code")
        f.arrow(x - 20, 150, x, 150)
        f.rect(x, 95, 148, 110, fill=C.CORAL_L if heavy else C.TEAL_L, stroke=C.CORAL if heavy else C.TEAL)
        f.text(x + 74, 120, f"{i + 1} {labels.get(key, key)}", size=12.5, weight="bold")
        f.text(x + 74, 145, f"{row['files']}ファイル", size=11)
        f.text(x + 74, 165, f"{row['lines']:,}行", size=11)
        f.text(x + 74, 190, "テスト OK" if row["tests"]["ok"] else "テスト ×", size=10.5, color=C.TEAL if row["tests"]["ok"] else C.CORAL)
        x += 168
    f.text(490, 240, "緑：機械で確かめられる（中身が同じ・空白だけ・自動で作った）→ 確かめ方を見て、さっと通す", size=11.5, color=C.TEAL)
    f.text(490, 262, "赤：動きが変わる → ここに時間を使う。1つずつ、そのテストと一緒に読む", size=11.5, color=C.CORAL)
    f.text(490, 300, "最後のツリーは、もとのプルリクエストと同じ（git のツリーの ID が一致）", size=11, color=C.GRAY_D)
    f.save(OUT / "review-stack.svg", "mainの上に、名前の変更・整形・自動で作ったファイル・注文・ポイントの5つのプルリクエストを順に積み、それぞれのファイル数と行数とテストの結果を示した図")

    # 3. レビューの4つの見方（figlib）
    f = Fig(980, 330, "差分を読むときの4つの見方（どれも「何が変わるか」を、誰が困るかで考える）")
    lenses = [("影響の範囲", ["外から呼ばれる関数の形", "呼んでいる側は全部直したか", "データの形・設定"], C.TEAL_L, C.TEAL),
              ("動きと互換", ["結果が変わる入力はあるか", "テストを「合わせて」直していないか", "丸め・順番・境目"], C.MUSTARD_L, C.MUSTARD),
              ("性能", ["ループの中の問い合わせ", "件数が増えると何倍か", "測ってから言う"], C.WHITE, C.GRAY_D),
              ("セキュリティ", ["外からの入力の行き先（SQL・コマンド）", "権限の確かめが消えていないか", "秘密・個人の情報"], C.CORAL_L, C.CORAL)]
    for i, (t, items, fill, stroke) in enumerate(lenses):
        x = 20 + i * 240
        f.rect(x, 65, 220, 220, fill=fill, stroke=stroke)
        f.text(x + 110, 95, t, size=14, weight="bold")
        for j, it in enumerate(items):
            f.text(x + 14, 135 + j * 40, "・" + it, size=11, anchor="start")
    f.text(490, 312, "「整理しただけ」「動きは変わらない」という説明を、差分そのもので確かめる", size=11.5, color=C.GRAY_D)
    f.save(OUT / "review-lenses.svg", "レビューの4つの見方として、影響の範囲・動きと互換・性能・セキュリティと、それぞれで確かめることを並べた図")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
