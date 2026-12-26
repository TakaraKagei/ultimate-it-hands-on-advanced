"""03章の図を作る。 python 2-materials/tools/figs/ch03.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/03-net/img"
ANS = ROOT / "2-materials/answers/advanced/net"


# ---------------------------------------------------------------- 001 パケットを読む
def l001():
    d = json.loads((ANS / "A01-NET-001/experiment/packets.json").read_text(encoding="utf-8"))
    runs = {r["loss"]: r for r in d["runs"]}

    # 1. フレームの中身（figlib）
    f = Fig(940, 310, "pcap の1つの記録を、先頭から読む")
    parts = [("pcap の記録の頭", 16, C.GRAY, "時刻・長さ"), ("Ethernet", 14, C.MUSTARD_L, "種類 0x0800 = IPv4"),
             ("IPv4", 20, C.TEAL_L, "長さ・プロトコル 6 = TCP\n送り元・あて先の IP"),
             ("TCP", 20, C.CORAL_L, "ポート・seq・ack\nフラグ・ヘッダーの長さ"), ("中身（HTTP など）", 30, C.WHITE, "長さ＝IP の長さ\n−IP と TCP のヘッダー")]
    x = 30
    scale = 880 / sum(p[1] for p in parts)
    for name, w, col, sub in parts:
        ww = w * scale
        f.box(x, 70, ww - 6, 70, name, fill=col, stroke=C.GRAY_D, size=13)
        lines = sub.split("\n")
        for i, ln in enumerate(lines):
            f.text(x + ww / 2 - 3, 166 + i * 18, ln, size=11, color=C.GRAY_D)
        x += ww
    f.text(30 + 16 * scale + 3, 62, "14バイト", size=10.5, color=C.GRAY_D, anchor="start")
    f.text(30 + 30 * scale + 3, 62, "20バイト〜（IHL×4）", size=10.5, color=C.GRAY_D, anchor="start")
    f.text(30 + 50 * scale + 3, 62, "20バイト〜（オフセット×4）", size=10.5, color=C.GRAY_D, anchor="start")
    f.note(30, 230, 880, 58, "数は「ネットワークの順」（大きい桁が先）で並ぶ。Python では struct.unpack(\"!HHII…\") で読む。\n"
           "tcpdump -s 200 のように先頭だけ記録しても、IP のヘッダーの「全体の長さ」から、中身の長さが分かる")
    f.save(OUT / "pk-frame.svg", "pcapの1つの記録の頭、Ethernet、IPv4、TCP、中身の順に並ぶバイト列と、それぞれから読む項目の図")

    plt = mpl_setup()
    # 2. 4つの接続のパケットの並び（実測）
    tl = runs[3]["timeline"]
    cases = [("ふつう", tl["normal"]), ("中身が1つ落ちた\n（すぐ送り直し）", tl["fast"]),
             ("最後の中身が落ちた\n（タイムアウトを待つ）", tl["tail"]), ("SYN-ACK が落ちた\n（1秒待って SYN を送り直し）", tl["syn"])]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), gridspec_kw={"width_ratios": [1.15, 1]})
    for ax, sub, xmax in ((axes[0], cases[:3], 360), (axes[1], cases[3:], 1260)):
        for row, (name, pk) in enumerate(sub):
            y = len(sub) - 1 - row
            ax.axhline(y, color=C.GRAY, lw=0.6, zorder=0)
            nxt = {}
            for p in pk:
                if p["len"] > 0:
                    e = nxt.get(p["dir"])
                    if e is not None and (p["seq"] - e) % 2 ** 32 > 2 ** 31:
                        ax.scatter(p["t"], y - 0.12, s=150, facecolors="none", edgecolors=C.INK, lw=1.4, zorder=4)
                        ax.text(p["t"], y - 0.42, "送り直し", ha="center", fontsize=9, color=C.INK)
                    else:
                        nxt[p["dir"]] = (p["seq"] + p["len"]) % 2 ** 32
                up = p["dir"] == "up"
                col = C.TEAL if up else C.CORAL
                mk = "^" if up else "v"
                size = 40 if p["len"] > 0 or "S" in p["flags"] else 16
                ax.scatter(p["t"], y + (0.12 if up else -0.12), marker=mk, s=size, color=col, zorder=3)
            ts = [p["t"] for p in pk]
            gaps = [(b - a, a, b) for a, b in zip(ts, ts[1:])]
            g, a, b = max(gaps)
            if g > 100:
                ax.annotate("", (b, y + 0.32), (a, y + 0.32), arrowprops=dict(arrowstyle="<->", color=C.GRAY_D))
                ax.text((a + b) / 2, y + 0.38, f"{g:.0f}ミリ秒 何も来ない", ha="center", fontsize=9, color=C.GRAY_D)
        ax.set_yticks(range(len(sub)), [n for n, _ in sub][::-1], fontsize=9.5)
        ax.set_xlim(-10, xmax)
        ax.set_ylim(-0.6, len(sub) - 0.3)
        ax.set_xlabel("最初の SYN からの時間（ミリ秒）")
    axes[0].scatter([], [], marker="^", color=C.TEAL, label="店 → サーバー")
    axes[0].scatter([], [], marker="v", color=C.CORAL, label="サーバー → 店")
    axes[0].legend(fontsize=9, loc="lower right")
    axes[0].set_title("下りの損失3%で記録した、本物の接続（大きい印は中身か SYN）", loc="left", fontsize=10.5)
    axes[1].set_title("時間の目盛りが、左の約4倍", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "pk-timeline.svg")

    # 3. 損失と、時間の分布
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
    ax = axes[0]
    losses = [0, 1, 3, 5]
    for key, name, col, ls in (("p50", "真ん中（p50）", C.TEAL, "-"), ("mean", "平均", C.GRAY_D, ":"),
                               ("p95", "遅いほうから5%（p95）", C.MUSTARD, "-"), ("p99", "遅いほうから1%（p99）", C.CORAL, "-")):
        ax.plot(losses, [runs[l][key] for l in losses], marker="o", color=col, ls=ls, lw=2, label=name)
    ax.plot(losses, [runs[l]["server_mean"] for l in losses], marker="s", color=C.INK, lw=1, label="サーバーの処理（ログ）")
    ax.set_yscale("log")
    ax.set_xticks(losses, [f"{l}%" for l in losses])
    ax.set_xlabel("下りの損失")
    ax.set_ylabel("ミリ秒（目盛りは10倍ずつ）")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.set_title("真ん中はほとんど変わらず、遅いほうだけが伸びる", loc="left", fontsize=10.5)
    ax = axes[1]
    pts = runs[3]["points"]
    for p in pts:
        col = C.CORAL if p["syn"] > 1 else (C.MUSTARD if p["gap"] >= 150 else (C.TEAL if p["retrans"] else C.GRAY))
        ax.scatter(p["gap"], p["total"], s=14, color=col, alpha=0.8)
    for col, name in ((C.GRAY, "問題なし"), (C.TEAL, "すぐ送り直した"), (C.MUSTARD, "タイムアウトを待った"), (C.CORAL, "SYN を送り直した")):
        ax.scatter([], [], color=col, s=14, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("接続の中の、パケットの間のいちばん長い時間（ミリ秒）")
    ax.set_ylabel("アプリが待った時間（ミリ秒）")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.set_title("損失3%：遅かった呼び出しは、どれもパケットの間が空いていた", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "pk-latency.svg")


# ---------------------------------------------------------------- 002 TCP の流量と輻輳
def l002():
    d = json.loads((ANS / "A01-NET-002/experiment/tcp.json").read_text(encoding="utf-8"))

    # 1. 帯域と遅延の積（figlib）
    f = Fig(940, 360, "回線を満たすには、返事を待たずに BDP 分を送り続ける")
    for row, (y, win, label, col) in enumerate(((80, 4, "ウィンドウが小さい（BDP より小さい）", C.CORAL), (210, 12, "ウィンドウが BDP 以上", C.TEAL))):
        f.text(40, y - 12, label, size=13, anchor="start", weight="bold", color=col)
        f.box(40, y, 90, 60, "送る側", fill=C.WHITE, stroke=C.GRAY_D, size=12)
        f.box(810, y, 90, 60, "受ける側", fill=C.WHITE, stroke=C.GRAY_D, size=12)
        f.rect(140, y + 12, 660, 36, fill=C.GRAY if False else "#efe9df", stroke=C.GRAY_D, rx=18)
        for i in range(12):
            x = 150 + i * 54
            if i < win:
                f.rect(x, y + 18, 44, 24, fill=col, stroke=col, rx=4)
        if win < 12:
            f.text(150 + win * 54 + 150, y + 35, "すき間（回線が空いている）", size=11.5, color=C.GRAY_D)
    f.note(40, 296, 860, 46, "BDP（帯域と遅延の積）＝ 帯域 × 往復の時間。100Mbps・往復100ミリ秒なら 100,000,000 ÷ 8 × 0.1 ＝ 1.25MB。\n"
           "送る量の上限（ウィンドウ）は、受ける側の受信ウィンドウと、送る側の cwnd の小さいほう")
    f.save(OUT / "tcp-bdp.svg", "回線を管にたとえ、ウィンドウがBDPより小さいと管にすき間ができ、BDP以上なら管が満たされることを示す図")

    plt = mpl_setup()
    # 2. 大きさと遅延：実測と見積もり
    rows = d["sizes"]
    fig, ax = plt.subplots(figsize=(11, 3.8))
    rtts = [10, 50, 100, 200]
    sizes = [(100_000, "100KB"), (1_000_000, "1MB"), (10_000_000, "10MB")]
    cols = [C.TEAL, C.MUSTARD, C.CORAL]
    w = 0.26
    for j, ((size, name), col) in enumerate(zip(sizes, cols)):
        xs = [i + (j - 1) * w for i in range(len(rtts))]
        meas = [next(r["sec"] for r in rows if r["rtt"] == rt and r["size"] == size) for rt in rtts]
        mod = [next(r["model"] for r in rows if r["rtt"] == rt and r["size"] == size) for rt in rtts]
        ax.bar(xs, meas, width=w * 0.9, color=col, label=f"{name}（実測）")
        ax.scatter(xs, mod, marker="_", s=300, color=C.INK, zorder=3, label="見積もり（H2）" if j == 0 else None)
    ax.set_xticks(range(len(rtts)), [f"往復 {r}ミリ秒" for r in rtts])
    ax.set_ylabel("新しく接続して受け取るまで（秒）")
    ax.legend(fontsize=9, loc="upper left")
    ax.set_title("下り100Mbps：100KB は、どの遅延でも往復4回ぶん。帯域はほとんど使っていない", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "tcp-sizes.svg")

    # 3. cwnd と RTT
    tr = d["traces"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0))
    lines = (("reno", "reno・損失なし", C.MUSTARD), ("cubic0", "cubic・損失なし", C.TEAL), ("cubic", "cubic・損失0.2%", C.CORAL))
    for key, name, col in lines:
        t = tr[key]
        mss = t["mss"]
        axes[0].plot([x / 1000 for x in t["t"]], [c * mss / 1e6 for c in t["cwnd"]], color=col, lw=2, label=f"{name}（送り直し {t['retrans']}回）")
        axes[1].plot([x / 1000 for x in t["t"]], t["rtt"], color=col, lw=2, label=name)
    axes[0].axhline(1.25, color=C.GRAY_D, ls="--", lw=1)
    axes[0].text(0.05, 1.4, "BDP 1.25MB", fontsize=9, color=C.GRAY_D)
    axes[0].set_xlabel("送り始めてからの時間（秒）")
    axes[0].set_ylabel("cwnd（MB）")
    axes[0].legend(fontsize=8.5, loc="upper left")
    axes[0].set_title("20MB を往復100ミリ秒・100Mbps で送る：cwnd の変わり方", loc="left", fontsize=10.5)
    axes[1].set_xlabel("送り始めてからの時間（秒）")
    axes[1].set_ylabel("RTT（ミリ秒）")
    axes[1].set_ylim(0, 340)
    axes[1].legend(fontsize=8.5, loc="upper left")
    axes[1].set_title("cwnd が BDP を超えると、待ち行列で RTT がのびる", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "tcp-cwnd.svg")

    # 4. 受信バッファと損失
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 3.8))
    rb = d["rcvbuf"]
    ax = axes[0]
    for buf, name, col in ((None, "OS にまかせる", C.TEAL), (65536, "SO_RCVBUF 64KB", C.CORAL)):
        ax.plot(rtts, [next(r["mbps"] for r in rb if r["rtt"] == rt and r["rcvbuf"] == buf) for rt in rtts], "o-", color=col, lw=2, label=name)
    ax.set_xticks(rtts)
    ax.set_xlabel("往復の時間（ミリ秒）")
    ax.set_ylabel("速さ（Mbps）")
    ax.legend(fontsize=9)
    ax.set_title("4MB を受け取る：受信バッファを小さく固定すると、遠いほど遅い", loc="left", fontsize=10.5)
    ax = axes[1]
    lo = d["loss"]
    losses = [0, 0.1, 0.5, 1, 2]
    for cc, col in (("cubic", C.TEAL), ("reno", C.MUSTARD)):
        ax.plot(range(len(losses)), [next(r["mbps"] for r in lo if r["cc"] == cc and r["loss"] == l) for l in losses], "o-", color=col, lw=2, label=cc)
    ax.set_xticks(range(len(losses)), [f"{l}%" for l in losses])
    ax.set_xlabel("下りの損失")
    ax.set_ylabel("速さ（Mbps）")
    ax.legend(fontsize=9)
    ax.set_title("往復50ミリ秒・100Mbps で5MB：損失0.5%で、速さは5分の1以下", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "tcp-limits.svg")


# ---------------------------------------------------------------- 003 TLS の握手
def l003():
    d = json.loads((ANS / "A01-NET-003/experiment/tls.json").read_text(encoding="utf-8"))

    # 1. 握手の往復（figlib）：TLS 1.2 と 1.3
    f = Fig(980, 470, "握手の往復：TLS 1.2 は2往復、TLS 1.3 は1往復")
    for i, (title, steps) in enumerate((
        ("TLS 1.2", [("→", "ClientHello"), ("←", "ServerHello・証明書・鍵の材料"), ("→", "鍵の材料・Finished"),
                     ("←", "Finished"), ("→", "注文（暗号）")]),
        ("TLS 1.3", [("→", "ClientHello＋鍵の材料"), ("←", "ServerHello＋鍵の材料\n（ここから暗号）証明書・Finished"),
                     ("→", "Finished＋注文（暗号）")]),
    )):
        x0 = 40 + i * 480
        f.text(x0 + 200, 70, title, size=16, weight="bold")
        f.box(x0, 85, 110, 36, "端末", fill=C.TEAL_L, stroke=C.TEAL, size=13)
        f.box(x0 + 290, 85, 110, 36, "サーバー", fill=C.CORAL_L, stroke=C.CORAL, size=13)
        f.line(x0 + 55, 121, x0 + 55, 440, color=C.GRAY_D, dash="4 4")
        f.line(x0 + 345, 121, x0 + 345, 440, color=C.GRAY_D, dash="4 4")
        y = 160
        for k, (dirn, label) in enumerate(steps):
            col = C.TEAL if dirn == "→" else C.CORAL
            lines = label.split("\n")
            for j, ln in enumerate(lines):
                f.text(x0 + 200, y + 2 + j * 15 - (len(lines) - 1) * 15, ln, size=11.5, color=C.INK)
            if dirn == "→":
                f.arrow(x0 + 55, y + 10, x0 + 345, y + 26, color=col)
            else:
                f.arrow(x0 + 345, y + 10, x0 + 55, y + 26, color=col)
            y += 46
        n = 2 if i == 0 else 1
        f.note(x0 + 20, 395, 360, 40, f"注文を送れるまで：TCP 1往復＋TLS {n}往復", size=12.5)
    f.save(OUT / "tls-handshake.svg", "TLS 1.2では握手に2往復かかり、TLS 1.3では1往復で注文を送り始められることを、端末とサーバーの間の矢印で示す図")

    # 2. 往復100ミリ秒で、注文の返事までの時間（matplotlib）
    plt = mpl_setup()
    t = d["timing"]
    rows = [("TLS 1.2\n初めて", t["tls12"]["full"]), ("TLS 1.2\n再開", t["tls12"]["resumed"]),
            ("TLS 1.3\n初めて", t["tls13"]["full"]), ("TLS 1.3\n再開", t["tls13"]["resumed"])]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    for k, (name, r) in enumerate(rows):
        req = r["total"] - r["tcp"] - r["tls"]
        ax.barh(k, r["tcp"], color=C.GRAY, label="TCP の握手" if k == 0 else None)
        ax.barh(k, r["tls"], left=r["tcp"], color=C.CORAL, label="TLS の握手" if k == 0 else None)
        ax.barh(k, req, left=r["tcp"] + r["tls"], color=C.TEAL, label="注文と返事" if k == 0 else None)
        ax.text(r["total"] + 6, k, f"{r['total']:.0f}ミリ秒", va="center", fontsize=10)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 500)
    ax.set_xlabel("時間（ミリ秒）")
    ax.legend(fontsize=9, loc="lower right")
    ax.set_title("往復100ミリ秒：TLS 1.2 の初めての接続だけ、1往復多い", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "tls-timing.svg")

    # 3. 見張っている人に見えるもの（matplotlib）：暗号でない握手のバイトと、暗号のバイト
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.4), sharey=True)
    for ax, name, title in ((axes[0], "tls12", "TLS 1.2"), (axes[1], "tls13", "TLS 1.3")):
        s = d["captures"][name]["summary"]
        for k, side in enumerate(("c2s", "s2c")):
            left = 0
            for kind, n, msgs in s[side]:
                plain = kind == "handshake" and msgs and not msgs[0].isdigit()
                col = C.MUSTARD if plain else (C.GRAY if kind == "change_cipher_spec" else C.TEAL)
                ax.barh(k, n, left=left, color=col, edgecolor="white", lw=0.8)
                if plain and n > 150:
                    ax.text(left + n / 2, k, msgs[0].replace("_", "\n"), ha="center", va="center", fontsize=7.5)
                left += n
        ax.set_yticks([0, 1], ["端末→サーバー", "サーバー→端末"])
        ax.invert_yaxis()
        ax.set_xlabel("バイト")
        ax.set_title(title, loc="left", fontsize=10.5)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=C.MUSTARD, label="読める（暗号でない）"), Patch(color=C.TEAL, label="暗号")],
               fontsize=8.5, loc="upper right", ncol=2, frameon=False)
    fig.suptitle("中継で記録したバイト列：TLS 1.3 では、証明書も暗号の中に入る", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "tls-visible.svg")

    # 4. 信頼の鎖と、端末の確かめ（figlib）
    f = Fig(980, 410, "だれを信じるか：店の CA が署名した証明書だけを通す")
    f.box(330, 60, 220, 52, "店の CA（ca.crt）", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14, sub="両方が「信じる」と決めた")
    f.box(40, 190, 200, 52, "サーバーの証明書", fill=C.CORAL_L, stroke=C.CORAL, size=13, sub="orders.shop.test")
    f.arrow(380, 112, 160, 190, color=C.MUSTARD, label="署名")
    res = d["mtls"]["results"]
    stores = [("store-001", "期限内・許可", "store-001"), ("store-002", "期限切れ", "store-002"), ("store-009", "閉じた店", "store-009")]
    for k, (cn, sub, key) in enumerate(stores):
        x = 280 + k * 170
        f.box(x, 190, 150, 52, cn, fill=C.TEAL_L, stroke=C.TEAL, size=13, sub=sub)
        f.arrow(440, 112, x + 75, 190, color=C.MUSTARD)
        ok = res[key]["client"].startswith("OK")
        f.text(x + 75, 268, "通す" if ok else ("握手で拒否" if "EXPIRED" in res[key]["client"] else "アプリで拒否"),
               size=12.5, color=C.TEAL if ok else C.CORAL, weight="bold")
    f.box(800, 60, 150, 52, "知らない CA", fill=C.GRAY, stroke=C.GRAY_D, size=13)
    f.box(800, 190, 150, 52, "store-001 を名のる", fill=C.WHITE, stroke=C.GRAY_D, size=12, sub="知らない CA の署名")
    f.arrow(875, 112, 875, 190, color=C.GRAY_D)
    f.text(875, 268, "握手で拒否", size=12.5, color=C.CORAL, weight="bold")
    f.note(40, 310, 900, 76, "握手（TLS）が確かめる：署名の鎖が店の CA まで続くか・期限内か・名前（サーバーの場合）\nアプリ（H2 の authorize）が確かめる：その店に、今、注文を許すか（閉じた店を外す）\n証明書を出さない端末は、握手の途中で止められる（certificate required）", size=12.5)
    f.save(OUT / "tls-chain.svg", "店のCAが、サーバーと店の端末の証明書に署名している図。期限内の店だけが通り、期限切れと知らないCAは握手で、閉じた店はアプリで拒否される")


# ---------------------------------------------------------------- 004 HTTP/2 と HTTP/3
def l004():
    import statistics as st
    d = json.loads((ANS / "A01-NET-004/experiment/http2.json").read_text(encoding="utf-8"))
    loss = {r["loss"]: r["results"] for r in d["loss"]}

    # 1. 6本の接続と、1本の接続の多重化（figlib）
    f = Fig(980, 430, "HTTP/1.1 は接続を増やし、HTTP/2 は1本の接続にフレームを混ぜる")
    f.text(40, 70, "HTTP/1.1（6本の接続）", size=14, anchor="start", weight="bold")
    cols = [C.TEAL, C.CORAL, C.MUSTARD, C.TEAL_L, C.CORAL_L, C.MUSTARD_L]
    for k in range(6):
        y = 85 + k * 22
        f.rect(40, y, 400, 16, fill=C.WHITE, stroke=C.GRAY_D, rx=3)
        for j in range(3):
            f.rect(46 + j * 130, y + 2, 110, 12, fill=cols[k], stroke=cols[k], rx=2)
    f.text(240, 230, "1本に1枚ずつ。終わったら次を頼む", size=12, color=C.GRAY_D)
    f.text(520, 70, "HTTP/2（1本の接続）", size=14, anchor="start", weight="bold")
    f.rect(520, 140, 420, 26, fill=C.WHITE, stroke=C.GRAY_D, rx=3)
    for j in range(20):
        c = cols[j % 6]
        f.rect(524 + j * 20.6, 144, 18, 18, fill=c, stroke=c, rx=2)
    f.text(730, 190, "ストリームごとの DATA フレームを、順番に混ぜて送る", size=12, color=C.GRAY_D)
    f.text(40, 275, "フレームの頭（9バイト）", size=14, anchor="start", weight="bold")
    parts = [("長さ", 3, C.MUSTARD_L), ("種類", 1, C.TEAL_L), ("フラグ", 1, C.CORAL_L), ("ストリーム番号（31ビット）", 4, C.GRAY)]
    x = 40
    for name, n, col in parts:
        w = n * 70
        f.box(x, 290, w - 4, 44, name, fill=col, stroke=C.GRAY_D, size=12.5, sub=f"{n}バイト")
        x += w
    f.box(x, 290, 260, 44, "中身（長さの分）", fill=C.WHITE, stroke=C.GRAY_D, size=12.5)
    f.note(40, 355, 900, 50, "種類：0 DATA・1 HEADERS・4 SETTINGS・6 PING・7 GOAWAY・8 WINDOW_UPDATE　フラグ：END_STREAM（0x1）・END_HEADERS（0x4）\nヘッダーは HPACK で縮める（静的表の番号・前に送った名前の再利用・ハフマン符号）", size=12)
    f.save(OUT / "h2-frames.svg", "HTTP/1.1は6本の接続で1枚ずつ運び、HTTP/2は1本の接続にストリームごとのフレームを混ぜて運ぶことと、9バイトのフレームの頭の形を示す図")

    # 2. 1枚ずつ取り終えた時刻（matplotlib）
    plt = mpl_setup()

    def median_trial(trials):
        t = sorted(trials, key=lambda r: r["total"])
        return t[len(t) // 2]["done"]

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), sharey=True)
    styles = (("h1x6", "HTTP/1.1（6本）", C.GRAY_D), ("h2", "HTTP/2（混ぜて送る）", C.CORAL), ("h2fifo", "HTTP/2（1枚ずつ送る）", C.TEAL))
    for ax, p in ((axes[0], 0.0), (axes[1], 2.0)):
        for key, label, col in styles:
            done = median_trial(loss[p][key])
            ax.step(done, range(1, len(done) + 1), where="post", color=col, lw=2, label=label)
        ax.axhline(8, color=C.MUSTARD, lw=1, ls="--")
        ax.text(0.98, 4.5, "最初の画面（8枚）", fontsize=8.5, color=C.MUSTARD, ha="right", transform=ax.get_yaxis_transform())
        ax.set_xlabel("始めてからの時間（秒）")
        ax.set_title(f"往復100ミリ秒・損失{p:g}%", loc="left", fontsize=10.5)
    axes[0].set_ylabel("取り終えた画像の数")
    axes[0].legend(fontsize=8.5, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "h2-curves.svg")

    # 3. 損失と、全部そろうまで・最初の画面まで（matplotlib）
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4))
    ps = sorted(loss)
    for key, label, col in styles:
        axes[0].plot(ps, [st.median(t["total"] for t in loss[p][key]) for p in ps], "o-", color=col, lw=2, label=label)
        axes[1].plot(ps, [st.median(t["done"][7] for t in loss[p][key]) for p in ps], "o-", color=col, lw=2, label=label)
    axes[0].set_title("60枚が全部そろうまで（7回の真ん中）", loc="left", fontsize=10.5)
    axes[1].set_title("最初の画面（8枚）まで", loc="left", fontsize=10.5)
    for ax in axes:
        ax.set_xlabel("損失（%）")
        ax.set_ylabel("秒")
        ax.set_xticks(ps)
    axes[0].legend(fontsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "h2-loss.svg")

    # 4. 先頭の詰まり：TCP の上と QUIC の上（figlib）
    sim = d["sim"]["2"]
    f = Fig(980, 400, "1つのパケットが落ちたとき：TCP は全部を待たせ、QUIC はそのストリームだけを待たせる")
    seq = [0, 1, 2, 0, 1, 2, 0, 1, 2]
    names = ["A", "B", "C"]
    cc = [C.TEAL, C.CORAL, C.MUSTARD]
    for row, (title, mode) in enumerate((("HTTP/2（TCP の上）", "tcp"), ("HTTP/3（QUIC の上）", "quic"))):
        y = 85 + row * 140
        f.text(40, y - 12, title, size=14, anchor="start", weight="bold")
        for k, sidx in enumerate(seq):
            x = 40 + k * 70
            lost = k == 1
            if lost:
                f.rect(x, y, 56, 40, fill=C.WHITE, stroke=C.CORAL, rx=4, dash="4 3")
                f.text(x + 28, y + 26, "×", size=18, color=C.CORAL, weight="bold")
            else:
                wait = (mode == "tcp" and k > 1) or (mode == "quic" and sidx == 1 and k > 1)
                f.box(x, y, 56, 40, f"{names[sidx]}{k // 3 + 1}", fill=cc[sidx], stroke=cc[sidx], color=C.WHITE, size=13)
                if wait:
                    f.text(x + 28, y + 60, "待つ", size=11.5, color=C.CORAL)
        f.text(700, y + 26, "B1 が送り直されるまで", size=12.5, anchor="start", color=C.INK)
        f.text(700, y + 46, "A・B・C の全部が止まる" if mode == "tcp" else "B だけが止まる", size=12.5, anchor="start",
               color=C.CORAL, weight="bold")
    f.note(40, 345, 900, 40, f"シミュレーション（60ストリーム×20パケット・損失2%）：待たされたパケットは、TCP の上で平均{sim['rr'][0]:.0f}個、QUIC の上で平均{sim['rr'][1]:.0f}個（1200個のうち）", size=12.5)
    f.save(OUT / "h2-hol.svg", "ストリームA、B、Cのパケットのうち、B1が落ちた場合。TCPの上ではA、B、Cのすべてが待たされ、QUICの上ではBだけが待たされることを示す図")


# ---------------------------------------------------------------- 005 ロードバランサ
def l005():
    d = json.loads((ANS / "A01-NET-005/experiment/lb.json").read_text(encoding="utf-8"))

    # 1. L4 と L7（figlib）
    f = Fig(980, 420, "L4 は接続を振り分け、L7 はリクエストを振り分ける")
    ll = d["l4l7"]
    for i, (title, key, sub) in enumerate((("L4（TCP の接続ごと）", "l4", "中身は見ない。1本の接続は、ずっと同じ相手"),
                                           ("L7（HTTP のリクエストごと）", "l7", "中身を読み、1件ずつ選び直す"))):
        x0 = 30 + i * 485
        f.text(x0 + 220, 65, title, size=15, weight="bold")
        f.text(x0 + 220, 88, sub, size=12, color=C.GRAY_D)
        f.box(x0, 170, 110, 60, "アプリ", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="接続4本")
        f.box(x0 + 160, 170, 110, 60, "LB", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14)
        f.arrow(x0 + 110, 200, x0 + 160, 200, color=C.GRAY_D)
        tot = sum(ll[key]["by_backend"].values())
        for k, (b, n) in enumerate(sorted(ll[key]["by_backend"].items())):
            y = 115 + k * 75
            f.box(x0 + 330, y, 110, 50, f":{b}", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub=f"{n / tot:.0%}")
            f.arrow(x0 + 270, 200, x0 + 330, y + 25, color=C.TEAL, sw=1 + 5 * n / tot)
    f.note(30, 350, 920, 50, "L4：4本の接続を、3台に順番にわたしたので、1台目に2本。1本の接続の中のリクエストは、全部同じ相手に行く\nL7：リクエストごとに選ぶので、3台にほぼ同じ数。その代わり、HTTP を読むぶん、ロードバランサの仕事が多い", size=12)
    f.save(OUT / "lb-l4l7.svg", "L4のロードバランサは4本の接続を3台に振り分け、1台目に半分が集まる。L7はリクエストごとに選ぶので、3台がほぼ同じ数を受けることを示す図")

    # 2. 振り分け方と待ち時間（matplotlib）
    plt = mpl_setup()
    st = d["strategy"]
    names = [("rr-nopause", "順番\n（止まらない）"), ("rr", "順番"), ("random", "ランダム"), ("least", "接続の\n少ない順"), ("p2c", "2つ選んで\n少ないほう")]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.6), gridspec_kw={"width_ratios": [3, 2]})
    xs = range(len(names))
    for j, (q, col) in enumerate((("p50", C.GRAY), ("p95", C.MUSTARD), ("p99", C.CORAL))):
        axes[0].bar([x + (j - 1) * 0.26 for x in xs], [st[n]["result"][q] for n, _ in names], 0.26, color=col, label=q)
    axes[0].set_yscale("log")
    axes[0].set_yticks([10, 20, 50, 100, 200, 400], ["10", "20", "50", "100", "200", "400"])
    axes[0].minorticks_off()
    axes[0].set_xticks(list(xs), [lab for _, lab in names], fontsize=8.5)
    axes[0].set_ylabel("待ち時間（ミリ秒・対数）")
    axes[0].legend(fontsize=8.5)
    axes[0].set_title("3台のうち1台が、2秒ごとに0.4秒止まる", loc="left", fontsize=10.5)
    for j, n in enumerate(["rr", "least", "p2c"]):
        bb = st[n]["result"]["by_backend"]
        axes[1].bar([j - 0.25, j, j + 0.25], [bb["9001"], bb["9002"], bb["9003"]], 0.25,
                    color=[C.TEAL_L, C.TEAL_L, C.CORAL])
    axes[1].set_xticks([0, 1, 2], ["順番", "接続の少ない順", "2つ選んで"], fontsize=8.5)
    axes[1].set_ylabel("受けた件数（3000件のうち）")
    axes[1].set_title("止まる台（赤）に送った数", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "lb-strategy.svg")

    # 3. 1台が止まったとき（matplotlib）
    fig, ax = plt.subplots(figsize=(8.6, 3.2))
    for mode, label, col in (("nohealth", "確かめない", C.CORAL), ("health", "確かめる（能動＋返事の観察）", C.TEAL)):
        eps = {int(k): v for k, v in d["fail"][mode]["result"]["errors_per_sec"].items()}
        ax.plot(range(20), [eps.get(t, 0) for t in range(20)], "o-", color=col, lw=2, ms=4,
                label=f"{label}：失敗 {d['fail'][mode]['result']['errors']}件")
    ax.axvspan(4.5, 11.5, color=C.GRAY, alpha=0.35, lw=0)     # 負荷を始めてから止めるまでに約0.5秒ずれる
    ax.text(8, 46, "9002 が止まっている", ha="center", fontsize=9.5, color=C.GRAY_D)
    ax.set_xlabel("始めてからの秒")
    ax.set_ylabel("1秒あたりの失敗")
    ax.set_xticks(range(0, 20, 2))
    ax.legend(fontsize=9, loc="center right")
    ax.set_title("毎秒150件の注文の途中で、1台を7秒間止める", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "lb-fail.svg")


# ---------------------------------------------------------------- 006 DNS の深掘り
def l006():
    d = json.loads((ANS / "A01-NET-006/experiment/dns.json").read_text(encoding="utf-8"))

    # 1. 名前を引く流れとキャッシュ（figlib）
    f = Fig(980, 400, "答えは、通り道のあちこちで TTL のあいだ覚えられる")
    f.box(30, 120, 140, 70, "アプリ", fill=C.WHITE, stroke=C.GRAY_D, size=14, sub="OS のキャッシュ")
    f.box(300, 120, 200, 70, "キャッシュ DNS", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14, sub="プロバイダ・社内・1.1.1.1 など")
    f.box(640, 60, 300, 56, "ルート → .test → shop.test", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub="権威 DNS（答えの持ち主）")
    f.box(640, 200, 300, 56, "menu.shop.test A 10.0.0.5", fill=C.WHITE, stroke=C.TEAL, size=13, mono=True, sub="TTL 60（60秒まで覚えてよい）")
    f.arrow(170, 145, 300, 145, color=C.INK, label="問い合わせ")
    f.arrow(300, 170, 170, 170, color=C.TEAL, label="答え（残りの TTL）", label_dy=18)
    f.arrow(500, 135, 640, 95, color=C.INK)
    f.arrow(640, 228, 500, 175, color=C.TEAL)
    f.note(30, 290, 910, 80, "権威 DNS の中身を書きかえても、キャッシュ DNS は覚えている答えを TTL のあいだ返し続ける\nキャッシュは世界中にたくさんあり、覚えた時刻もばらばら。古い答えは「最大で TTL」残る\nない名前（NXDOMAIN）も、SOA の TTL と MINIMUM の小さいほうのあいだ覚えられる", size=12.5)
    f.save(OUT / "dns-flow.svg", "アプリからキャッシュDNSに問い合わせ、キャッシュDNSが権威DNSに聞く流れ。答えはTTLのあいだ覚えられ、書きかえても古い答えが残ることを示す図")

    # 2. キャッシュごとの、古い答えが残った時間（matplotlib）
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.6), gridspec_kw={"width_ratios": [3, 2]})
    for t, r in sorted(d["ttl"].items(), key=lambda kv: int(kv[0])):
        start = {k: v["start"] for k, v in r["watch"].items()}
        for k, st_ in r["stale"].items():
            axes[0].plot(int(t), st_, "o", color=C.TEAL, ms=7)
        axes[0].plot([int(t) - 3, int(t) + 3], [int(t), int(t)], color=C.CORAL, lw=2)
    axes[0].plot([], [], "o", color=C.TEAL, label="キャッシュ1つずつ（5つ）")
    axes[0].plot([], [], color=C.CORAL, lw=2, label="TTL（最大）")
    axes[0].set_xticks([5, 30, 60])
    axes[0].set_xlabel("TTL（秒）")
    axes[0].set_ylabel("書きかえてから、古い答えが\n返り続けた秒")
    axes[0].legend(fontsize=8.5, loc="upper left")
    axes[0].set_title("覚えた時刻しだいで、0〜TTL 秒", loc="left", fontsize=10.5)
    rows = [("TTL 5\nふつう", d["minttl"]["stale"]["normal"], C.TEAL),
            ("TTL 5\n最短120秒の\nキャッシュ", d["minttl"]["stale"]["min120"], C.CORAL),
            ("TTL 60→5\n先に下げた", d["lower"]["stale"], C.TEAL),
            ("ない名前を\n足した", d["negative"]["visible"] - d["negative"]["added"], C.MUSTARD)]
    axes[1].bar(range(len(rows)), [r[1] for r in rows], color=[r[2] for r in rows])
    for i, r in enumerate(rows):
        axes[1].text(i, r[1] + 2, f"{r[1]:.0f}秒" if r[1] >= 10 else f"{r[1]:.1f}秒", ha="center", fontsize=9)
    axes[1].set_xticks(range(len(rows)), [r[0] for r in rows], fontsize=8)
    axes[1].set_ylim(0, max(r[1] for r in rows) * 1.18)
    axes[1].set_ylabel("古い答えが返り続けた秒")
    axes[1].set_title("いろいろな場合", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "dns-ttl.svg")

    # 3. TTL 60 のときの5つのキャッシュの答え（matplotlib）
    r = d["ttl"]["60"]
    fig, ax = plt.subplots(figsize=(8.8, 2.9))
    for i, (k, v) in enumerate(sorted(r["watch"].items())):
        tl = [(v["start"] + t, a) for t, a in v["timeline"]]
        end = r["change"] + 60 + 6
        for j, (t, a) in enumerate(tl):
            t2 = tl[j + 1][0] if j + 1 < len(tl) else end
            ax.barh(i, t2 - t, left=t, color=C.GRAY if a == "10.0.0.5" else C.TEAL, edgecolor="white")
    ax.axvline(r["change"], color=C.CORAL, lw=2)
    ax.set_ylim(-1.3, 4.6)
    ax.text(r["change"] + 1, -0.95, "権威 DNS を書きかえた", color=C.CORAL, fontsize=9)
    ax.set_yticks(range(5), [f"キャッシュ{i + 1}" for i in range(5)])
    ax.set_xlabel("始めてからの秒")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C.GRAY, label="古い 10.0.0.5"), Patch(color=C.TEAL, label="新しい 10.0.0.9")],
              fontsize=8.5, loc="upper left", bbox_to_anchor=(1.01, 1))
    ax.set_title("TTL 60秒：キャッシュごとに、新しい答えに変わる時刻がばらばら", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "dns-timeline.svg")

    # 4. SPF・DKIM・DMARC（figlib）
    f = Fig(980, 380, "DMARC：SPF か DKIM のどちらかが pass し、しかも From のドメインとそろっていること")
    f.box(30, 70, 260, 90, "From: info@shop.test", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14, mono=True, sub="お客さまの画面に出る送り主")
    f.box(360, 60, 280, 60, "SPF：送った IP は許されている？", fill=C.TEAL_L, stroke=C.TEAL, size=12.5,
          sub="MAIL FROM のドメインの TXT を見る")
    f.box(360, 150, 280, 60, "DKIM：署名は正しい？", fill=C.TEAL_L, stroke=C.TEAL, size=12.5,
          sub="d= のドメインの公開鍵で確かめる")
    f.box(700, 100, 250, 70, "DMARC", fill=C.CORAL_L, stroke=C.CORAL, size=15, sub="_dmarc.shop.test の p= に従う")
    f.arrow(290, 100, 360, 90, color=C.GRAY_D)
    f.arrow(290, 130, 360, 180, color=C.GRAY_D)
    f.arrow(640, 90, 700, 125, color=C.TEAL)
    f.text(825, 90, "pass し、From とそろう？", size=11.5, color=C.TEAL, anchor="middle")
    f.arrow(640, 180, 700, 150, color=C.TEAL)
    f.note(30, 250, 920, 100, "そろう（relaxed）：組織のドメインが同じ。bounce.shop.test は shop.test とそろう\nそろわない：配信サービスが自分のドメイン（mailer.example）で MAIL FROM と DKIM の署名を付けると、\n　　　　　　SPF も DKIM も pass なのに、DMARC は fail（p=reject なら受け取りを断られる）\np=none（観察だけ）→ quarantine（迷惑メールへ）→ reject（断る）と、報告（rua）を見ながら強める", size=12.5)
    f.save(OUT / "dns-mail.svg", "Fromのドメインに対して、SPFとDKIMのどちらかがpassし、しかもドメインがそろっているとDMARCがpassになることを示す図")


# ---------------------------------------------------------------- 007 IPv6 と BGP
NODES = {  # (x の真ん中, y の真ん中, 名前)
    64496: (250, 60, "大手1"), 64498: (490, 60, "大手3"), 64497: (730, 60, "大手2"),
    64499: (95, 175, "ISP-A"), 64501: (260, 175, "地域1"), 64502: (430, 175, "地域2"),
    64503: (610, 175, "地域3"), 64500: (885, 175, "ISP-B"),
    64510: (490, 300, "お店"),
    64507: (95, 410, "利用者4"), 64504: (260, 410, "利用者1"), 64505: (430, 410, "利用者2"),
    64506: (610, 410, "利用者3"), 64511: (750, 410, "あやしい"), 64508: (885, 410, "利用者5"),
}


def draw_topo(f, links, ox=0, oy=0, k=1.0, fills=None, strokes=None, bold=(), size=12.5):
    def P(a):
        x, y, _ = NODES[a]
        return ox + x * k, oy + y * k
    for a, b, rel in links:
        (x1, y1), (x2, y2) = P(a), P(b)
        on = (a, b) in bold or (b, a) in bold
        col = C.CORAL if on else C.GRAY_D
        sw = 3.2 if on else 1.4
        if {a, b} == {64496, 64497}:
            top = oy + 22 * k
            f.path(f"M{x1},{y1 - 18 * k} C{x1},{top} {x2},{top} {x2},{y2 - 18 * k}", stroke=col, sw=sw, dash="6,4")
        elif {a, b} == {64499, 64500}:
            yy = oy + 232 * k
            f.path(f"M{x1},{y1 + 18 * k} L{x1},{yy} L{x2},{yy} L{x2},{y2 + 18 * k}", stroke=col, sw=sw, dash="6,4")
        else:
            f.line(x1, y1, x2, y2, color=col, sw=sw, dash="6,4" if rel == "peer" else None)
    w, h = 92 * k, 36 * k
    for a, (x, y, name) in NODES.items():
        fill = (fills or {}).get(a, C.WHITE)
        st = (strokes or {}).get(a, C.TEAL)
        f.box(ox + x * k - w / 2, oy + y * k - h / 2, w, h, name, fill=fill, stroke=st, size=size * k)


def l007():
    d = json.loads((ANS / "A01-NET-007/experiment/bgp.json").read_text(encoding="utf-8"))
    topo = json.loads((ROOT / "1-workspace/03-net/07-ipv6-bgp/topology.json").read_text(encoding="utf-8"))
    links = topo["links"]

    # 1. アドレスの設計（figlib）
    f = Fig(980, 330, "2001:db8:4b00:c03::25 を、128ビットの役割で分ける")
    parts = [("2001:0db8:4b00", "会社（/48）", "ISP や登録機関から受け取る", 48, C.TEAL_L, C.TEAL),
             ("0c", "店（8ビット）", "0〜255 店", 8, C.MUSTARD_L, C.MUSTARD),
             ("03", "用途（8ビット）", "1 レジ・2 スタッフ\n3 お客さま Wi-Fi・4 機器", 8, C.CORAL_L, C.CORAL),
             ("0000:0000:0000:0025", "インターフェース ID（64ビット）", "機器が自分で決める（SLAAC）\nか、DHCPv6 などで配る", 64, C.WHITE, C.GRAY_D)]
    x = 40
    for (val, name, sub, bits, fill, st), w in zip(parts, (330, 150, 170, 250)):
        f.box(x, 70, w - 6, 60, val, fill=fill, stroke=st, size=15, mono=True)
        f.text(x + (w - 6) / 2, 152, name, size=12.5, weight="bold")
        for i, line in enumerate(sub.split("\n")):
            f.text(x + (w - 6) / 2, 172 + i * 17, line, size=11.5, color=C.GRAY_D)
        x += w
    f.note(40, 230, 900, 72, "店の /56 は 256 個の /64（用途）を持てる。用途の /64 は、どれも機器が自分でアドレスを決められる大きさ\n/64 より細かく分けると、機器が自分でアドレスを決めるしくみ（SLAAC）が使えない\n2001:db8::/32 は、説明に使うために取っておかれたアドレス", size=12.5)
    f.save(OUT / "v6-plan.svg", "IPv6アドレスの128ビットを、会社の48ビット、店の8ビット、用途の8ビット、インターフェースIDの64ビットに分ける設計を示す図")

    # 2. 練習用のインターネット（figlib）
    f = Fig(980, 560, "練習用のインターネット：利用者3 からお店への道")
    path = d["sim"]["normal"]["before"]["64506"]["path"]
    bold = list(zip(path, path[1:]))
    fills = {a: C.TEAL_L for a in path}
    fills[64510] = C.MUSTARD_L
    draw_topo(f, links, oy=60, fills=fills, bold=bold)
    f.line(40, 528, 80, 528, color=C.GRAY_D)
    f.text(88, 532, "上流とお客さん（お金を払ってつなぐ）", size=11.5, anchor="start")
    f.line(400, 528, 440, 528, color=C.GRAY_D, dash="6,4")
    f.text(448, 532, "ピア（お互いのお客さんの分だけ交換）", size=11.5, anchor="start")
    f.save(OUT / "bgp-topo.svg", "大手3社、ISP、地域の会社、利用者、2本の回線を持つお店がつながった練習用のインターネット。利用者3からお店へは、地域3、大手3、大手1、ISP-Aを通る")

    # 3. 線が切れたとき（matplotlib）
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(8.4, 3.2))
    for key, label, col in (("fail_a", "お店と ISP-A の線が切れた", C.CORAL), ("fail_b", "お店と ISP-B の線が切れた", C.TEAL)):
        h = d["sim"][key]["fail"]["history"]
        ax.plot([x["round"] for x in h], [x["unreachable"] for x in h], "o-", color=col, lw=2, label=label)
        for x in h:
            if x["unreachable"]:
                ax.text(x["round"] + 0.08, x["unreachable"] + 0.3, str(x["unreachable"]), color=col, fontsize=9)
    ax.set_xlabel("線が切れてからのラウンド（経路を1回伝え合うごと）")
    ax.set_ylabel("お店に届かない AS の数\n（全部で15）")
    ax.set_ylim(0, 10.5)
    ax.legend(fontsize=9)
    ax.set_title("2本の回線なら、残りの1本の道に切り替わる。切り替わるまでは届かない", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "bgp-fail.svg")

    # 4. 乗っ取り（figlib、2つ並べる）
    f = Fig(980, 360, "あやしい AS が、お店の接頭辞を出したら")
    for i, key in enumerate(("hijack48", "hijack49")):
        after = d["sim"][key]["hijack"]["after"]
        fills = {int(a): (C.CORAL_L if v["to"] == "あやしい AS" else C.TEAL_L) for a, v in after.items()}
        strokes = {int(a): (C.CORAL if v["to"] == "あやしい AS" else C.TEAL) for a, v in after.items()}
        ox = 20 + i * 490
        draw_topo(f, links, ox=ox, oy=60, k=0.49, fills=fills, strokes=strokes, size=14)
        n = sum(v["to"] == "あやしい AS" for v in after.values()) - 1
        title = ["同じ /48 を出す", "もっと細かい /49 を2つ出す"][i]
        f.text(ox + 235, 300, title, size=13, weight="bold")
        f.text(ox + 235, 320, f"あやしい AS へ行く AS：{n}（ほかの14のうち）", size=12.5)
    f.text(490, 348, "赤：あやしい AS へ行く　青：お店へ行く", size=11.5, color=C.GRAY_D)
    f.save(OUT / "bgp-hijack.svg", "あやしいASがお店と同じ/48を出すと、近くの3つのASだけがあやしいASへ行く。もっと細かい/49を出すと、お店自身を含む全部のASがあやしいASへ行くことを示す図")

    # 5. 本物の道の長さ（matplotlib）
    fig, ax = plt.subplots(figsize=(8.0, 3.0))
    width = 0.38
    for i, (pfx, col) in enumerate((("1.1.1.0/24", C.TEAL), ("2606:4700:4700::/48", C.MUSTARD))):
        r = d["real"][pfx]
        L = {int(k): v for k, v in r["length"].items()}
        xs = sorted(L)
        tot = sum(L.values())
        ax.bar([x + (i - 0.5) * width for x in xs], [L[x] / tot * 100 for x in xs], width, color=col,
               label=f"{pfx}（{tot} 本の道）")
        for x in xs:
            lab = f"{L[x] / tot * 100:.0f}%" if L[x] / tot >= 0.005 else f"{L[x]}本"
            ax.text(x + (i - 0.5) * width, L[x] / tot * 100 + 1.5, lab, ha="center", fontsize=8.5)
    ax.set_xticks([1, 2, 3, 4])
    ax.set_xlabel("道の長さ（AS の数。出している AS を含む）")
    ax.set_ylabel("割合（%）")
    ax.set_ylim(0, 100)
    ax.legend(fontsize=8.5)
    ax.set_title("世界の経路収集装置から見た道：ほとんどが2つ（隣がもう出している AS）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "bgp-real.svg")


# ---------------------------------------------------------------- 008 レビュー：通信の障害
def l008():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mtudiag", ANS / "A01-NET-008/mtudiag.py")
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    d = json.loads((ANS / "A01-NET-008/experiment/incident.json").read_text(encoding="utf-8"))

    # 1. 練習用のネットワーク（figlib）
    f = Fig(980, 360, "本店と3つの店（練習用。コンテナの中のネットワーク名前空間）")
    f.box(30, 140, 130, 60, "本店 hq", fill=C.TEAL_L, stroke=C.TEAL, size=14, sub="メニューの API")
    f.box(230, 60, 110, 50, "r2a", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.box(230, 230, 110, 50, "r2b", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.box(560, 60, 110, 50, "r1a", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.box(560, 200, 110, 50, "r1b", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.box(780, 55, 160, 60, "store007", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="10.7.0.2")
    f.box(780, 195, 160, 60, "store012", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="10.12.0.2")
    f.box(780, 275, 160, 60, "store001", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="10.1.0.2")
    f.line(160, 160, 230, 85)
    f.line(160, 180, 230, 255)
    f.line(340, 85, 560, 85, color=C.CORAL, sw=4)
    f.text(450, 75, "VPN：MTU 1380", size=12, color=C.CORAL)
    f.line(340, 245, 560, 225, color=C.CORAL, sw=4)
    f.text(450, 222, "VPN：MTU 1380", size=12, color=C.CORAL)
    f.line(670, 85, 780, 85)
    f.line(670, 225, 780, 225)
    f.line(340, 265, 780, 305)
    f.text(560, 300, "VPN なし：MTU 1500", size=12, color=C.GRAY_D)
    f.save(OUT / "inc-topo.svg", "本店からr2aとVPNを通ってstore007へ、r2bとVPNを通ってstore012へ、r2bからVPNなしでstore001へつながる練習用のネットワーク。VPNの部分だけMTUが1380")

    # 2. 経路の MTU を知るしくみ（figlib）
    f = Fig(980, 400, "大きいパケットが通れないとき：ICMP が届けば小さくする。届かなければ、送り直し続ける")
    xs = {"hq": 110, "r2a": 420, "store": 820}
    for k, lab in (("hq", "送る側"), ("r2a", "VPN の入口のルーター"), ("store", "受け取る側")):
        f.box(xs[k] - 90, 50, 180, 44, lab, fill=C.TEAL_L if k == "hq" else C.WHITE, stroke=C.TEAL, size=13)
        f.line(xs[k], 94, xs[k], 380, color=C.GRAY, dash="4,4")
    f.arrow(110, 130, 410, 130, color=C.INK, label="1452バイト（DF：分けないで）")
    f.text(470, 135, "✕ 1380 より大きい", size=12, color=C.CORAL, anchor="start")
    f.arrow(410, 175, 120, 175, color=C.TEAL, label="ICMP：分けないと通れない（MTU 1380）")
    f.arrow(110, 215, 810, 215, color=C.TEAL, label="1380バイト以下に分けて送り直す → 届く")
    f.rect(60, 245, 860, 120, fill=C.CORAL_L, stroke=C.CORAL, dash="6,4")
    f.text(80, 270, "途中で ICMP が捨てられていると", size=13, color=C.CORAL, anchor="start", weight="bold")
    f.arrow(110, 300, 410, 300, color=C.INK, label="1452バイト")
    f.arrow(410, 335, 260, 335, color=C.CORAL, label="ICMP")
    f.text(250, 340, "✕ 捨てる", size=12, color=C.CORAL, anchor="end")
    f.text(470, 305, "送る側は理由を知らないまま、同じ大きさで送り直し続ける", size=12, anchor="start")
    f.save(OUT / "inc-pmtu.svg", "送る側の1452バイトのパケットはMTU 1380のVPNを通れない。ICMPで知らされれば小さくして送り直すが、ICMPが捨てられると同じ大きさで送り直し続けることを示す図")

    # 3. 本店で記録した、1つの接続（matplotlib）
    fr = M.read_frames(ROOT / "1-workspace/03-net/08-incident/incident/hq-a0.pcap")
    conns = {}
    for t, fb, _o in fr:
        p = M.parse(fb)
        if p and p["proto"] == "tcp":
            port = p["dport"] if p["sport"] == 8080 else p["sport"]
            conns.setdefault(port, []).append((t, p))
    conn = next(v for v in conns.values() if any(p["sport"] == 8080 and p["total"] >= 1400 for _t, p in v))
    t0 = conn[0][0]
    big = [(t - t0) for t, p in conn if p["sport"] == 8080 and p["total"] >= 1400]
    fin = next(t - t0 for t, p in conn if p["src"].startswith("10.7") and "F" in p["flags"])
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(8.8, 2.6))
    ax.scatter(big, [1] * len(big), s=70, color=C.CORAL, zorder=3, label="1452バイトのパケット（同じ中身）")
    early = [t for t in big if t < 1]
    for t in big:
        if t >= 1:
            ax.text(t, 1.13, f"{t:.1f}", ha="center", fontsize=8)
    ax.text(0, 0.88, "最初の3回：" + "・".join(f"{t:.1f}" for t in early) + "秒", ha="left", fontsize=8)
    ax.axvline(fin, color=C.TEAL, lw=2)
    ax.text(fin + 0.3, 0.7, f"レジがあきらめて閉じる（{fin:.1f}秒）", color=C.TEAL, fontsize=9)
    ax.set_yticks([])
    ax.set_ylim(0.6, 1.35)
    ax.set_xlabel("接続を始めてからの秒（本店で記録した pcap）")
    ax.legend(fontsize=8.5, loc="upper right")
    ax.set_title("1400バイトのメニュー：同じパケットを、間隔を倍にしながら送り直し続ける", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "inc-capture.svg")

    # 4. 直し方ごとの時間（matplotlib）
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    labels = {"icmp_off": "そのまま（ICMP を捨てる）", "icmp_on": "ICMP を通す", "mss1340": "店の MSS を1340に",
              "probe": "本店が MTU を探る（tcp_mtu_probing）"}
    cols = {"icmp_off": C.CORAL, "icmp_on": C.TEAL, "mss1340": C.MUSTARD, "probe": C.GRAY_D}
    sizes = [1300, 1400, 6000, 80000]
    w = 0.2
    for i, k in enumerate(("icmp_off", "icmp_on", "mss1340", "probe")):
        rows = [r for r in d[k] if not r.get("second")]
        vals = [r["s"] * 1000 for r in rows]
        xs_ = [j + (i - 1.5) * w for j in range(len(sizes))]
        ax.bar(xs_, vals, w, color=cols[k], label=labels[k])
        for x, r in zip(xs_, rows):
            if not r["ok"]:
                ax.text(x, r["s"] * 1000 * 1.15, "失敗", ha="center", fontsize=8, color=C.CORAL)
    ax.set_yscale("log")
    ax.set_yticks([10, 100, 1000, 10000, 60000], ["10ミリ秒", "0.1秒", "1秒", "10秒", "60秒"])
    ax.set_ylim(5, 150000)
    ax.set_xticks(range(len(sizes)), [f"{s}バイト" for s in sizes])
    ax.set_ylabel("メニューを受け取るまで")
    ax.legend(fontsize=8, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.17))
    ax.set_title("store007：直し方ごとの、受け取るまでの時間（60秒であきらめる）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "inc-fix.svg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
