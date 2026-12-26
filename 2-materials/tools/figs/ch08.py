"""08章の図を作る。 python 2-materials/tools/figs/ch08.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/08-virt/img"
ANS = ROOT / "2-materials/answers/advanced/virt"
WS = ROOT / "1-workspace/08-virt"


# ---------------------------------------------------------------- 001 コンテナを自分で作る
def l001():
    d = json.loads((ANS / "A01-VIRT-001/experiment/ctr.json").read_text(encoding="utf-8"))

    # 1. コンテナは、3つの仕組みをかけたふつうのプロセス
    f = Fig(980, 430, "コンテナ ＝ ふつうのプロセス ＋ 見える範囲 ＋ 使える量 ＋ 重ねたファイル")
    f.rect(40, 330, 560, 50, fill=C.GRAY_D, stroke=C.GRAY_D)
    f.text(320, 361, f"1つの Linux カーネル（{d['ns']['outside']['kernel']}）を、全部のコンテナで使う", size=12.5,
           color=C.WHITE, weight="bold")
    parts = [("名前空間", "見える範囲", "PID・ホスト名・ネットワーク・マウント", C.TEAL_L),
             ("cgroup", "使える量", "CPU・メモリ・プロセスの数", C.MUSTARD_L),
             ("overlayfs", "ファイル", "イメージの層＋書きこみの層", C.CORAL_L)]
    for i, (name, what, ex, col) in enumerate(parts):
        x = 40 + i * 190
        f.rect(x, 80, 180, 92, fill=col, stroke=C.GRAY_D)
        f.text(x + 90, 106, name, size=13, weight="bold")
        f.text(x + 90, 128, what, size=11.5)
        f.text(x + 90, 152, ex, size=9.5, color=C.GRAY_D)
    f.rect(40, 200, 560, 100, fill=C.WHITE, stroke=C.TEAL)
    f.text(320, 228, "コンテナの中のプロセス（gunicorn・python…）", size=12.5, weight="bold")
    inside = d["ns"]["inside"]
    f.text(320, 254, f"自分は PID {inside['pid']}・ホスト名 {inside['hostname']}・ネットワークは {inside['links']} だけ", size=11)
    f.text(320, 278, "でも中身は、カーネルから見ればふつうのプロセス", size=11, color=C.GRAY_D)
    for i in range(3):
        f.arrow(130 + i * 190, 174, 130 + i * 190, 198, color=C.GRAY_D)
    f.arrow(320, 302, 320, 328, color=C.GRAY_D)
    # VM
    f.text(800, 70, "比べる：仮想マシン", size=12.5, weight="bold")
    f.rect(680, 84, 240, 60, fill=C.WHITE, stroke=C.GRAY)
    f.text(800, 118, "アプリ", size=11.5)
    f.rect(680, 150, 240, 60, fill=C.TEAL_L, stroke=C.GRAY)
    f.text(800, 184, "VM ごとのカーネル（ゲスト OS）", size=11.5)
    f.rect(680, 216, 240, 60, fill=C.MUSTARD_L, stroke=C.GRAY)
    f.text(800, 250, "ハイパーバイザ（機械をまねる）", size=11.5)
    f.rect(680, 282, 240, 50, fill=C.GRAY_D, stroke=C.GRAY_D)
    f.text(800, 312, "ホスト", size=11.5, color=C.WHITE)
    f.text(800, 360, f"名前空間を全部分けても、起動は {d['ns']['start_ms']['unshare_all']} ms", size=11, color=C.TEAL)
    f.text(800, 380, f"（ふつうの起動は {d['ns']['start_ms']['plain']} ms）", size=10.5, color=C.GRAY_D)
    f.save(OUT / "ctr-parts.svg", "コンテナは、名前空間・cgroup・overlayfsの3つをかけたふつうのプロセスで、"
           "全部のコンテナが1つのカーネルを使う。右に、カーネルを持つ仮想マシンの重なりを並べた")

    # 2. overlayfs の層
    ov = d["overlay"]
    f = Fig(980, 440, "overlayfs：下の層は読むだけ。変えたものは全部、上の層に書く")
    rows = [("上の層（コンテナ1の書きこみ）", C.CORAL_L, [("etc/menu.txt", "消した印（char 0,0）"), ("etc/hours.txt", "写して追記"),
                                                     ("data/photos.bin", "1バイトでも丸ごと写す"), ("logs/", "opaque（下を隠す）")]),
            ("層 app（イメージ）", C.MUSTARD_L, [("etc/menu.txt", "blend 480"), ("app.py", "")]),
            ("層 base（イメージ）", C.TEAL_L, [("etc/menu.txt", "blend 450"), ("etc/hours.txt", ""), ("data/photos.bin", "64 MB"),
                                           ("logs/old1.log", "")])]
    for i, (name, col, items) in enumerate(rows):
        y = 70 + i * 92
        f.rect(40, y, 620, 78, fill=col, stroke=C.GRAY_D)
        f.text(52, y + 22, name, size=12, weight="bold", anchor="start")
        for j, (path, note) in enumerate(items):
            x = 52 + j * 152
            f.text(x, y + 46, path, size=10, anchor="start", mono=True)
            if note:
                f.text(x, y + 64, note, size=9.5, anchor="start", color=C.GRAY_D)
    f.arrow(700, 200, 760, 200)
    f.rect(764, 100, 190, 200, fill=C.WHITE, stroke=C.TEAL)
    f.text(859, 124, "コンテナ1に見えるもの", size=11.5, weight="bold")
    seen = ["app.py", "etc/hours.txt（追記後）", "data/photos.bin", "logs/today.log", "notes.txt", "（menu.txt はない）"]
    for k, t in enumerate(seen):
        f.text(776, 152 + k * 24, t, size=10, anchor="start", mono=k < 5)
    cu = ov["copy_up_ms"]
    f.note(40, 360, 900, 56, f"64 MB のファイルの1バイトを書きかえる：最初は {cu['first_write_64mb']} ms（丸ごと写す）、2回目は "
           f"{cu['second_write']} ms。上の層は {ov['sizes_mb']['up1']} MB になった。コンテナ2の上の層は {ov['sizes_mb']['up2']} MB のまま",
           size=11.5)
    f.save(OUT / "overlay-layers.svg", "イメージの2つの層の上に、コンテナの書きこみの層を重ねた図。消した印・丸ごとの写し・下を隠すディレクトリが上の層にできる")

    # 3. cpu.max
    plt = mpl_setup()
    cpu = d["cgroup"]["cpu"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.0), gridspec_kw={"width_ratios": [2.2, 1]})
    for k in range(6):
        ax.broken_barh([(k * 100, 20)], (0.6, 0.8), color=C.TEAL)
        ax.broken_barh([(k * 100 + 20, 80)], (0.6, 0.8), color=C.CORAL_L)
    ax.set_xlim(0, 600)
    ax.set_yticks([])
    ax.set_xlabel("時間（ミリ秒）", fontsize=9)
    ax.set_title("cpu.max = 20000 100000：0.1秒ごとに 0.02秒だけ動き、残りは止められる", fontsize=9.5, loc="left")
    ax.text(10, 1.55, "動く", fontsize=8.5, color=C.TEAL)
    ax.text(40, 1.55, "止められる（throttled）", fontsize=8.5, color=C.CORAL)
    ax.set_ylim(0, 1.9)
    labels = ["制限なし\n1プロセス", "0.2 CPU\n1プロセス", "0.5 CPU\n2プロセス"]
    vals = [cpu["max"]["cpu_sec"], cpu["20pct"]["cpu_sec"], cpu["50pct_2procs"]["cpu_sec"]]
    ax2.bar(labels, vals, color=[C.GRAY, C.TEAL, C.MUSTARD])
    for i, v in enumerate(vals):
        ax2.text(i, v + 0.05, f"{v} 秒", ha="center", fontsize=9)
    ax2.set_ylim(0, 2.5)
    ax2.set_title("2秒間に使えた CPU 時間", fontsize=9.5, loc="left")
    for a in (ax, ax2):
        a.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "cgroup-cpu.svg")


# ---------------------------------------------------------------- 002 イメージを守る
def l002():
    d = json.loads((ANS / "A01-VIRT-002/experiment/image.json").read_text(encoding="utf-8"))
    im = d["images"]

    # 1. 秘密は、消しても前の層に残る
    f = Fig(980, 420, "秘密を入れて、あとで消すと：消した印が増えるだけで、前の層に残る")
    rows = [("層 0〜3", "土台（python:3.14-slim）", C.GRAY, ""),
            ("層 4", "COPY secret.env /app/secret.env", C.CORAL_L, "← 秘密がそのまま入っている"),
            ("層 5", "RUN … && rm /app/secret.env", C.MUSTARD_L, "← app/.wh.secret.env（消した印）だけ"),
            ("層 6", "COPY app.py /app/app.py", C.WHITE, "")]
    for i, (n, what, col, note) in enumerate(reversed(rows)):
        y = 70 + i * 62
        f.rect(40, y, 420, 50, fill=col, stroke=C.GRAY_D)
        f.text(56, y + 30, n, size=11.5, weight="bold", anchor="start")
        f.text(130, y + 30, what, size=10.5, anchor="start", mono=True)
        if note:
            f.text(470, y + 30, note, size=11, anchor="start", color=C.CORAL if "秘密" in note else C.GRAY_D)
    f.text(250, 340, "docker run で中を見ると、秘密はない。docker save で層を開くと、ある", size=11.5, color=C.GRAY_D)
    f.rect(700, 70, 250, 236, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(825, 96, "マルチステージ", size=12.5, weight="bold")
    f.text(825, 126, "前の段：秘密を使って作る", size=10.5)
    f.arrow(825, 138, 825, 196, color=C.TEAL)
    f.text(840, 162, "できたものだけ", size=10, anchor="start")
    f.text(840, 180, "COPY --from", size=10, anchor="start", mono=True)
    f.text(825, 218, "最後の段：秘密はどこにもない", size=10.5)
    hist = im["leak-arg"]["token_in_history"][0][:46]
    f.note(40, 360, 910, 46, f"ARG で渡すと、層には残らないが、docker history に値が出る：{hist}…", size=11)
    f.save(OUT / "image-leak.svg", "秘密のファイルを入れた層の上へ、消した印の層が重なる。秘密は前の層で残ったままになる図。"
           "右に、前の段で秘密を使い、できたものだけを写すマルチステージを並べた")

    # 2. 土台の大きさと中身
    plt = mpl_setup()
    fat, slim = im["fat"], im["slim"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.0))
    axes[0].bar(["python:3.14", "python:3.14-slim"], [fat["size_mb"], slim["size_mb"]], color=[C.CORAL, C.TEAL])
    axes[0].set_title("イメージの大きさ（MB）", fontsize=9.5, loc="left")
    axes[1].bar(["python:3.14", "python:3.14-slim"], [fat["packages"], slim["packages"]], color=[C.CORAL, C.TEAL])
    axes[1].set_title("入っているパッケージの数", fontsize=9.5, loc="left")
    for ax, vs in zip(axes, [[fat["size_mb"], slim["size_mb"]], [fat["packages"], slim["packages"]]]):
        for i, v in enumerate(vs):
            ax.text(i, v + max(vs) * 0.02, f"{v:g}", ha="center", fontsize=9)
        ax.set_ylim(0, max(vs) * 1.25)
        ax.tick_params(labelsize=9)
    axes[1].text(0, fat["packages"] * 0.5, "gcc・curl・git\nssh・wget も", ha="center", fontsize=8.5, color=C.WHITE)
    axes[1].text(1, slim["packages"] + 70, "sh・apt・perl", ha="center", fontsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "image-base.svg")

    # 3. 署名
    f = Fig(980, 300, "署名：イメージの digest（中身から計算した値）に署名し、使う前に確かめる")
    f.rect(40, 70, 230, 70, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(155, 98, "イメージ", size=12.5, weight="bold")
    f.text(155, 122, d["sign"]["digest"][:19] + "…", size=10, mono=True)
    f.arrow(272, 105, 340, 105)
    f.rect(344, 70, 230, 70, fill=C.MUSTARD_L, stroke=C.GRAY_D)
    f.text(459, 98, "秘密の鍵で署名", size=12.5, weight="bold")
    f.text(459, 122, "ssh-keygen -Y sign", size=10, mono=True)
    f.arrow(576, 105, 644, 105)
    f.rect(648, 70, 290, 70, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(793, 98, "公開鍵で確かめる → 合う", size=12.5, weight="bold")
    f.text(793, 122, "Good signature", size=10, mono=True)
    f.rect(40, 180, 230, 70, fill=C.WHITE, stroke=C.CORAL)
    f.text(155, 208, "1文字変えて作り直す", size=12, weight="bold")
    f.text(155, 232, d["sign"]["digest_changed"][:19] + "…", size=10, mono=True)
    f.arrow(272, 215, 644, 215, color=C.CORAL)
    f.rect(648, 180, 290, 70, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(793, 208, "同じ署名で確かめる → 合わない", size=12.5, weight="bold")
    f.text(793, 232, "incorrect signature", size=10, mono=True)
    f.save(OUT / "image-sign.svg", "イメージのdigestに秘密の鍵で署名し、公開鍵で確かめると合う。中身を1文字変えたイメージでは、同じ署名が合わない")


# ---------------------------------------------------------------- 003 Compose
def l003():
    d = json.loads((ANS / "A01-VIRT-003/experiment/compose.json").read_text(encoding="utf-8"))

    # 1. 重ねる決まり
    f = Fig(980, 430, "Compose のファイルを重ねる：後ろのファイルが勝つ。ただしリストの種類で決まりが違う")
    cols = [("compose.yaml（土台）", C.WHITE, ["image: api:${API_TAG:-dev}", "command: [python, server.py]",
                                             "environment: LOG_LEVEL=info", "ports: [8000:8000]",
                                             "volumes: [dbdata:/var/lib/postgresql]"]),
            ("compose.prod.yaml", C.MUSTARD_L, ["", "command: [python, -O, server.py]", "environment: LOG_LEVEL=warning",
                                                "ports: [127.0.0.1:9100:9100]", "volumes: [/srv/pg:/var/lib/postgresql]"]),
            ("重ねた結果", C.TEAL_L, ["image: api:1.4.2（変数を埋める）", "command：置きかえ", "environment：名前ごとに後ろが勝つ",
                                  "ports：足す（同じものは1つ）", "volumes：中のパスが同じなら置きかえ"])]
    for i, (title, col, lines) in enumerate(cols):
        x = 30 + i * 320
        f.rect(x, 60, 300, 300, fill=col, stroke=C.GRAY_D)
        f.text(x + 150, 88, title, size=12.5, weight="bold")
        for j, line in enumerate(lines):
            f.text(x + 14, 130 + j * 48, line, size=10 if i < 2 else 11, anchor="start", mono=i < 2)
        if i < 2:
            f.arrow(x + 302, 210, x + 318, 210)
    f.note(30, 374, 920, 40, "ふつうのリスト（dns など）は後ろを足す。消したいときは !reset、まるごと替えたいときは !override", size=11)
    f.save(OUT / "compose-merge.svg", "土台と本番用の2つのファイルを重ねた結果。commandは置きかえ、environmentは名前ごとに後ろが勝ち、"
           "portsは足し、volumesは中のパスが同じなら置きかえる")

    # 2. 起動の順番：待つ・待たない・やり直す
    dep = d["depends_on"]
    h = dep["healthy_after_s"]
    rp = dep["restart_policy"]
    f = Fig(980, 330, f"DB を起動してすぐアプリが1回つなぐと失敗。健康になるまで待つと成功（健康まで {h} 秒）")
    sx = lambda t: 200 + t * 300
    for t in (0, 0.5, 1.0, 1.5, 2.0):
        f.line(sx(t), 70, sx(t), 290, color=C.GRAY)
        f.text(sx(t), 306, f"{t:g} 秒", size=10, color=C.GRAY_D)
    rows = [("DB", 90), ("待たない", 150), ("健康を待つ", 210), ("やり直す", 270)]
    for name, y in rows:
        f.text(185, y + 5, name, size=11.5, weight="bold", anchor="end")
    f.rect(sx(0), 78, sx(h) - sx(0), 24, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text((sx(0) + sx(h)) / 2, 95, "準備中（つなげない）", size=10)
    f.rect(sx(h), 78, sx(2.05) - sx(h), 24, fill=C.TEAL_L, stroke=C.TEAL)
    f.text((sx(h) + sx(2.05)) / 2, 95, "healthy", size=10)
    f.rect(sx(0.02), 140, 40, 22, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(sx(0.02) + 50, 156, "Connection refused → 終了コード 1", size=10.5, anchor="start", color=C.CORAL)
    f.rect(sx(h), 200, 40, 22, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(sx(h) + 50, 216, f"つながった（{dep['after_healthy']['log'].split()[-1]}）", size=10.5, anchor="start")
    f.rect(sx(0.02), 260, sx(rp["done_after_s"]) - sx(0.02), 22, fill=C.GRAY, stroke=C.GRAY_D)
    f.text(sx(rp["done_after_s"]) + 10, 276, f"{rp['restarts']}回やり直して {rp['done_after_s']} 秒でつながった（restart: on-failure）",
           size=10.5, anchor="start")
    f.save(OUT / "compose-startup.svg", f"DBの起動から健康になるまで{h}秒。待たずにつなぐと失敗し、健康を待つと成功し、"
           f"やり直しの設定では{rp['restarts']}回やり直してつながった")

    # 3. 台数：同じ名前に3つの IP
    r = d["replicas"]
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 2, figsize=(10, 2.9))
    hosts = sorted(r["spread"]["hosts"])
    axes[0].bar(hosts, [r["spread"]["hosts"][k] for k in hosts], color=C.TEAL)
    axes[0].axhline(20, color=C.GRAY_D, lw=1, ls="--")
    axes[0].set_title("60回送った届き先（点線は均等なら20）", fontsize=9.5, loc="left")
    hosts2 = sorted(r["during_stop"]["hosts"])
    axes[1].bar(hosts2, [r["during_stop"]["hosts"][k] for k in hosts2], color=[C.TEAL, C.TEAL, C.CORAL])
    axes[1].set_title(f"途中で app-3 を止めた（失敗 {len(r['during_stop']['errors'])} 回）", fontsize=9.5, loc="left")
    for ax in axes:
        ax.tick_params(labelsize=9)
        for i, p in enumerate(ax.patches):
            ax.text(p.get_x() + p.get_width() / 2, p.get_height() + 0.6, f"{int(p.get_height())}", ha="center", fontsize=9)
        ax.set_ylim(0, 34)
    fig.tight_layout()
    mpl_save(fig, OUT / "compose-dns.svg")


# ---------------------------------------------------------------- 004 コントローラ
def l004():
    d = json.loads((ANS / "A01-VIRT-004/experiment/kube.json").read_text(encoding="utf-8"))

    # 1. 調整のループ
    f = Fig(980, 400, "調整のループ：望む状態と今の状態を比べ、差を埋める。これをずっとくり返す")
    f.rect(40, 80, 230, 90, fill=C.MUSTARD_L, stroke=C.GRAY_D)
    f.text(155, 110, "望む状態（spec）", size=13, weight="bold")
    f.text(155, 138, "replicas: 3", size=11, mono=True)
    f.text(155, 158, "人が API サーバーに書く", size=10, color=C.GRAY_D)
    f.rect(40, 230, 230, 90, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(155, 260, "今の状態", size=13, weight="bold")
    f.text(155, 288, "動いている Pod は 2つ", size=11)
    f.text(155, 308, "一覧（list）と見張り（watch）", size=10, color=C.GRAY_D)
    f.rect(370, 150, 230, 100, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(485, 185, "比べる", size=14, weight="bold")
    f.text(485, 213, "3 − 2 = 1つ足りない", size=11.5)
    f.text(485, 235, "（出来事ではなく状態を見る）", size=10, color=C.GRAY_D)
    f.arrow(272, 125, 368, 180)
    f.arrow(272, 275, 368, 222)
    f.rect(700, 150, 240, 100, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(820, 185, "動く", size=14, weight="bold")
    f.text(820, 213, "Pod を1つ作る", size=11.5)
    f.text(820, 235, "（多ければ消す）", size=10, color=C.GRAY_D)
    f.arrow(602, 200, 698, 200)
    f.line(820, 252, 820, 345)
    f.line(820, 345, 155, 345)
    f.arrow(155, 345, 155, 323)
    f.text(490, 365, "動いた結果が、次の「今の状態」になる", size=11, color=C.GRAY_D)
    f.save(OUT / "ctrl-loop.svg", "望む状態と今の状態を比べて差を出し、Podを作るか消すかして、その結果をまた今の状態として比べる、くり返しの図")

    # 2. 直る速さと、出来事だけに頼る弱さ
    lv, ev = d["level"], d["edge_vs_level"]
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.0), gridspec_kw={"width_ratios": [1.4, 1]})
    names = ["0→3台", "1台を強制終了\n→3台", "3→5台", "5→2台"]
    vals = [lv["start_0_to_3_s"], lv["heal_after_kill_s"], lv["scale_3_to_5_s"], lv["scale_5_to_2_s"]]
    axes[0].bar(names, vals, color=C.TEAL)
    for i, v in enumerate(vals):
        axes[0].text(i, v + 0.02, f"{v}秒", ha="center", fontsize=9)
    axes[0].set_ylim(0, 1.1)
    axes[0].set_title("レベルトリガーのループ（0.5秒ごと）が望む数にするまで", fontsize=9.5, loc="left")
    axes[1].bar(["出来事だけ\n（接続が切れた）", "状態を見る"], [ev["edge_missed"]["running_after_5s"], 3], color=[C.CORAL, C.TEAL])
    axes[1].axhline(3, color=C.GRAY_D, lw=1, ls="--")
    axes[1].text(0, ev["edge_missed"]["running_after_5s"] + 0.1, "5秒後も2台", ha="center", fontsize=9)
    axes[1].text(1, 3.1, f"{ev['edge_missed']['level_heal_s']}秒で3台", ha="center", fontsize=9)
    axes[1].set_ylim(0, 4)
    axes[1].set_title("見張りが切れたあいだに1台落ちた", fontsize=9.5, loc="left")
    for ax in axes:
        ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "ctrl-heal.svg")

    # 3. ローリングアップデートの手順と、測った結果
    import importlib.util
    spec = importlib.util.spec_from_file_location("ctl", ANS / "A01-VIRT-004/controller.py")
    import sys as _s
    _s.path.insert(0, str(ANS / "A01-VIRT-004"))
    ctl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ctl)
    steps = ctl.rollout_plan(4)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.0), gridspec_kw={"width_ratios": [1.5, 1]})
    xs = range(len(steps))
    axes[0].bar(xs, [o for o, n in steps], color=C.GRAY_D, label="古い版")
    axes[0].bar(xs, [n for o, n in steps], bottom=[o for o, n in steps], color=C.TEAL, label="新しい版")
    axes[0].axhline(5, color=C.CORAL, lw=1, ls="--")
    axes[0].axhline(3, color=C.MUSTARD, lw=1, ls="--")
    axes[0].text(len(steps) - 0.5, 5.1, "上限 4+1", fontsize=8.5, ha="right", color=C.CORAL)
    axes[0].text(len(steps) - 0.5, 2.6, "下限 4−1", fontsize=8.5, ha="right", color=C.MUSTARD)
    axes[0].set_xticks(list(xs), [f"{o}+{n}" for o, n in steps])
    axes[0].set_ylim(0, 6)
    axes[0].legend(fontsize=8, loc="upper left", ncol=2)
    axes[0].set_title("4台・maxSurge 25%・maxUnavailable 25% の手順", fontsize=9.5, loc="left")
    ro, re_ = d["rolling"], d["recreate"]
    axes[1].bar(["ローリング", "全部消して作る"], [ro["errors"], re_["errors"]], color=[C.TEAL, C.CORAL])
    axes[1].text(0, ro["errors"] + 0.4, f"失敗 {ro['errors']}回\n{ro['took_s']}秒", ha="center", fontsize=9)
    axes[1].text(1, re_["errors"] + 0.4, f"失敗 {re_['errors']}回\n{re_['took_s']}秒", ha="center", fontsize=9)
    axes[1].set_ylim(0, 20)
    axes[1].set_title("0.05秒ごとの要求の失敗（3台を v1→v2）", fontsize=9.5, loc="left")
    for ax in axes:
        ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "ctrl-rollout.svg")


# ---------------------------------------------------------------- 006 仮想マシン
def l006():
    d = json.loads((ANS / "A01-VIRT-006/experiment/vm.json").read_text(encoding="utf-8"))
    b = d["boundary"]

    # 1. 重なり方
    f = Fig(980, 420, "コンテナと VM の重なり方。Mac の Docker は、VM の中でコンテナを動かしている")
    def stack(x, title, layers):
        f.text(x + 140, 70, title, size=12.5, weight="bold")
        y = 312
        for name, col in layers:
            f.rect(x, y, 280, 44, fill=col, stroke=C.GRAY_D)
            f.text(x + 140, y + 27, name, size=11)
            y -= 50
    stack(30, "コンテナ（Linux のサーバー）", [("ハードウェア", C.GRAY), ("Linux のカーネル（1つ）", C.TEAL_L),
                                       ("名前空間・cgroup", C.WHITE), ("アプリ A ｜ アプリ B", C.MUSTARD_L)])
    stack(350, "VM（ハイパーバイザの上）", [("ハードウェア", C.GRAY), ("ハイパーバイザ", C.CORAL_L),
                                      ("ゲストのカーネル ｜ ゲストのカーネル", C.TEAL_L), ("アプリ A ｜ アプリ B", C.MUSTARD_L)])
    stack(670, "この Mac の Docker", [("ハードウェア", C.GRAY), (f"macOS（CPU {b['host_cpus']}・{b['host_mem_gb']} GB）", C.WHITE),
                                   ("Apple Virtualization framework", C.CORAL_L),
                                   (f"Linux {b['vm_kernel'].split('-')[0]}（CPU {b['vm_cpus']}・{b['vm_mem_gb']} GB）", C.TEAL_L),
                                   ("コンテナ（uitho-lab）", C.MUSTARD_L)])
    f.note(30, 374, 920, 34, f"VM の中から見た機械の名前：{b['dmi_product']}。virtio の装置が {b['virtio_devices']} 個見える", size=11)
    f.save(OUT / "vm-layers.svg", "コンテナは1つのカーネルの上、VMはハイパーバイザの上にゲストのカーネルを持つ。"
           "MacのDockerは、VMの中のLinuxでコンテナを動かす")

    # 2. 境目のコスト
    plt = mpl_setup()
    keys = [("write_2000_ms", "小さなファイル\n2000個を書く"), ("read_2000_ms", "2000個を読む"), ("stat_2000_ms", "2000個の情報\n（stat）"),
            ("write_64mb_fsync_ms", "64MBを書いて\nfsync")]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    import numpy as np
    x = np.arange(len(keys))
    series = [("VMの中（/tmp）", "files_inside_vm", C.TEAL), ("Macのフォルダをマウント", "files_bind_mount", C.CORAL),
              ("Macでそのまま", "files_host_native", C.GRAY_D)]
    for i, (lab, k, col) in enumerate(series):
        vals = [d[k][kk] for kk, _ in keys]
        ax.bar(x + (i - 1) * 0.27, vals, 0.27, label=lab, color=col)
        for xi, v in zip(x, vals):
            ax.text(xi + (i - 1) * 0.27, v + 4, f"{v:g}", ha="center", fontsize=8)
    ax.set_xticks(x, [n for _, n in keys])
    ax.set_ylabel("ミリ秒", fontsize=9)
    ax.legend(fontsize=8.5)
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "vm-boundary.svg")

    # 3. 入れ子のページング
    f = Fig(980, 440, "入れ子のページング：ゲストの表を1段読むたびに、ホストの表を全部たどる")
    gx, gy, cw, chh = 230, 90, 120, 52
    labels_g = ["ゲスト 1段目", "2段目", "3段目", "4段目", "データ"]
    for i in range(5):
        f.text(150, gy + i * (chh + 10) + 32, labels_g[i], size=11, anchor="end")
        for j in range(5):
            last_col = j == 4
            col = C.TEAL_L if last_col else C.CORAL_L
            f.rect(gx + j * (cw + 8), gy + i * (chh + 10), cw, chh, fill=col, stroke=C.GRAY_D)
            if last_col:
                f.text(gx + j * (cw + 8) + cw / 2, gy + i * (chh + 10) + 32, "項目を読む" if i < 4 else "（目的のデータ）", size=10)
            else:
                f.text(gx + j * (cw + 8) + cw / 2, gy + i * (chh + 10) + 32, f"ホスト {j + 1}段目", size=10)
    f.text(gx + 2 * (cw + 8) + 60, 78, "ゲストの物理アドレス → ホストの物理アドレス（4回）", size=10.5, color=C.GRAY_D)
    f.note(30, 400, 920, 32, "自分の nested_walk で数えると、4段 × 4段で (4+1)×(4+1)−1 = 24 回。TLB に当たれば 0 回", size=11)
    f.save(OUT / "vm-nested.svg", "ゲストの表の4段とデータの5行それぞれで、ホストの表を4段たどり、最後に項目を読む。"
           "データそのものを除くと、合わせて24回メモリを読む")


# ---------------------------------------------------------------- 005 Kubernetesを使いこなす
def l005():
    d = json.loads((ANS / "A01-VIRT-005/experiment/k8s_measured.json").read_text(encoding="utf-8"))

    # 1. 部品のつながり
    f = Fig(1000, 470, "アクセスの山に耐える部品：入口・台数・設定・配り方")
    f.rect(30, 70, 150, 70, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(105, 100, "お客さん", size=13, weight="bold")
    f.text(105, 122, "（アクセス）", size=10, color=C.GRAY_D)
    f.rect(230, 60, 190, 90, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(325, 92, "Gateway", size=13, weight="bold")
    f.text(325, 114, "＋ HTTPRoute", size=11)
    f.text(325, 134, "入口と、振り分けの決まり", size=9.5, color=C.GRAY_D)
    f.arrow(182, 105, 228, 105)
    f.rect(480, 40, 170, 60, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(565, 66, "Service web", size=12, weight="bold")
    f.text(565, 86, "重み 90", size=10, color=C.GRAY_D)
    f.rect(480, 120, 170, 60, fill=C.WHITE, stroke=C.GRAY_D, dash="5,4")
    f.text(565, 146, "Service web2", size=12, weight="bold")
    f.text(565, 166, "重み 10（新しい版）", size=10, color=C.GRAY_D)
    f.arrow(422, 92, 478, 72)
    f.arrow(422, 118, 478, 148)
    f.rect(710, 30, 260, 160, fill=C.MUSTARD_L, stroke=C.GRAY_D)
    f.text(840, 55, "Deployment（Pod の集まり）", size=12, weight="bold")
    for i in range(6):
        x = 730 + (i % 3) * 78
        y = 70 + (i // 3) * 55
        f.rect(x, y, 64, 42, fill=C.WHITE if i < 2 else C.TEAL_L, stroke=C.GRAY_D, rx=6)
        f.text(x + 32, y + 26, "Pod", size=10.5)
    f.text(840, 182, "白：いつもの2台　緑：HPA が足した台", size=9.5, color=C.GRAY_D)
    f.arrow(652, 72, 708, 90)
    f.rect(710, 250, 260, 80, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(840, 278, "HPA（台数を決める）", size=12.5, weight="bold")
    f.text(840, 300, "CPU の使用率 ÷ 目標 × 今の台数", size=10)
    f.text(840, 318, "使用率は requests に対する割合", size=9.5, color=C.GRAY_D)
    f.arrow(840, 248, 840, 194)
    f.text(852, 226, "replicas を変える", size=10, anchor="start", color=C.GRAY_D)
    f.rect(710, 370, 260, 60, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(840, 396, "metrics-server", size=12, weight="bold")
    f.text(840, 416, "各 Pod の CPU を集める", size=9.5, color=C.GRAY_D)
    f.arrow(840, 368, 840, 333)
    f.rect(400, 250, 240, 80, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(520, 278, "ConfigMap と Secret", size=12.5, weight="bold")
    f.text(520, 300, "ファイル：あとから変わる", size=10)
    f.text(520, 318, "環境変数：入れかえるまで古い", size=10, color=C.CORAL)
    f.arrow(642, 270, 726, 160)
    f.rect(40, 250, 300, 180, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(190, 278, "Helm（配り方）", size=12.5, weight="bold")
    f.text(190, 304, "values.yaml ＋ テンプレート", size=10.5)
    f.text(190, 326, "↓ helm template で中身を見る", size=10.5)
    f.text(190, 348, "↓ helm upgrade で版を作る", size=10.5)
    f.text(190, 370, "↓ 失敗したら helm rollback", size=10.5)
    f.text(190, 400, "ここに書いたものが、全部の部品になる", size=9.5, color=C.GRAY_D)
    f.arrow(342, 300, 398, 290)
    f.save(OUT / "k8s-parts.svg", "お客さんのアクセスはGatewayとHTTPRouteから重み90と10で2つのServiceへ流れ、Podの集まりに届く。"
           "HPAはmetrics-serverのCPUを見て台数を変え、ConfigMapとSecretがPodに設定を渡す。全部をHelmが値とテンプレートから作る")

    # 2. HPA の動き（本物の記録）
    h = d["hpa"]
    rows = h["rows"]
    t = [r["t"] for r in rows]
    plt = mpl_setup()
    fig, axes = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw={"height_ratios": [1.2, 1]})
    stages = [(0, 180, 12), (180, 330, 4), (330, 480, 0)]
    for a, b, rate in stages:
        for ax in axes:
            ax.axvspan(a, b, color=C.MUSTARD_L if rate == 12 else (C.GRAY if rate == 4 else C.WHITE), alpha=0.35 if rate else 0, lw=0)
        axes[0].text((a + b) / 2, 8.4, f"1秒に{rate}回" if rate else "アクセスなし", ha="center", fontsize=9, color=C.GRAY_D)
    axes[0].step(t, [r["current"] for r in rows], where="post", color=C.TEAL, lw=2.2, label="今の台数（記録）")
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("hs", ANS / "A01-VIRT-005/hpa_sim.py")
    hs = _iu.module_from_spec(_sp)
    _sp.loader.exec_module(hs)
    rp = hs.replay(rows, h["target"], h["min"], h["max"])
    axes[0].plot(t, [r["desired"] for r in rows], "o", ms=3.5, color=C.INK, label="HPA が決めた台数（記録）")
    axes[0].plot([x[0] for x in rp], [x[1] for x in rp], "x", ms=5, color=C.CORAL, label="計算だけの提案（自分の replay）")
    axes[0].set_ylim(0, 9)
    axes[0].set_ylabel("台数", fontsize=9)
    axes[0].legend(fontsize=8.5, loc="center right")
    axes[0].annotate("計算だけなら 2 台。でも\n60 秒の窓のあいだは減らさない", xy=(227, 2), xytext=(300, 2.9), fontsize=8.5,
                     arrowprops={"arrowstyle": "->", "color": C.GRAY_D})
    axes[1].plot(t, [r["cpu"] if r["cpu"] is not None else float("nan") for r in rows], color=C.INK, lw=1.8)
    axes[1].axhline(h["target"], color=C.CORAL, ls="--", lw=1.2)
    axes[1].text(470, h["target"] + 6, f"目標 {h['target']}%", ha="right", fontsize=8.5, color=C.CORAL)
    axes[1].set_ylabel("CPU 使用率（%）", fontsize=9)
    axes[1].set_xlabel("負荷を始めてからの秒数（15 秒ごとに記録）", fontsize=9)
    axes[1].annotate("129%（増やしている途中）", xy=(46, 129), xytext=(90, 110), fontsize=8.5, arrowprops={"arrowstyle": "->", "color": C.GRAY_D})
    for ax in axes:
        ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "k8s-hpa.svg")

    # 3. 設定の反映
    import importlib.util
    spec = importlib.util.spec_from_file_location("cl", ANS / "A01-VIRT-005/chart_lint.py")
    cl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cl)
    a = cl.config_timeline(d["config"]["no_checksum"])
    b = cl.config_timeline(d["config"]["checksum"])
    end = d["config"]["no_checksum"][-1]["t"]
    f = Fig(1000, 330, "ConfigMap を書きかえてから、Pod の中の値が新しくなるまで（2台とも）")
    x0, x1 = 300, 940
    sx = (x1 - x0) / 160

    def bar(y, label, sub, until, ok, note):
        f.text(x0 - 15, y + 15, label, size=12, anchor="end", weight="bold")
        f.text(x0 - 15, y + 33, sub, size=9.5, anchor="end", color=C.GRAY_D)
        w = (until if until is not None else end) * sx
        f.rect(x0, y, max(w, 6), 30, fill=C.TEAL if ok else C.CORAL_L, stroke=C.TEAL if ok else C.CORAL, rx=4)
        f.text(x0 + max(w, 6) + 10, y + 20, note, size=10.5, anchor="start")
    bar(70, "ファイル（volume）", "注釈なし", a["file_all_new"], True, f"{a['file_all_new']} 秒で新しく")
    bar(130, "環境変数", "注釈なし", None, False, "")
    f.text(x0 + end * sx - 10, 150, f"{end:.0f} 秒たっても古いまま", size=10.5, anchor="end")
    bar(190, "環境変数", "checksum の注釈あり", b["env_all_new"], True, f"{b['env_all_new']} 秒で新しく（Pod を入れかえた）")
    for s_ in range(0, 161, 30):
        f.line(x0 + s_ * sx, 250, x0 + s_ * sx, 256, color=C.GRAY_D)
        f.text(x0 + s_ * sx, 272, f"{s_}秒", size=9.5, color=C.GRAY_D)
    f.note(40, 290, 920, 30, "ファイルの速さは kubelet の同期とキャッシュしだいで、決まった秒数はない。subPath で置いたファイルは変わらない", size=10.5)
    f.save(OUT / "k8s-config.svg", f"注釈なしでは、ファイルは{a['file_all_new']}秒で新しくなったが、環境変数は{end:.0f}秒たっても古いままだった。"
           f"checksumの注釈ありでは、Podが入れかわり、{b['env_all_new']}秒で環境変数も新しくなった")

    # 4. Helm の版と、重みの振り分け
    r = d["rollback"]
    g = d["gateway"]["canary_90_10"]["versions"]
    f = Fig(1000, 330, "Helm の版の記録と、Gateway の重みで分けた結果")
    cols = {"superseded": C.WHITE, "failed": C.CORAL_L, "deployed": C.TEAL_L}
    label = {1: "最初に入れた", 2: "版 2 に上げた", 3: "無いイメージ（失敗）", 4: "版 2 に戻した"}
    for i, rev in enumerate(r["history"]):
        x = 30 + i * 150
        f.rect(x, 80, 135, 90, fill=cols.get(rev["status"], C.WHITE), stroke=C.GRAY_D)
        f.text(x + 67, 106, f"リビジョン {rev['revision']}", size=12, weight="bold")
        f.text(x + 67, 128, label.get(rev["revision"], ""), size=10)
        f.text(x + 67, 150, rev["status"], size=10, mono=True, color=C.GRAY_D)
        if i:
            f.arrow(x - 13, 125, x - 2, 125)
    f.text(330, 200, f"失敗中も、古い Pod {r['ready_during_bad']} 台が動き続けた（新しい Pod は {', '.join(r['waiting_reasons'])}）",
           size=10.5)
    f.text(330, 222, "戻すと、新しいリビジョン 4 ができる（3 を消すのではない）", size=10.5, color=C.GRAY_D)
    total = sum(g.values())
    bx, bw = 660, 300
    f.text(bx + bw / 2, 80, "重み 90 : 10 で 400 回", size=12, weight="bold")
    w1 = bw * g["1"] / total
    f.rect(bx, 100, w1, 50, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
    f.rect(bx + w1, 100, bw - w1, 50, fill=C.CORAL_L, stroke=C.CORAL, rx=4)
    f.text(bx + w1 / 2, 131, f"版 1：{g['1']} 回", size=11)
    f.text(bx + bw - 5, 175, f"版 2：{g['2']} 回", size=11, anchor="end", color=C.CORAL)
    f.note(30, 260, 940, 36, "重みは「回数の割合」で、ちょうど 10% にはならない。同じお客さんが、毎回同じ版に当たるとも限らない", size=10.5)
    f.save(OUT / "k8s-release.svg", f"Helmの版はリビジョン1から4まで記録され、3は失敗、4で版2に戻した。失敗中も古いPod{r['ready_during_bad']}台が動いた。"
           f"重み90対10で400回送ると、版1が{g['1']}回、版2が{g['2']}回だった")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
