"""06章の図を作る。 python 2-materials/tools/figs/ch06.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/06-web/img"
ANS = ROOT / "2-materials/answers/advanced/web"


# ---------------------------------------------------------------- 002 HTTP キャッシュと CDN
def l002():
    d = json.loads((ANS / "A01-WEB-002/experiment/cache.json").read_text(encoding="utf-8"))

    # 1. エッジでの判断（figlib）
    f = Fig(980, 420, "エッジ（CDN の入口）は、しまってある返事を使えるかを、毎回決める")
    f.box(30, 170, 120, 60, "店のアプリ", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13)
    f.box(220, 60, 300, 300, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(370, 88, "エッジ（近くにある）", size=14, weight="bold")
    f.box(250, 110, 240, 44, "しまってある？", fill=C.WHITE, stroke=C.TEAL, size=12.5)
    f.box(250, 180, 240, 44, "まだ新しい？（年齢＜新しさの長さ）", fill=C.WHITE, stroke=C.TEAL, size=12)
    f.box(250, 250, 240, 44, "本店に確かめる（If-None-Match）", fill=C.WHITE, stroke=C.TEAL, size=12)
    f.box(780, 170, 170, 60, "本店（遠い）", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="毎回 100 ミリ秒")
    f.arrow(150, 200, 220, 200, color=C.INK)
    f.arrow(370, 154, 370, 180, color=C.GRAY_D)
    f.arrow(370, 224, 370, 250, color=C.GRAY_D)
    f.text(380, 242, "いいえ", size=11, color=C.GRAY_D, anchor="start")
    rows = [("HIT", "新しい：そのまま返す（本店に行かない）", 145, C.TEAL),
            ("MISS", "しまっていない：本店から取ってしまう", 95, C.CORAL),
            ("REVALIDATED", "304：中身は同じ。しまったものを返す", 270, C.MUSTARD),
            ("EXPIRED", "200：新しい中身に入れかえる", 310, C.GRAY_D)]
    for name, txt, y, col in rows:
        f.text(545, y, name, size=12.5, color=col, anchor="start", weight="bold")
        f.text(545, y + 18, txt, size=11.5, anchor="start")
    f.arrow(490, 270, 780, 210, color=C.GRAY_D, dash="5,4")
    f.note(30, 375, 920, 34, "STALE（stale-while-revalidate）：古くても決めた秒数は返し、裏で本店に確かめる。BYPASS：しまってはいけない（no-store・private）", size=11.5)
    f.save(OUT / "cache-flow.svg", "店のアプリのリクエストに対し、エッジがしまってあるか、まだ新しいかを確かめ、HIT、MISS、REVALIDATED、EXPIREDのどれかで返す流れを示す図")

    # 2. 設定ごとの結果（matplotlib）
    plt = mpl_setup()
    keys = ["direct", "none", "nocache", "maxage", "swr"]
    labels = ["エッジなし", "何も\n書かない", "no-cache", "max-age", "max-age＋\nswr＋版の名前"]
    cols = [C.GRAY_D, C.CORAL, C.MUSTARD, C.TEAL, C.TEAL]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.5))
    vals = [d[k]["p50"] for k in keys]
    axes[0].bar(range(5), vals, color=cols)
    axes[0].set_yscale("log")
    axes[0].set_title("店が待った時間（p50、ミリ秒）", loc="left", fontsize=10)
    for i, v in enumerate(vals):
        axes[0].text(i, v * 1.15, f"{v:.0f}" if v >= 10 else f"{v:.1f}", ha="center", fontsize=8.5)
    axes[0].set_ylim(0.3, 400)
    vals = [d[k]["origin"]["bytes"] / 1e6 for k in keys]
    axes[1].bar(range(5), vals, color=cols)
    axes[1].set_yscale("log")
    axes[1].set_title("本店が送ったバイト（MB）", loc="left", fontsize=10)
    for i, v in enumerate(vals):
        axes[1].text(i, v * 1.15, f"{v:.1f}" if v < 10 else f"{v:.0f}", ha="center", fontsize=8.5)
    axes[1].set_ylim(0.2, 800)
    vals = [d[k]["stale_share"] * 100 for k in keys]
    axes[2].bar(range(5), vals, color=cols)
    axes[2].set_title("古いメニューを受け取った割合（%）", loc="left", fontsize=10)
    for i, v in enumerate(vals):
        axes[2].text(i, v + 2, f"{v:.0f}", ha="center", fontsize=8.5)
    axes[2].set_ylim(0, 100)
    for ax in axes:
        ax.set_xticks(range(5), labels, fontsize=7.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "cache-policies.svg")

    # 3. 本物の CDN の返事（figlib）
    f = Fig(980, 330, "本物の CDN の返事を読む（jsdelivr の jquery.min.js、3秒あけて2回）")
    rows = [("cache-control: public, max-age=31536000, s-maxage=31536000, immutable", "1年新しい。途中のキャッシュも1年。変わらないので確かめなくてよい"),
            ("etag: W/\"6b35-5b57b6add7dee6e5\"", "弱い ETag。古くなったら If-None-Match で確かめられる"),
            ("vary: Accept-Encoding", "圧縮のしかたごとに、別々にしまう"),
            ("age: 1835444 → 1835447", "しまってから約21日。2回目は3秒増えた（同じものを返している）"),
            ("x-cache: HIT, MISS / cf-cache-status: HIT", "いくつかのキャッシュを通っている。どれかで HIT した")]
    y = 70
    for hdr, exp in rows:
        f.box(30, y, 500, 38, hdr, fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True)
        f.text(550, y + 24, exp, size=12, anchor="start")
        y += 50
    f.save(OUT / "cache-headers.svg", "本物のCDNの返事のヘッダー。1年新しくて変わらないこと、弱いETag、Varyで圧縮ごとに分けること、Ageがしまってから約21日で3秒後に3増えたこと、いくつかのキャッシュを通っていることを示す図")



# ---------------------------------------------------------------- 003 API の設計
def l003():
    d = json.loads((ANS / "A01-WEB-003/experiment/api.json").read_text(encoding="utf-8"))

    # 1. やり直しで二重になる（figlib）
    f = Fig(980, 430, "返事が途中で消えると、レジは「届いたか」がわからない")
    for col, x0, title in ((0, 40, "冪等キーなし"), (1, 520, "冪等キーあり")):
        f.text(x0 + 200, 70, title, size=14, weight="bold", color=C.CORAL if col == 0 else C.TEAL)
        f.box(x0, 85, 110, 36, "レジ", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12.5)
        f.box(x0 + 300, 85, 110, 36, "本店", fill=C.WHITE, stroke=C.GRAY_D, size=12.5)
        f.line(x0 + 55, 121, x0 + 55, 400, color=C.GRAY, dash="4,4")
        f.line(x0 + 355, 121, x0 + 355, 400, color=C.GRAY, dash="4,4")
        k = "  キー=a1" if col else ""
        f.arrow(x0 + 55, 150, x0 + 355, 170, color=C.INK, label="注文 R001" + k, label_size=11)
        f.text(x0 + 345, 150, "注文1を作った", size=11, anchor="end", color=C.TEAL)
        f.arrow(x0 + 355, 205, x0 + 205, 225, color=C.CORAL, dash="5,4")
        f.text(x0 + 195, 232, "✕ 返事が消えた", size=11, anchor="end", color=C.CORAL)
        f.text(x0 + 60, 262, "待っても来ない → やり直す", size=11, anchor="start", color=C.GRAY_D)
        f.arrow(x0 + 55, 280, x0 + 355, 300, color=C.INK, label="注文 R001" + k, label_size=11)
        if col == 0:
            f.text(x0 + 345, 322, "注文2を作った（二重）", size=11, anchor="end", color=C.CORAL, weight="bold")
            f.arrow(x0 + 355, 335, x0 + 55, 355, color=C.INK, label="201 注文2", label_size=11)
        else:
            f.text(x0 + 345, 322, "a1 は済み → 前の返事", size=11, anchor="end", color=C.TEAL, weight="bold")
            f.arrow(x0 + 355, 335, x0 + 55, 355, color=C.INK, label="201 注文1（再送）", label_size=11)
    r0, r1 = d["retry"]["nokey"][0], d["retry"]["key"][0]
    f.note(40, 380, 900, 34, f"測った値（200件、返事を20%消す）：キーなしは二重の注文が{r0['server']['duplicates']}件。キーありは{r1['server']['duplicates']}件", size=12)
    f.save(OUT / "api-retry.svg", "返事が途中で消えたあと、レジがやり直す流れ。冪等キーがないと注文が二重にでき、冪等キーがあると前の返事が返ることを示す図")

    # 2. offset とカーソル（figlib）
    f = Fig(980, 380, "読んでいるあいだに新しい注文が入ると、offset ではページがずれる")
    f.text(40, 70, "1ページ目を読んだとき", size=12.5, anchor="start", weight="bold")
    f.text(520, 70, "新しい注文が2件入ったあと", size=12.5, anchor="start", weight="bold")
    ids = [12, 11, 10, 9, 8, 7, 6, 5]
    for i, v in enumerate(ids):
        fill = C.TEAL_L if i < 4 else C.WHITE
        f.box(40 + i * 56, 85, 50, 36, str(v), fill=fill, stroke=C.TEAL, size=12.5)
    f.text(140, 142, "1ページ目（offset 0、4件）", size=11, color=C.TEAL)
    ids2 = [14, 13] + ids
    for i, v in enumerate(ids2[:8]):
        fill = C.MUSTARD_L if i < 2 else (C.CORAL_L if 4 <= i < 6 else (C.TEAL_L if i >= 6 else C.WHITE))
        f.box(520 + i * 56, 85, 50, 36, str(v), fill=fill, stroke=C.GRAY_D, size=12.5)
    f.text(745, 142, "2ページ目（offset 4）＝10・9・8・7 → 10と9がまた出る", size=11, color=C.CORAL)
    f.line(40, 170, 940, 170, color=C.GRAY)
    f.text(40, 200, "カーソル：「最後に読んだ注文（9）より古いもの」を頼む", size=12.5, anchor="start", weight="bold")
    for i, v in enumerate(ids2[:8]):
        fill = C.MUSTARD_L if i < 2 else (C.TEAL_L if 6 <= i < 10 else C.WHITE)
        f.box(520 + i * 56, 215, 50, 36, str(v), fill=fill, stroke=C.GRAY_D, size=12.5)
    f.text(745, 272, "2ページ目＝8・7（と、その先）。新しい注文に影響されない", size=11, color=C.TEAL)
    f.box(40, 215, 400, 36, "cursor = {created: …, id: 9} を base64 で", fill=C.WHITE, stroke=C.TEAL, size=12, mono=True)
    po, pc = d["pages"]["offset"][0], d["pages"]["cursor"][0]
    f.note(40, 310, 900, 34, f"測った値（2000件を20件ずつ、読むあいだに追加と取り消し）：offset は重なり{po['duplicates']}件・読み落とし{po['missing']}件。カーソルは{pc['duplicates']}件・{pc['missing']}件", size=12)
    f.save(OUT / "api-paging.svg", "offsetでページ分けすると、新しい注文が入ったときに前のページの注文がまた出る。カーソルなら最後に読んだ注文の続きから読めることを示す図")

    # 3. 深いページ（matplotlib）
    plt = mpl_setup()
    rs = d["deep"]["results"]
    xs = [max(r["depth"], 1) for r in rs]
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    ax.plot(xs, [r["offset_ms"] for r in rs], "o-", color=C.CORAL, label="offset（OFFSET n）")
    ax.plot(xs, [r["cursor_ms"] for r in rs], "s-", color=C.TEAL, label="カーソル（WHERE (created, id) < …）")
    ax.set_xscale("log")
    ax.set_yscale("log")
    for r, x in zip(rs, xs):
        if r["depth"] >= 10000:
            ax.annotate(f"{r['offset_ms']:.1f} ms", (x, r["offset_ms"]), textcoords="offset points", xytext=(-8, 8), fontsize=8.5, ha="right")
    ax.set_xticks(xs, ["先頭", "1千", "1万", "10万", "50万", "\n100万"])
    ax.set_xlabel("何件目からのページか")
    ax.set_ylabel("1ページ（20件）を取る時間（ミリ秒）")
    ax.set_title(f"SQLite {d['deep']['sqlite']}、注文100万件：offset は深いほど遅い", loc="left", fontsize=10.5)
    ax.legend(fontsize=8.5, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "api-deep.svg")




# ---------------------------------------------------------------- 004 OAuth と OpenID Connect
def l004():
    d = json.loads((ANS / "A01-WEB-004/experiment/oauth.json").read_text(encoding="utf-8"))

    # 1. 認可コードフローと PKCE（figlib）
    f = Fig(980, 510, "認可コードフロー＋PKCE：パスワードはアプリに渡さない")
    cols = [(110, "ブラウザ", C.MUSTARD_L, C.MUSTARD), (370, "会員サイト（アプリ）", C.TEAL_L, C.TEAL),
            (640, "ログインのサービス", C.WHITE, C.GRAY_D), (870, "本店の API", C.WHITE, C.GRAY_D)]
    for x, name, fill, stroke in cols:
        f.box(x - 85, 60, 170, 40, name, fill=fill, stroke=stroke, size=12.5)
        f.line(x, 100, x, 485, color=C.GRAY, dash="4,4")
    steps = [
        (370, 110, 370, 130, "verifier を作り、challenge＝SHA256(verifier) を計算", None),
        (370, 150, 110, 165, "① ログインへ（challenge・state・nonce）", C.INK),
        (110, 185, 640, 200, "② ログインのサービスへ", C.INK),
        (640, 220, 640, 238, "本人がログインし、同意する（パスワードはここだけ）", None),
        (640, 255, 110, 270, "③ 戻り先へ（code・state）", C.INK),
        (110, 290, 370, 305, "④ code・state を渡す", C.INK),
        (370, 325, 640, 340, "⑤ code＋verifier を送る（裏の通信）", C.TEAL),
        (640, 360, 370, 375, "⑥ アクセストークン・ID トークン・リフレッシュトークン", C.TEAL),
        (370, 395, 370, 413, "state・ID トークンの署名・iss・aud・exp・nonce を確かめる", None),
        (370, 450, 870, 465, "⑦ アクセストークンで API を使う", C.INK),
    ]
    for x1, y1, x2, y2, label, col in steps:
        if col is None:
            f.text(x1 + 10 if x1 < 600 else x1 - 10, y2 + 2, label, size=11, color=C.GRAY_D,
                   anchor="start" if x1 < 600 else "middle")
        else:
            f.arrow(x1, y1, x2, y2, color=col, label=label, label_size=11)
    f.save(OUT / "oauth-flow.svg", "ブラウザ、会員サイト、ログインのサービス、本店のAPIのあいだの認可コードフロー。codeとverifierを裏の通信で送ってトークンを受け取り、確かめてからAPIを使う流れの図")

    # 2. 攻撃と結果（figlib の表）
    f = Fig(980, 430, "攻撃を試した結果：どの守りが、どの攻撃を止めたか")
    rows = [
        ("code を盗んでトークンに換える", "PKCE なし：攻撃者がトークンを得た", "PKCE あり：invalid_grant"),
        ("攻撃者の code を渡す（ログインのすり替え）", "state も PKCE もなし：mallory でログイン", "state を確かめる：はじく"),
        ("盗んだリフレッシュトークン", "使い回せる：20回中20回成功", "入れかえあり：一族ごと取り消し"),
        ("にせの ID トークン（none・HS256・書きかえ）", "真ん中を読むだけ：mallory", "署名と alg を確かめる：はじく"),
        ("ほかのアプリ用の ID トークン", "真ん中を読むだけ：bob", "aud を確かめる：はじく"),
        ("登録と少し違う戻り先", "前方一致：3つとも 302", "完全一致：3つとも 400"),
    ]
    f.text(40, 70, "攻撃", size=12.5, anchor="start", weight="bold")
    f.text(420, 70, "守りがないとき", size=12.5, anchor="start", weight="bold", color=C.CORAL)
    f.text(700, 70, "守りがあるとき", size=12.5, anchor="start", weight="bold", color=C.TEAL)
    y = 85
    for a, bad, good in rows:
        f.box(30, y, 370, 46, a, fill=C.WHITE, stroke=C.GRAY_D, size=11.5)
        f.box(410, y, 270, 46, bad, fill=C.CORAL_L, stroke=C.CORAL, size=11)
        f.box(690, y, 260, 46, good, fill=C.TEAL_L, stroke=C.TEAL, size=11)
        y += 55
    f.save(OUT / "oauth-attacks.svg", "6つの攻撃について、守りがないときは攻撃が通り、PKCE、state、リフレッシュトークンの入れかえ、署名とaudの確認、戻り先の完全一致で止まったことを示す表の図")

    # 3. JWT の中身（figlib）
    f = Fig(980, 360, "ID トークン（JWT）は、3つの部分を . でつないだもの")
    f.box(30, 70, 290, 46, "eyJhbGciOiJSUzI1NiIs…", fill=C.CORAL_L, stroke=C.CORAL, size=12, mono=True)
    f.text(325, 100, ".", size=20, weight="bold")
    f.box(335, 70, 330, 46, "eyJpc3MiOiJodHRwOi8v…", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12, mono=True)
    f.text(670, 100, ".", size=20, weight="bold")
    f.box(680, 70, 270, 46, "kq3Vb0xM…（256バイト）", fill=C.TEAL_L, stroke=C.TEAL, size=12, mono=True)
    f.box(30, 140, 290, 120, "", fill=C.WHITE, stroke=C.CORAL)
    for i, t in enumerate(['{"alg": "RS256",', ' "typ": "JWT",', ' "kid": "k-1e55d39e"}']):
        f.text(45, 168 + i * 24, t, size=12, anchor="start")
    f.box(335, 140, 330, 120, "", fill=C.WHITE, stroke=C.MUSTARD)
    for i, t in enumerate(['{"iss": "http://127.0.0.1:9000",', ' "sub": "alice", "aud": "shop-app",',
                           ' "iat": …, "exp": iat＋600,', ' "nonce": "n-Tnm8…"}']):
        f.text(350, 165 + i * 23, t, size=11.5, anchor="start")
    f.box(680, 140, 270, 120, "", fill=C.WHITE, stroke=C.TEAL)
    for i, t in enumerate(["前の2つ（base64url のまま）を", "SHA-256 にかけ、", "ログインのサービスの秘密鍵で署名", "→ 公開鍵（/jwks）で確かめる"]):
        f.text(695, 165 + i * 23, t, size=11.5, anchor="start")
    f.text(175, 280, "ヘッダー：アルゴリズムと鍵の名前", size=11.5, color=C.CORAL)
    f.text(500, 280, "中身：誰が・誰のために・いつまで", size=11.5, color=C.GRAY_D)
    f.text(815, 280, "署名", size=11.5, color=C.TEAL)
    f.note(30, 300, 920, 36, f"ヘッダーと中身は base64url なので、誰でも読める（暗号ではない）。確かめる速さ：1つ {d['verify_ms']} ミリ秒（標準ライブラリだけ）", size=12)
    f.save(OUT / "oauth-jwt.svg", "IDトークンがヘッダー、中身、署名の3つの部分を点でつないだものであることと、それぞれの中身を示す図")




# ---------------------------------------------------------------- 005 パスキーと多要素認証
def l005():
    d = json.loads((ANS / "A01-WEB-005/experiment/passkey.json").read_text(encoding="utf-8"))

    # 1. にせのサイトで何が起きるか（figlib）
    f = Fig(980, 400, "にせのサイトに誘われたとき：コードは渡ってしまい、パスキーは渡らない")
    f.box(30, 70, 150, 50, "利用者", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13)
    f.box(410, 70, 200, 50, "にせのサイト", fill=C.CORAL_L, stroke=C.CORAL, size=13, sub="shop-example.login.test")
    f.box(780, 70, 170, 50, "本物のサイト", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub="shop.example")
    rows = [
        ("パスワード", "入力 → そのまま本物へ", "攻撃者がログインできる", C.CORAL),
        ("認証アプリのコード", "入力 → 4秒後に本物へ", "攻撃者がログインできる（測った）", C.CORAL),
        ("パスキー", "ブラウザが断る／鍵がない", "origin が違うのではじく（測った）", C.TEAL),
    ]
    y = 160
    for name, mid, res, col in rows:
        f.text(105, y + 22, name, size=13, weight="bold")
        f.arrow(185, y + 18, 405, y + 18, color=C.INK)
        f.text(510, y + 10, mid, size=11.5, color=col)
        f.arrow(615, y + 18, 775, y + 18, color=col, dash="5,4" if col == C.TEAL else None)
        f.text(865, y + 44, res, size=11, color=col, weight="bold")
        y += 75
    f.note(30, 360, 920, 30, "人が見て打ちこむもの（パスワード・コード）は、どのサイトに打ったかを含まない。パスキーの署名には origin と rp_id が入る", size=11.5)
    f.save(OUT / "passkey-phish.svg", "にせのサイトに誘われたとき、パスワードと認証アプリのコードは本物のサイトへ渡されてログインされ、パスキーはブラウザが断るかoriginの違いではじかれることを示す図")

    # 2. 署名される中身（figlib）
    f = Fig(980, 330, "パスキーの署名は、authenticatorData と clientDataJSON の両方にかかる")
    parts = [("rpIdHash", "32", 230, C.TEAL_L, C.TEAL), ("flags", "1", 90, C.MUSTARD_L, C.MUSTARD),
             ("signCount", "4", 120, C.CORAL_L, C.CORAL), ("（登録のときだけ）鍵の番号・公開鍵", "可変", 300, C.WHITE, C.GRAY_D)]
    x = 40
    for name, size, w, fill, stroke in parts:
        f.box(x, 70, w, 46, name, fill=fill, stroke=stroke, size=11.5, sub=size + (" バイト" if size != "可変" else ""))
        x += w + 6
    f.text(40, 140, "authenticatorData（端末が作る）", size=11.5, anchor="start", color=C.GRAY_D)
    f.text(40, 165, "SHA-256(rp_id)・UP＝そこにいる・UV＝本人を確かめた・数は署名のたびに増える", size=11, anchor="start")
    f.box(40, 190, 560, 46, '{"type":"webauthn.get","challenge":"…","origin":"https://shop.example"}', fill=C.WHITE, stroke=C.GRAY_D, size=11, mono=True)
    f.text(40, 258, "clientDataJSON（ブラウザが作る。origin はページが決められない）", size=11.5, anchor="start", color=C.GRAY_D)
    f.box(660, 150, 290, 86, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(805, 175, "署名（ECDSA P-256、秘密鍵）", size=12, weight="bold")
    f.text(805, 198, "authenticatorData ‖", size=11)
    f.text(805, 220, "SHA-256(clientDataJSON)", size=11)
    f.arrow(600, 213, 660, 200, color=C.TEAL)
    f.arrow(780, 116, 800, 150, color=C.TEAL)
    f.note(40, 280, 910, 30, "サービスは、登録のときにもらった公開鍵で確かめる。秘密鍵は端末から出ない", size=11.5)
    f.save(OUT / "passkey-data.svg", "authenticatorDataのrpIdHash、flags、signCountと、clientDataJSONのtype、challenge、originに、まとめて署名がかかることを示す図")

    # 3. 総当たりと使い回し（matplotlib）
    plt = mpl_setup()
    import statistics
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
    for i, (k, lab, col) in enumerate((("brute_w1", "前後1区切り", C.TEAL), ("brute_w10", "前後10区切り", C.CORAL))):
        secs = [r["seconds"] / 60 for r in d[k]]
        a1.scatter(secs, [i] * len(secs), color=col, alpha=0.6, s=22)
        med = statistics.median(secs)
        a1.plot([med, med], [i - 0.25, i + 0.25], color=C.INK, lw=2)
        a1.text(med, i + 0.32, f"真ん中 {med:.0f} 分", ha="center", fontsize=8.5)
    n_lock = len(d["brute_lock100"])
    a1.scatter([0.3], [2], marker="x", color=C.INK)
    a1.text(0.38, 2.12, f"100回まちがえたら止める：{n_lock}回とも止まった（当たる見込み 0.03%）", fontsize=8.5)
    a1.set_xlim(0.2, 500)
    a1.set_xscale("log")
    a1.set_yticks([0, 1, 2], ["前後1区切り", "前後10区切り", "回数の制限"])
    a1.set_ylim(-0.6, 2.6)
    a1.set_xlabel("6桁のコードが当たるまで（分、1秒に100回、30回ずつ）")
    a1.set_title("回数を制限しないと、総当たりで当たる", loc="left", fontsize=10)
    st = d["stuffing"]
    a2.bar([0, 1], [st["password_only"], st["with_totp"]], color=[C.CORAL, C.TEAL])
    for x, v in ((0, st["password_only"]), (1, st["with_totp"])):
        a2.text(x, v + 8, str(v), ha="center", fontsize=9)
    a2.set_xticks([0, 1], ["パスワードだけ", "＋認証アプリ"])
    a2.set_ylim(0, 340)
    a2.set_title(f"もれたパスワードで{st['users']}人に試すと", loc="left", fontsize=10)
    a2.set_ylabel("乗っ取られた人数")
    fig.tight_layout()
    mpl_save(fig, OUT / "passkey-attacks.svg")




# ---------------------------------------------------------------- 006 リアルタイム通信
def l006():
    d = json.loads((ANS / "A01-WEB-006/experiment/realtime.json").read_text(encoding="utf-8"))
    cmp_ = {r["mode"]: r for r in d["compare"]}

    # 1. 4つの受け取り方（figlib の時間の線）
    f = Fig(980, 500, "知らせを受け取る4つのやり方：だれが、いつ話しかけるか")
    rows = [("ポーリング", "決まった間隔で聞く。来ていなくても聞く"),
            ("ロングポーリング", "聞いたら、知らせが出るまで返事を待たせる"),
            ("SSE", "1本の HTTP の返事を、ずっと流し続ける（本店 → 店だけ）"),
            ("WebSocket", "握手のあと、両方向にフレームを送り合う")]
    x0, x1 = 190, 940
    ev = [330, 560, 610, 830]  # 知らせが出た時刻（絵の上の位置）
    for i, (name, sub) in enumerate(rows):
        y = 95 + i * 92
        f.text(30, y + 4, name, size=13, anchor="start", weight="bold")
        f.text(30, y + 26, sub, size=10.5, anchor="start", color=C.GRAY_D)
        f.line(x0, y + 50, x1, y + 50, color=C.GRAY)
        for e in ev:
            f.text(e, y + 44, "★", size=11, color=C.MUSTARD)
        if i == 0:
            for t in range(x0 + 20, x1, 150):
                f.arrow(t, y + 62, t, y + 52, color=C.GRAY_D, sw=1.2)
                f.arrow(t + 12, y + 52, t + 12, y + 62, color=C.CORAL if any(t - 150 < e <= t for e in ev) else C.GRAY, sw=1.2)
        elif i == 1:
            for e in ev:
                f.arrow(e + 6, y + 52, e + 6, y + 64, color=C.TEAL, sw=1.4)
            f.text(560, y + 78, "返事のたびに聞き直す（リクエストの数＝知らせの数）", size=10, color=C.GRAY_D)
        elif i == 2:
            f.box(x0 + 4, y + 52, 40, 14, "", fill=C.TEAL_L, stroke=C.TEAL)
            for e in ev:
                f.arrow(e + 6, y + 52, e + 6, y + 64, color=C.TEAL, sw=1.4)
            f.text(560, y + 78, "data: … の行を、1本の返事の中で送る", size=10, color=C.GRAY_D)
        else:
            f.box(x0 + 4, y + 52, 40, 14, "", fill=C.TEAL_L, stroke=C.TEAL)
            for e in ev:
                f.arrow(e + 6, y + 52, e + 6, y + 64, color=C.TEAL, sw=1.4)
            f.arrow(720, y + 64, 720, y + 52, color=C.MUSTARD, sw=1.4)
            f.text(560, y + 78, "店からも送れる（黄色）。ping／pong で生きているか確かめる", size=10, color=C.GRAY_D)
    f.text(x0, 482, "★＝厨房で状況が変わった　↓＝本店から店へ　↑＝店から本店へ", size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "realtime-ways.svg", "ポーリング、ロングポーリング、SSE、WebSocketの4つのやり方で、知らせが出た時刻と、店と本店のやり取りの時刻を、時間の線の上に並べた図")

    # 2. WebSocket のフレーム（figlib）
    f = Fig(980, 380, "WebSocket の握手とフレーム（RFC 6455 の例の値）")
    f.box(30, 60, 440, 80, "", fill=C.WHITE, stroke=C.GRAY_D)
    f.text(45, 85, "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==", size=11, anchor="start")
    f.text(45, 108, "＋ 258EAFA5-E914-47DA-95CA-C5AB0DC85B11", size=11, anchor="start", color=C.GRAY_D)
    f.text(45, 130, "→ SHA-1 → base64", size=11, anchor="start", color=C.GRAY_D)
    f.box(530, 60, 420, 80, "", fill=C.TEAL_L, stroke=C.TEAL)
    f.text(545, 90, "101 Switching Protocols", size=12, anchor="start", weight="bold")
    f.text(545, 118, "Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=", size=11, anchor="start")
    f.arrow(470, 100, 530, 100, color=C.TEAL)
    cells = [("FIN", 1, C.MUSTARD_L), ("RSV", 3, C.WHITE), ("opcode", 4, C.CORAL_L), ("MASK", 1, C.MUSTARD_L),
             ("長さ", 7, C.TEAL_L), ("長さのつづき（2か8バイト）", 0, C.WHITE),
             ("マスクの鍵 4バイト", 0, C.MUSTARD_L), ("中身", 0, C.TEAL_L)]
    x = 30
    widths = [60, 70, 90, 60, 90, 250, 150, 110]
    for (name, bits, fill), w in zip(cells, widths):
        f.box(x, 190, w - 4, 50, name, fill=fill, stroke=C.GRAY_D, size=10.5, sub=f"{bits}ビット" if bits else None)
        x += w
    f.text(30, 262, "長さ：0〜125ならそのまま、126なら次の2バイト、127なら次の8バイトが長さ。制御フレーム（close・ping・pong）は125バイトまで、分けない", size=10.5, anchor="start")
    f.text(30, 282, "例：81 85 37fa213d 7f9f4d5158 ＝ FIN・テキスト・マスクあり・5バイト・鍵・「Hello」をマスクしたもの", size=10.5, anchor="start")
    f.note(30, 310, 920, 44, "店が送るフレームは必ずマスクし、本店はマスクしない。マスクのないフレームが店から来たら、本店は接続を閉じる", size=11.5)
    f.save(OUT / "realtime-frame.svg", "WebSocketの握手でSec-WebSocket-KeyからSec-WebSocket-Acceptを作る流れと、FIN、RSV、opcode、MASK、長さ、マスクの鍵、中身の並びを示す図")

    # 3. 測った結果（matplotlib）
    plt = mpl_setup()
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.5))
    names = ["poll", "longpoll", "sse", "ws"]
    labels = ["ポーリング\n(2秒)", "ロング\nポーリング", "SSE", "WebSocket"]
    cols = [C.CORAL, C.MUSTARD, C.TEAL, C.TEAL]
    a = axs[0]
    vals = [cmp_[n]["p50"] for n in names]
    a.bar(range(4), vals, color=cols)
    a.set_yscale("log")
    for i, v in enumerate(vals):
        a.text(i, v * 1.15, f"{v:g}", ha="center", fontsize=8.5)
    a.set_xticks(range(4), labels, fontsize=8.5)
    a.set_ylim(1, 5000)
    a.set_title("届くまで（真ん中、ミリ秒）", loc="left", fontsize=10)
    a = axs[1]
    vals = [cmp_[n]["requests"] for n in names]
    a.bar(range(4), vals, color=cols)
    for i, v in enumerate(vals):
        a.text(i, v + 40, str(v), ha="center", fontsize=8.5)
    a.set_xticks(range(4), labels, fontsize=8.5)
    a.set_ylim(0, 2800)
    a.set_title("リクエストの数（50店・20秒）", loc="left", fontsize=10)
    a = axs[2]
    cut = d["cut"]
    vals = [r["missed"] for r in cut]
    a.bar(range(4), vals, color=[C.TEAL, C.CORAL, C.TEAL, C.CORAL])
    for i, v in enumerate(vals):
        a.text(i, v + 8, str(v), ha="center", fontsize=8.5)
    a.set_xticks(range(4), ["SSE\n続きから", "SSE\n今から", "WS\n続きから", "WS\n今から"], fontsize=8.5)
    a.set_ylim(0, 420)
    a.set_title("4秒ごとに切れると：取りこぼし", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "realtime-results.svg")




# ---------------------------------------------------------------- 001 ブラウザの中で起きること
def l001():
    d = json.loads((ANS / "A01-WEB-001/experiment/browser.json").read_text(encoding="utf-8"))

    # 1. 描画までの道のり（figlib）
    f = Fig(980, 380, "ブラウザが画面を描くまで：CSS と、属性なしの script が止める")
    f.box(30, 70, 140, 50, "HTML", fill=C.WHITE, stroke=C.GRAY_D, size=13)
    f.box(30, 190, 140, 50, "CSS", fill=C.CORAL_L, stroke=C.CORAL, size=13)
    f.box(240, 70, 140, 50, "DOM", fill=C.TEAL_L, stroke=C.TEAL, size=13)
    f.box(240, 190, 140, 50, "CSSOM", fill=C.TEAL_L, stroke=C.TEAL, size=13)
    f.box(450, 130, 150, 50, "レンダーツリー", fill=C.TEAL_L, stroke=C.TEAL, size=13)
    f.box(650, 130, 120, 50, "レイアウト", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="大きさと位置")
    f.box(820, 130, 120, 50, "ペイント", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="画素を描く")
    f.arrow(170, 95, 240, 95)
    f.arrow(170, 215, 240, 215)
    f.arrow(380, 95, 450, 145)
    f.arrow(380, 215, 450, 165)
    f.arrow(600, 155, 650, 155)
    f.arrow(770, 155, 820, 155)
    f.box(200, 280, 380, 46, "script（属性なし）：読み終えて動くまで、HTML を読むのを止める", fill=C.CORAL_L, stroke=C.CORAL, size=11)
    f.arrow(320, 280, 310, 122, color=C.CORAL, dash="5,4")
    f.box(600, 280, 340, 46, "defer：読み終えてから順に動く ／ async：届いたら動く", fill=C.WHITE, stroke=C.GRAY_D, size=11)
    f.text(105, 262, "描画を止める", size=11, color=C.CORAL, weight="bold")
    f.note(30, 340, 910, 30, "CSS が全部そろうまで、ブラウザは画面を描かない（MDN）。LCP は、いちばん大きい画像や文字のかたまりが描かれた時刻", size=11)
    f.save(OUT / "browser-pipeline.svg", "HTMLからDOM、CSSからCSSOMを作り、合わせたレンダーツリーからレイアウトとペイントへ進む流れと、属性なしのscriptがHTMLの読みこみを止め、CSSが描画を止めることを示す図")

    # 2. script の読み方を測った（matplotlib）
    plt = mpl_setup()
    rb = d["render_blocking"]
    rows = [("属性なし", rb["js=blocking&js_delay=2000"]), ("defer", rb["js=defer&js_delay=2000"]),
            ("async", rb["js=async&js_delay=2000"])]
    fig, ax = plt.subplots(figsize=(9.5, 3.3))
    for i, (name, r) in enumerate(rows):
        end = r["app.js"][1]
        ax.barh(i, end, left=0, height=0.32, color=C.GRAY, label="app.js を取ってくる" if i == 0 else None)
        ax.plot([r["domInteractive"]] * 2, [i - 0.3, i + 0.3], color=C.TEAL, lw=3, label="HTML を読み終えた" if i == 0 else None)
        ax.plot([r["DOMContentLoaded"]] * 2, [i - 0.3, i + 0.3], color=C.CORAL, lw=3, ls=":",
                label="DOMContentLoaded" if i == 0 else None)
        ax.text(2150, i, f"読み終え {r['domInteractive']} ms ／ DCL {r['DOMContentLoaded']} ms ／ {r['app.js'][0]}",
                va="center", fontsize=8.5)
    ax.set_yticks(range(3), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 3600)
    ax.set_xlabel("ページを開いてから（ミリ秒）。app.js を2秒遅らせた")
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.3), ncol=3, fontsize=8, frameon=False)
    ax.set_title("script の読み方で、HTML を読み終える時刻が変わる（ブラウザで測った）", loc="left", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "browser-scripts.svg")

    # 3. レイアウトのずれ（figlib）
    f = Fig(980, 360, "レイアウトのずれの値＝ずれた範囲の割合 × ずれた距離の割合")
    f.box(40, 70, 200, 200, "", fill=C.WHITE, stroke=C.GRAY_D)
    f.box(40, 70, 200, 100, "前", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.box(300, 70, 200, 200, "", fill=C.WHITE, stroke=C.GRAY_D)
    f.box(300, 70, 200, 50, "", fill=C.GRAY, stroke=C.GRAY)
    f.box(300, 120, 200, 100, "後", fill=C.TEAL_L, stroke=C.TEAL, size=12)
    f.arrow(250, 170, 290, 170)
    f.text(270, 300, "範囲：前と後を合わせて画面の75%　距離：画面の25%", size=11)
    f.text(270, 322, "0.75 × 0.25 ＝ 0.1875（web.dev の例）", size=11.5, weight="bold")
    shifts = d["cls"]["banner=1200&img=800&size=no"]["shifts"]
    x0, x1, y = 580, 950, 200
    f.line(x0, y, x1, y, color=C.GRAY_D)
    for t in (0, 1000, 2000):
        f.text(x0 + t * (x1 - x0) / 2000, y + 22, f"{t / 1000:.0f}秒", size=10, color=C.GRAY_D)
    for t, v in shifts:
        h = v * 500
        f.box(x0 + t * (x1 - x0) / 2000 - 6, y - h, 12, max(h, 1), "", fill=C.CORAL, stroke=C.CORAL)
    f.text(x0 + 834 * (x1 - x0) / 2000, y - 70, "写真に大きさがない 0.105", size=10)
    f.text(x0 + 1218 * (x1 - x0) / 2000, y - 92, "お知らせの帯 0.144", size=10)
    f.box(x0 + 822 * (x1 - x0) / 2000 - 10, y + 32, (1218 - 822) * (x1 - x0) / 2000 + 20, 18, "", fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(765, y + 72, "1秒未満の間なので同じまとまり → CLS 0.250", size=11, weight="bold")
    f.text(765, 80, "ブラウザで測ったずれ（1024×768）", size=11, color=C.GRAY_D)
    f.save(OUT / "browser-cls.svg", "要素が画面の上半分から25%下へずれる例で、範囲の割合0.75と距離の割合0.25をかけて0.1875になることと、ブラウザで測った2つのずれが1秒未満の間で同じまとまりになり、CLSが0.250になったことを示す図")




# ---------------------------------------------------------------- 007 画面を部品に分ける
def l007():
    vd = json.loads((ANS / "A01-WEB-007/experiment/vdom.json").read_text(encoding="utf-8"))

    # 1. 型を共有する流れ
    f = Fig(1000, 440, "API の項目名が変わったとき、どこで気づけるか（TypeScript 7.1.2 で確かめた）")
    f.box(30, 70, 170, 70, "menu.v2.schema", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12, sub="price → priceYen")
    f.arrow(202, 105, 262, 105, label="gen_types", label_size=10)
    f.box(264, 70, 150, 70, "api.ts", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="MenuItem の型")
    f.arrow(416, 92, 476, 92)
    f.rect(478, 60, 490, 150, fill=C.TEAL_L, stroke=C.TEAL, rx=8)
    f.text(494, 84, "型を共有した部品（components.ts）", size=12, anchor="start", weight="bold", color=C.TEAL)
    f.text(494, 112, "tsc：components.ts(14,86) error TS2339", size=10.5, anchor="start", mono=True)
    f.text(494, 132, "Property 'price' does not exist on type 'MenuItem'", size=10.5, anchor="start", mono=True)
    f.text(494, 160, "→ 動かす前に、直す場所が 1 か所と分かる", size=11, anchor="start", color=C.TEAL)
    f.text(494, 186, "直したあと：ブレンド 420円", size=11, anchor="start", mono=True)
    f.rect(478, 230, 490, 150, fill=C.CORAL_L, stroke=C.CORAL, rx=8)
    f.text(494, 254, "山田さんの部品（型を書き写して any）", size=12, anchor="start", weight="bold", color=C.CORAL)
    f.text(494, 282, "tsc：誤りなし", size=10.5, anchor="start", mono=True)
    f.text(494, 310, "→ 動かすと：ブレンド undefined円", size=11, anchor="start", color=C.CORAL, mono=True)
    f.text(494, 336, "→ 名前の <b> がそのまま HTML に入る", size=11, anchor="start", color=C.CORAL)
    f.text(494, 360, "（any は型の確かめを止める）", size=10.5, anchor="start", color=C.GRAY_D)
    f.arrow(416, 118, 476, 300, dash="4,4")
    f.note(30, 230, 400, 120, "型を schema から作り、画面とサーバーで同じものを使う。\n項目名が変わると、tsc が使っている場所を\nすべて教えてくれる。\nany や書き写した型は、この知らせを消す", size=11)
    f.save(OUT / "comp-types.svg", "schemaから作った型を使う部品は、項目名の変更をtscが動かす前に知らせた。anyを使った山田さんの部品は誤りが出ず、動かすとundefined円と表示した")

    # 2. key のあり・なし
    f = Fig(1000, 380, "メニュー 100 行の並べかえで、画面に出す操作の数（自分の vdom.py で数えた）")
    titles = list(vd)
    for i, t in enumerate(titles):
        y = 70 + i * 72
        f.text(220, y + 30, t, size=11.5, anchor="end")
        for j, (k, col, lab) in enumerate((("keyed", C.TEAL, "key あり"), ("index", C.CORAL, "key なし"))):
            n = sum(vd[t][k].values())
            w = max(3, n / 100 * 560)
            yy = y + j * 26
            f.rect(232, yy + 6, w, 20, fill=col, stroke=col, rx=3)
            detail = "・".join(f"{a} {b}" for a, b in sorted(vd[t][k].items()))
            f.text(240 + w, yy + 21, f"{lab}：{detail}", size=10.5, anchor="start")
    f.save(OUT / "comp-keys.svg", "keyがあると、最後の1つを先頭へ動かしても操作は1回。keyがないと、100行の文字をすべて書きかえる")

    # 3. 状態はどこに残るか
    f = Fig(1000, 330, "チェックの印は、key があれば品と一緒に動く。key がなければ位置に残る")
    def col_(x, title, names, checked, color):
        f.text(x + 110, 64, title, size=12, weight="bold", color=color)
        for i, nm in enumerate(names):
            y = 80 + i * 44
            f.rect(x, y, 220, 36, fill=C.WHITE, stroke=C.GRAY_D, rx=4)
            f.rect(x + 10, y + 9, 18, 18, fill=C.TEAL if i == checked else C.WHITE, stroke=C.GRAY_D, rx=3)
            f.text(x + 40, y + 24, nm, size=11.5, anchor="start")
    col_(30, "前", ["メニュー 0", "メニュー 1", "メニュー 2", "…"], 0, C.INK)
    col_(380, "key あり（要素ごと動かす）", ["メニュー 99", "メニュー 0", "メニュー 1", "…"], 1, C.TEAL)
    col_(730, "key なし（文字だけ書きかえる）", ["メニュー 99", "メニュー 0", "メニュー 1", "…"], 0, C.CORAL)
    f.arrow(262, 180, 368, 180, label="最後を先頭へ", label_size=10)
    f.text(840, 290, "メニュー 0 に付けた印が、メニュー 99 に付いて見える", size=10.5, color=C.CORAL)
    f.save(OUT / "comp-state.svg", "最後の品を先頭へ動かすと、keyありでは印がメニュー0と一緒に動く。keyなしでは印が1行目に残り、メニュー99に付いて見える")


# ---------------------------------------------------------------- 008 E2E とアクセシビリティ
def l008():
    d = json.loads((ANS / "A01-WEB-008/experiment/e2e.json").read_text(encoding="utf-8"))

    # 1. 画面読み上げが見る木（aria_snapshot を並べる）
    f = Fig(1000, 470, "同じ見た目の注文画面を、画面読み上げとテストが見る木（Playwright の aria_snapshot）")
    def tree_(x, title, rows, color):
        f.text(x + 220, 66, title, size=12.5, weight="bold", color=color)
        for i, (txt, bad) in enumerate(rows):
            y = 84 + i * 34
            f.rect(x, y, 440, 28, fill=C.CORAL_L if bad else C.WHITE, stroke=C.CORAL if bad else C.GRAY_D, rx=4)
            f.text(x + 12, y + 19, txt, size=11, anchor="start", mono=True)
    tree_(30, "山田さんの画面", [
        ('heading "メニュー" [level=3]', True),
        ("listitem: ブレンド 420円（押せない）", True),
        ('textbox "数"（placeholder だけ）', True),
        ("text: 注文する（ボタンではない）", True),
        ("button:（名前なし）", True),
        ("  img（alt なし）", True),
        ("（結果を知らせる場所なし）", True),
    ], C.CORAL)
    tree_(530, "直した画面", [
        ('heading "メニュー" [level=2]', False),
        ('radio "ブレンド 420円"', False),
        ('radio "カフェラテ 480円 （品切れ）" [disabled]', False),
        ('spinbutton "数": "1"', False),
        ('button "注文する"', False),
        ('button "カートを見る"', False),
        ("status（結果を読み上げる）", False),
    ], C.TEAL)
    f.note(30, 340, 940, 100, "画面読み上げも get_by_role も、この木の「役割と名前」で部品を探す。\n山田さんの画面では「注文する」が text になり、名前で探せない。Tab キーでも届かなかった。\n見た目が同じでも、木が違えば、使える人とテストが変わる", size=11)
    f.save(OUT / "e2e-tree.svg", "山田さんの画面では、注文するがtextになり、カートのボタンには名前がない。直した画面では、ボタンやラジオボタンが役割と名前を持ち、結果を知らせるstatusもある")

    # 2. 20 回の合格数
    f = Fig(1000, 330, "同じ画面を 20 回テストした結果（メニューの API は 0〜1.2 秒の間で遅れる）")
    for i, (k, lab, col, how) in enumerate((("test_yamada.py", "山田さんのテスト", C.CORAL, "0.5 秒待ってから div.btn-3 を押す"),
                                         ("test_role.py", "役割で探すテスト", C.TEAL, "get_by_role で探し、押せるまで自動で待つ"))):
        y = 80 + i * 100
        r = d[k]
        f.text(30, y + 10, lab, size=12.5, anchor="start", weight="bold", color=col)
        f.text(30, y + 30, how, size=10.5, anchor="start", color=C.GRAY_D)
        for j in range(r["runs"]):
            ok = j < r["passed"]
            f.rect(330 + j * 30, y - 6, 24, 40, fill=col if ok else C.WHITE, stroke=col, rx=3)
        f.text(330 + 20 * 30 + 10, y + 20, f"{r['passed']}/{r['runs']}", size=13, anchor="start", weight="bold", color=col)
    f.note(30, 270, 940, 40, "決めた秒だけ待つと、遅い回で落ちる（0.5 ÷ 1.2 ≒ 42%）。「もう一度動かせば通る」は、直したことにならない", size=11)
    f.save(OUT / "e2e-runs.svg", "0.5秒待ってから見た目のクラスで押すテストは20回中8回だけ合格した。役割で探して自動で待つテストは20回とも合格した")

    # 3. Tab の順
    f = Fig(1000, 300, "Tab キーだけで移れる順（Playwright で Tab を押して確かめた）")
    def row_(y, title, items, color, missing):
        f.text(30, y + 22, title, size=12, anchor="start", weight="bold", color=color)
        x = 200
        for it in items:
            w = 26 + len(it) * 13
            f.box(x, y, w, 36, it, fill=C.WHITE, stroke=color, size=11)
            if it is not items[-1]:
                f.arrow(x + w + 2, y + 18, x + w + 26, y + 18)
            x += w + 30
        f.text(x + 10, y + 22, missing, size=11, anchor="start", color=C.CORAL)
    row_(70, "山田さんの画面", ["数（tabindex=3）", "カート（名前なし）", "ページの外"], C.CORAL, "「注文する」と商品に届かない")
    row_(160, "直した画面", ["ブレンド（ラジオ）", "数", "注文する", "カートを見る"], C.TEAL, "")
    f.text(500, 270, "div に onclick を付けただけの部品は、マウスでしか押せない", size=11, color=C.GRAY_D)
    f.save(OUT / "e2e-tab.svg", "山田さんの画面では、Tabキーで数とカートにしか移れず、注文するに届かない。直した画面では、商品・数・注文する・カートの順に移れる")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["002"]:
        globals()[f"l{w}"]()
