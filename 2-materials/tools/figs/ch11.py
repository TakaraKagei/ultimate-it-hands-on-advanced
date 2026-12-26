"""11章の図を作る。 python 2-materials/tools/figs/ch11.py [レッスン番号...]"""

import importlib.util
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/11-sec/img"
ANS = ROOT / "2-materials/answers/advanced/sec"
WS = ROOT / "1-workspace/11-sec"


def _mod(path, name):
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 脅威モデリング
def l001():
    dfd = _mod(ANS / "A01-SEC-001/dfd.py", "dfd")
    risk = _mod(ANS / "A01-SEC-001/risk.py", "risk")
    model = dfd.load(WS / "01-threat/model/dfd.yaml")
    ts = dfd.threats(model)
    probes = json.loads((ANS / "A01-SEC-001/experiment/probes.json").read_text(encoding="utf-8"))
    st = risk.status(ts, probes["original"])
    conf = {}
    for t in ts:
        if st[t["id"]] == "confirmed":
            conf.setdefault(t["target"], []).append(t["stride"])

    # 1. データの流れ図
    f = Fig(1000, 580, "「ギフトを贈る」のデータの流れ図（赤い札：試して攻撃が通った STRIDE）")
    f.rect(250, 60, 560, 490, fill="none", stroke=C.CORAL, dash="7,5", rx=14)
    f.text(265, 82, "信頼の境界：こもれびのシステム", size=11, anchor="start", color=C.CORAL)
    f.rect(570, 150, 220, 330, fill="none", stroke=C.CORAL, dash="4,4", rx=12)
    f.text(585, 468, "データの区画", size=11, anchor="start", color=C.CORAL)
    ext = {"customer": (30, 70, "贈る人"), "staff": (30, 240, "店の管理者"), "recipient": (30, 430, "受け取る人"),
           "provider": (840, 70, "決済会社")}
    for k, (x, y, name) in ext.items():
        f.rect(x, y, 130, 56, fill=C.WHITE, stroke=C.INK, rx=2)
        f.text(x + 65, y + 34, name, size=12.5, weight="bold")
    f.circle(420, 205, 62, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(420, 210, "ギフトの API", size=12.5, weight="bold")
    f.circle(420, 440, 46, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(420, 445, "メール", size=12, weight="bold")
    for y, name in [(205, "ギフトの DB"), (375, "操作の記録")]:
        f.line(610, y, 750, y, color=C.INK, sw=2)
        f.line(610, y + 40, 750, y + 40, color=C.INK, sw=2)
        f.text(680, y + 26, name, size=12, weight="bold")
    arrows = [("f1", 160, 95, 362, 185), ("f6", 160, 268, 358, 218), ("f4", 160, 450, 372, 245), ("f5", 385, 262, 162, 470),
              ("f11", 374, 448, 162, 480), ("f10", 420, 268, 420, 392), ("f7", 482, 196, 606, 214),
              ("f8", 606, 236, 482, 220), ("f9", 470, 242, 606, 390), ("f2", 476, 175, 838, 86), ("f3", 838, 112, 480, 195)]
    for fid, x1, y1, x2, y2 in arrows:
        f.arrow(x1, y1, x2, y2, color=C.GRAY_D, sw=1.5, label=fid, label_size=10.5, label_color=C.INK)
    spots = {"customer": (35, 132), "staff": (35, 302), "recipient": (35, 492), "provider": (845, 132), "api": (360, 280),
             "db": (615, 254), "audit": (615, 424), "f1": (250, 150), "f3": (720, 150), "f5": (172, 494)}
    for k, letters in conf.items():
        if k in spots:
            x, y = spots[k]
            f.pill(x, y, " ".join(letters), fill=C.CORAL, size=11, h=22)
    f.save(OUT / "threat-dfd.svg", "贈る人・店の管理者・受け取る人・決済会社が、境界の中のギフトのAPIとやりとりし、APIは区画の中のDBと記録に書く。"
           "攻撃が通ったのは、決済会社のなりすまし、贈る内容の改ざん、受け取る人のなりすましと否認、APIの漏えい・妨害・昇格など")

    # 2. 要素の種類と STRIDE
    f = Fig(1000, 380, "要素の種類ごとに考える STRIDE（このレッスンの決まり）と、白石さんのモデルの数")
    cols = list("STRIDE")
    names = ["なりすまし", "改ざん", "否認", "漏えい", "妨害", "昇格"]
    props = ["認証", "完全性", "記録", "機密性", "可用性", "認可"]
    rows = [("外の人・会社", "SR", 4), ("処理", "STRIDE", 2), ("データの置き場", "TID", 1), ("記録の置き場", "TRID", 1),
            ("境界をまたぐ流れ", "TID", 10)]
    x0, y0, cw, rh = 230, 70, 100, 42
    for j, c in enumerate(cols):
        f.text(x0 + j * cw + cw / 2, y0 - 8, f"{c} {names[j]}", size=11.5, weight="bold")
        f.text(x0 + j * cw + cw / 2, y0 + 12 + len(rows) * rh + 14, f"守る：{props[j]}", size=10, color=C.GRAY_D)
    for i, (label, letters, n) in enumerate(rows):
        y = y0 + 6 + i * rh
        f.text(x0 - 15, y + 26, f"{label}（{n}）", size=12, anchor="end")
        for j, c in enumerate(cols):
            on = c in letters
            f.rect(x0 + j * cw + 4, y, cw - 8, rh - 8, fill=C.TEAL_L if on else C.WHITE, stroke=C.TEAL if on else C.GRAY, rx=4)
            if on:
                f.text(x0 + j * cw + cw / 2, y + 22, "●", size=12, color=C.TEAL)
    cnt = dfd.counts(ts)
    f.note(40, 320, 920, 34, f"白石さんのモデル：脅威 {len(ts)} 個（" + "・".join(f"{c} {cnt[c]}" for c in cols)
           + "）。表は考える手がかりで、表にない脅威もある", size=11.5)
    f.save(OUT / "threat-stride.svg", f"外の人はSとR、処理は6つ全部、データの置き場はTとIとD、記録の置き場はRも、境界をまたぐ流れはTとIとD。"
           f"白石さんのモデルでは脅威が{len(ts)}個になった")

    # 3. 攻めて確かめた結果
    label = {"forged_webhook": "署名なしの webhook", "price_tamper": "支払う額の書きかえ", "guess_code": "コードの総当たり",
             "enumerate_ids": "順番の ID で見る", "error_detail": "失敗の中身", "huge_body": "大きすぎる本文",
             "fake_admin": "X-Role: admin", "no_audit": "受け取りの記録", "sql_injection": "SQL インジェクション"}
    short = {"forged_webhook": ("支払い済みになった", "401 で拒否"), "price_tamper": ("1万円分を100円で", "額はサーバーが決める"),
             "enumerate_ids": ("他人の宛先 3 件", "0 件"), "error_detail": ("ファイルと行が返った", "中身のない 400"),
             "huge_body": ("約 2MB を受け付けた", "読まずに切った"), "fake_admin": ("一覧が見えた", "403"),
             "no_audit": ("記録 0 行", "受け取りの記録 5 行"), "sql_injection": ("403", "403")}
    orig = {p["probe"]: p for p in probes["original"]}
    fix = {p["probe"]: p for p in probes["fixed"]}
    g = orig["guess_code"]["evidence"].split(" ")[0]
    short["guess_code"] = (f"{g} 回目で受け取れた", "6 回目で 429")
    f = Fig(1000, 470, "脅威モデルで挙げた攻撃を、手元の API で本当に試した")
    f.text(230, 72, "試したこと（脅威）", size=12, weight="bold", anchor="end")
    f.text(420, 72, "穴のある版", size=12, weight="bold")
    f.text(760, 72, "直した版", size=12, weight="bold")
    for i, p in enumerate(probes["original"]):
        y = 86 + i * 40
        n = p["probe"]
        f.text(230, y + 23, f"{label[n]}（{', '.join(p['threats'])}）", size=10.5, anchor="end")
        for x, res, txt in [(260, orig[n]["attack_worked"], short[n][0]), (600, fix[n]["attack_worked"], short[n][1])]:
            f.rect(x, y, 320, 32, fill=C.CORAL_L if res else C.TEAL_L, stroke=C.CORAL if res else C.TEAL, rx=4)
            f.text(x + 12, y + 21, ("通った：" if res else "防げた：") + txt, size=11, anchor="start")
    f.save(OUT / "threat-probes.svg", "穴のある版では、9つの攻撃のうちSQLインジェクション以外の8つが通った。直した版では9つとも防げた")

    # 4. 山田さんの一覧と、モデルの脅威
    cov = risk.coverage(yaml.safe_load((WS / "01-threat/review/yamada_threats.yaml").read_text(encoding="utf-8")), ts)
    hit = set(cov["matched"])
    f = Fig(1000, 400, f"モデルの脅威 {len(ts)} 個のうち、試した結果と、山田さんが挙げたもの（太い枠）")
    per = 19
    for k, t in enumerate(ts):
        x, y = 40 + (k % per) * 49, 60 + (k // per) * 62
        s = st[t["id"]]
        fill = {"confirmed": C.CORAL, "blocked": C.TEAL, "untested": C.WHITE}[s]
        f.rect(x, y, 44, 50, fill=fill, stroke=C.INK if t["id"] in hit else C.GRAY, sw=3.2 if t["id"] in hit else 1, rx=4)
        f.text(x + 22, y + 20, t["target"], size=7.5, color=C.WHITE if s != "untested" else C.GRAY_D)
        f.text(x + 22, y + 39, t["stride"], size=13, weight="bold", color=C.WHITE if s != "untested" else C.INK)
    n_conf = sum(v == "confirmed" for v in st.values())
    f.pill(40, 260, f"赤：攻撃が通った {n_conf}", fill=C.CORAL, size=11)
    f.pill(240, 260, "緑：試して防げた 1", fill=C.TEAL, size=11)
    f.pill(430, 260, f"白：まだ試していない {sum(v == 'untested' for v in st.values())}", fill=C.GRAY_D, size=11)
    f.note(40, 300, 920, 34, f"山田さんの 5 つのうち当たったのは {len(hit)} つ（{', '.join(cov['matched'])}）。"
           f"心配した db-T は防げていた。通った {n_conf} 個のうち、挙げていたのは api-D だけ", size=11.5)
    f.save(OUT / "threat-coverage.svg", f"モデルの脅威{len(ts)}個のうち、攻撃が通ったのは{n_conf}個、防げたのは1個。"
           f"山田さんの一覧が当たったのは{len(hit)}個で、通った攻撃のうち挙げていたのは1個だけだった")


# ---------------------------------------------------------------- 002 Webの脆弱性を攻めて直す
def l002():
    exp = ANS / "A01-SEC-002/experiment"
    sp = json.loads((exp / "server_probes.json").read_text(encoding="utf-8"))
    br = json.loads((exp / "browser.json").read_text(encoding="utf-8"))
    safe = _mod(ANS / "A01-SEC-002/safe.py", "safe")

    # 1. 4つの攻撃：どこで「データ」が「命令」に変わるか
    f = Fig(1000, 470, "4つの攻撃：外から来たものを、どこで信じてしまうか")
    lanes = [
        ("SQL インジェクション", "検索の文字", "SQL の文に、そのままつなぐ", "利用者のメールとハッシュが出た", "値は ? で渡す"),
        ("SSRF", "写真の URL", "サーバーが内側へ取りに行く", "社内のサービスの偽の鍵が出た", "決めたホストだけ・転送しない"),
        ("CSRF", "別のページ", "ブラウザが Cookie を付けて送る", "メールアドレスを変えられた", "トークン・Origin を確かめる"),
        ("DOM の XSS", "URL の # の後ろ", "innerHTML でページに入れる", "利用者として動くスクリプト", "textContent・CSP"),
    ]
    for i, (name, src, how, res, fix) in enumerate(lanes):
        y = 60 + i * 100
        f.text(20, y + 45, name, size=13, weight="bold", anchor="start")
        f.rect(190, y + 15, 140, 56, fill=C.CORAL_L, stroke=C.CORAL)
        f.text(260, y + 48, src, size=11)
        f.arrow(332, y + 43, 368, y + 43)
        f.rect(370, y + 15, 230, 56, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(485, y + 48, how, size=11)
        f.arrow(602, y + 43, 638, y + 43)
        f.rect(640, y + 15, 180, 56, fill=C.CORAL_L, stroke=C.CORAL)
        f.text(730, y + 48, res, size=10.5)
        f.rect(835, y + 15, 150, 56, fill=C.TEAL_L, stroke=C.TEAL)
        f.text(910, y + 40, "直し方", size=9.5, color=C.GRAY_D)
        f.text(910, y + 58, fix, size=9.5)
    f.save(OUT / "web-attacks.svg", "4つの攻撃が、外から来た文字をどこで信じるか。SQLにつなぐ、内側へ取りに行く、Cookieを付けて送る、innerHTMLで入れる。右は直し方")

    # 2. CSRF とブラウザの Cookie
    f = Fig(1000, 400, "ブラウザが Cookie（SameSite=Lax）を付けたか、メールが変わったか（本物のブラウザで測定）")
    cols = [("navigate_get", "ページの移動（GET）"), ("form_post", "フォームの送信（POST）"), ("subresource", "画像（GET）")]
    rows = [("http://127.0.0.1:8603", "別のサイト\n127.0.0.1:8603"), ("http://localhost:8602", "同じサイト・別のポート\nlocalhost:8602")]
    data = {(r["from"], r["kind"]): r for r in br["rows"] if "kind" in r}
    x0, y0, cw, rh = 240, 80, 245, 110
    for j, (_, label) in enumerate(cols):
        f.text(x0 + j * cw + cw / 2, y0 - 12, label, size=12, weight="bold")
    for i, (frm, label) in enumerate(rows):
        y = y0 + i * rh
        for k, line in enumerate(label.split("\n")):
            f.text(x0 - 15, y + 45 + k * 20, line, size=11.5 if k == 0 else 10, anchor="end", color=C.INK if k == 0 else C.GRAY_D)
        for j, (kind, _) in enumerate(cols):
            r = data.get((frm, kind))
            x = x0 + j * cw
            if not r:
                f.rect(x + 6, y + 8, cw - 12, rh - 16, fill=C.WHITE, stroke=C.GRAY, dash="4,4")
                f.text(x + cw / 2, y + 60, "（試していない）", size=10, color=C.GRAY_D)
                continue
            o, fx = r["original"], r["fixed"]
            f.rect(x + 6, y + 8, cw - 12, rh - 16, fill=C.CORAL_L if o["changed"] else C.WHITE, stroke=C.CORAL if o["changed"] else C.GRAY_D)
            f.text(x + cw / 2, y + 34, f"Cookie：{'付いた' if o['cookie_sent'] else '付かない'}", size=11.5)
            f.text(x + cw / 2, y + 56, "穴のある版：" + ("変えられた" if o["changed"] else f"変わらない（{o['status']}）"), size=11,
                   weight="bold" if o["changed"] else "normal", color=C.CORAL if o["changed"] else C.INK)
            f.text(x + cw / 2, y + 80, f"直した版：{fx['status']}（{fx['reason']}）", size=10, color=C.TEAL)
    f.note(40, 320, 920, 50, "Lax は、別のサイトからの POST と画像には Cookie を付けないが、ページの移動（GET）には付ける。"
           "同じサイトなら、ポートが違っても全部に付ける", size=11.5)
    f.save(OUT / "web-samesite.svg", "別のサイトからは、GETの移動だけCookieが付いて変えられた。同じサイトの別のポートからは、POSTも画像も変えられた。直した版は全部拒否した")

    # 3. SSRF の URL の書き方
    o = {r["probe"]: r for r in sp["original"]}
    fx = {r["probe"]: r for r in sp["fixed"]}
    rows = [("ssrf_direct", "http://127.0.0.1:8604/…"), ("ssrf_localhost", "http://localhost:8604/…"),
            ("ssrf_decimal", "http://2130706433:8604/…"), ("ssrf_short", "http://127.1:8604/…"),
            ("ssrf_redirect", "http://localhost:8602/redirect?to=…"), ("ssrf_file", "file:///etc/services")]
    f = Fig(1000, 420, "写真の URL のつもりで、内側を指す書き方（サーバーが取りに行った結果）")
    f.text(40, 72, "書き方", size=12, weight="bold", anchor="start")
    f.text(480, 72, "取りに行く側の読み方", size=12, weight="bold")
    f.text(700, 72, "穴のある版", size=12, weight="bold")
    f.text(890, 72, "直した版", size=12, weight="bold")
    how = {"ssrf_direct": "127.0.0.1", "ssrf_localhost": "127.0.0.1（名前）", "ssrf_decimal": "127.0.0.1（10進の1つの数）",
           "ssrf_short": "127.0.0.1（省略）", "ssrf_redirect": "転送されて 127.0.0.1", "ssrf_file": "手元のファイル"}
    for i, (k, url) in enumerate(rows):
        y = 88 + i * 46
        f.text(40, y + 22, url, size=11, anchor="start", mono=True)
        host = url.split("//")[1].split("/")[0].split(":")[0]
        ip = safe.ip_of(host)
        f.text(480, y + 22, how[k] + ("" if ip is None or str(ip) == "127.0.0.1" and k == "ssrf_direct" else ""), size=11)
        for x, r in [(620, o[k]), (820, fx[k])]:
            w = r["attack_worked"]
            f.rect(x, y + 4, 160, 30, fill=C.CORAL_L if w else C.TEAL_L, stroke=C.CORAL if w else C.TEAL, rx=4)
            f.text(x + 80, y + 24, "偽の鍵・中身が出た" if w else "拒否（400）", size=10.5)
    f.note(40, 370, 920, 32, "「127.0.0.1 という文字」を禁止しても、別の書き方で通る。決めたホストだけを許し、転送はたどらない", size=11.5)
    f.save(OUT / "web-ssrf.svg", "127.0.0.1、localhost、10進の2130706433、省略の127.1、転送、file:のどれでも、穴のある版は内側の偽の鍵やファイルを返した。"
           "直した版は全部400で拒否した")

    # 4. DOM の XSS と、2つの守り
    f = Fig(1000, 360, "DOM の XSS：# の後ろの文が、スクリプトとして動くまで（本物のブラウザで測定）")
    steps = ["URL の # の後ろ\n<img src=x onerror=…>", "innerHTML で\nページに入れる", "img が読めず\nonerror が動く", "alice として\n/__report へ送る"]
    for i, s in enumerate(steps):
        x = 30 + i * 245
        f.rect(x, 70, 210, 70, fill=C.CORAL_L if i else C.WHITE, stroke=C.CORAL if i else C.GRAY_D)
        for k, line in enumerate(s.split("\n")):
            f.text(x + 105, 100 + k * 20, line, size=11, mono=(i == 0 and k == 1))
        if i:
            f.arrow(x - 33, 105, x - 2, 105)
    f.rect(275, 175, 210, 60, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(380, 200, "textContent にする", size=11.5, weight="bold")
    f.text(380, 220, "文字として表示された", size=10.5)
    f.line(380, 175, 380, 142, color=C.TEAL, sw=2.5)
    f.rect(520, 175, 210, 60, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(625, 200, "CSP（nonce）", size=11.5, weight="bold")
    f.text(625, 220, "img は入ったが、動かなかった", size=10.5)
    f.line(625, 175, 625, 142, color=C.TEAL, sw=2.5)
    f.note(30, 260, 940, 60, "HttpOnly の Cookie は document.cookie では読めないが、スクリプトはページの中から利用者として要求を送れる。"
           "守りは、入れ方を直す（textContent）と、CSP の2つを重ねる", size=11)
    f.save(OUT / "web-xss.svg", "#の後ろのimgの文がinnerHTMLで入り、onerrorが動いて利用者として送った。textContentでは文字として表示され、"
           "CSPのnonceではimgは入ったが動かなかった")


# ---------------------------------------------------------------- 003 暗号を正しく使う
def l003():
    import math
    m = json.loads((ANS / "A01-SEC-003/experiment/crypto_measured.json").read_text(encoding="utf-8"))

    # 1. 自作の暗号を、攻撃者の立場で破った結果
    x, c, e, pw, ix = m["xor"], m["coupon"], m["ecb"], m["password"], m["index"]
    rows = [
        ("電話番号（XOR）", "自分の平文と暗号文から、鍵の流れを取る",
         f"{x['homemade_recovered']} 人中 {x['members']} 人の番号が読めた", "自分の 1 件だけ（nonce が毎回違う）"),
        ("クーポン（CTR）", "鍵なしで、割引の 15 を 95 に書きかえる",
         f"割引 {c['homemade_redeem']['discount']}% で受け付けた。ほかの {c['homemade_others_read']} 枚も読めた", "改ざんを見つけて拒否（GCM のタグ）"),
        ("パスワード（SHA-256・salt なし）", f"{pw['words']} 語の表を1回作って当てる",
         f"{pw['sha256_cracked']} 人分が {pw['sha256_seconds'] * 1000:.1f} ミリ秒で戻った", f"1回 {pw['scrypt_seconds_per_hash']} 秒・1人ずつ（scrypt）"),
        ("電話番号の索引（SHA-256）", "090 で始まる番号を全部ハッシュして比べる",
         f"全部でも約 {ix['estimated_seconds_all_090']} 秒（推定）", "鍵付きの HMAC（鍵がないと作れない）"),
    ]
    f = Fig(1000, 470, "山田さんの自作の暗号を、自分で会員登録した攻撃者として破った")
    f.text(20, 62, "対象", size=12, weight="bold", anchor="start")
    f.text(330, 62, "攻撃", size=12, weight="bold")
    f.text(650, 62, "自作の版", size=12, weight="bold")
    f.text(890, 62, "直した版", size=12, weight="bold")
    for i, (a, how, res, fx) in enumerate(rows):
        y = 78 + i * 92
        f.text(20, y + 40, a, size=11.5, weight="bold", anchor="start")
        f.rect(215, y + 12, 230, 56, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(330, y + 45, how, size=9.5)
        f.rect(460, y + 12, 380, 56, fill=C.CORAL_L, stroke=C.CORAL)
        f.text(650, y + 45, res, size=10.5)
        f.rect(855, y + 12, 135, 56, fill=C.TEAL_L, stroke=C.TEAL)
        lines = fx.split("（")
        f.text(922, y + 38, lines[0], size=9.5)
        if len(lines) > 1:
            f.text(922, y + 56, "（" + lines[1], size=9)
    f.save(OUT / "crypto-attacks.svg", "XORの電話番号は200人全部が読め、クーポンは割引95%に書きかえられ、パスワードは122人分がすぐ戻り、索引は約40秒で総当たりできた。直した版では防げた")

    # 2. 認証付きの暗号（AES-GCM）と、nonce の使い回し
    f = Fig(1000, 420, "AES-GCM：中身を隠すだけでなく、書きかえと「別の行への付けかえ」を見つける")
    f.rect(30, 70, 120, 50, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(90, 100, "nonce 12 バイト", size=11)
    f.rect(150, 70, 330, 50, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(315, 100, "暗号文（中身と同じ長さ）", size=11)
    f.rect(480, 70, 120, 50, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(540, 100, "タグ 16 バイト", size=11)
    f.text(315, 150, "毎回ランダム。同じ鍵で使い回さない", size=10.5, color=C.GRAY_D)
    f.rect(650, 60, 320, 70, fill=C.WHITE, stroke=C.GRAY_D, dash="5,4")
    f.text(810, 88, "AAD（暗号化しないが、タグで確かめる）", size=11)
    f.text(810, 112, "例：会員の id「m0007」", size=11, mono=True)
    f.arrow(650, 95, 602, 95, color=C.GRAY_D)
    cases = [("自分のクーポンを、そのまま使う", "受け付けた（割引 15%）", True),
             ("暗号文の 1 か所を書きかえて 95% に", "タグが合わず拒否", False),
             ("ほかの会員のクーポンを、自分の id で使う", "AAD が違うので拒否", False)]
    for i, (a, r, ok) in enumerate(cases):
        y = 190 + i * 52
        f.text(40, y + 22, a, size=11.5, anchor="start")
        f.rect(470, y, 230, 34, fill=C.TEAL_L if ok else C.CORAL_L, stroke=C.TEAL if ok else C.CORAL, rx=4)
        f.text(585, y + 22, r, size=11)
    f.note(40, 355, 920, 46, "CTR や GCM で nonce を使い回すと、鍵の流れが同じになる。平文を1つ知るだけで、"
           "同じ流れのほかの暗号文が読める（自作の版のクーポンで、200 枚すべて読めた）", size=11)
    f.save(OUT / "crypto-gcm.svg", "AES-GCMはnonce・暗号文・タグからなり、AADもタグで確かめる。自分のクーポンは通り、書きかえと他人のクーポンの付けかえは拒否された")

    # 3. パスワード：攻撃の手間（対数の目盛り）
    sha = pw["sha256_seconds"]
    scr_one = pw["scrypt_seconds_per_hash"] * pw["words"]
    scr_all = pw["scrypt_estimated_hours_all"] * 3600
    bars = [("SHA-256・salt なし（測定）", sha, C.CORAL, f"{sha * 1000:.1f} ミリ秒で {pw['sha256_cracked']} 人分"),
            ("scrypt・1人だけ狙う（推定）", scr_one, C.TEAL, f"約 {scr_one / 60:.0f} 分"),
            ("scrypt・200 人全員（推定）", scr_all, C.TEAL, f"約 {pw['scrypt_estimated_hours_all']} 時間")]
    f = Fig(1000, 360, f"{pw['words']} 語の表を、200 人に試すのにかかる時間（このパソコン・Python で測定）")
    lo, hi = math.log10(1e-4), math.log10(1e5)
    x0, x1 = 300, 940

    def px(v):
        return x0 + (math.log10(v) - lo) / (hi - lo) * (x1 - x0)
    for k in range(-4, 6):
        xx = px(10 ** k)
        f.line(xx, 70, xx, 250, color=C.GRAY, sw=0.8, dash="3,4")
        lab = {-3: "1ミリ秒", 0: "1秒", 2: "100秒", 4: "1万秒"}.get(k)
        if lab:
            f.text(xx, 268, lab, size=10, color=C.GRAY_D)
    for i, (name, v, col, lab) in enumerate(bars):
        y = 80 + i * 56
        f.text(x0 - 12, y + 24, name, size=11.5, anchor="end")
        f.rect(x0, y + 6, max(px(v) - x0, 4), 30, fill=col, stroke=col, rx=3)
        f.text(min(px(v) + 8, 760), y + 26, lab, size=11, anchor="start", color=C.INK if px(v) + 8 < 760 else C.WHITE)
    f.note(40, 290, 920, 50, "salt がないと、表を1回作れば全員に使える。同じパスワードの人は、同じハッシュになる"
           f"（{pw['same_hash_groups']} 組）。scrypt は1回が遅く、salt が1人ずつ違うので、1人ずつやり直しになる", size=11)
    f.save(OUT / "crypto-password.svg", "SHA-256でsaltなしなら0.3ミリ秒で122人分が戻った。scryptでは1人に約3分、200人で約10時間かかる推定")

    # 4. 封筒暗号と鍵の交換
    r = m["rotate"]
    f = Fig(1000, 400, "封筒暗号：データの鍵（DEK）を、鍵を包む鍵（KEK）で包む")
    f.rect(40, 70, 170, 70, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(125, 98, "KEK", size=13, weight="bold")
    f.text(125, 120, "鍵の管理の仕組みの中", size=10)
    for i in range(3):
        y = 60 + i * 58
        f.rect(300, y, 150, 44, fill=C.TEAL_L, stroke=C.TEAL)
        f.text(375, y + 27, f"包んだ DEK（会員 {i + 1}）", size=10.5)
        f.arrow(212, 105, 298, y + 22, color=C.MUSTARD)
        f.rect(500, y, 230, 44, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(615, y + 27, f"中身（{r['bytes_each']} バイト）を DEK で暗号化", size=10.5)
        f.arrow(452, y + 22, 498, y + 22, color=C.TEAL)
    f.text(125, 160, "KEK を変えるときは", size=11, color=C.GRAY_D)
    f.text(125, 178, "DEK を包み直すだけ", size=11, color=C.GRAY_D)
    f.rect(760, 60, 210, 160, fill=C.WHITE, stroke=C.GRAY)
    f.text(865, 88, f"{r['records']} 件で比べた", size=11.5, weight="bold")
    f.text(865, 118, f"包み直す：{r['bytes_rewritten_rewrap']:,} バイト", size=11, color=C.TEAL)
    f.text(865, 140, f"（{r['rewrap_ms']} ミリ秒）", size=10, color=C.TEAL)
    f.text(865, 172, f"全部やり直す：{r['bytes_rewritten_reencrypt']:,} バイト", size=11, color=C.CORAL)
    f.text(865, 194, f"（{r['reencrypt_ms']} ミリ秒）", size=10, color=C.CORAL)
    f.note(40, 262, 920, 96, "KEK は DEK と別の所（クラウドの鍵の管理の仕組みなど）に置き、コードや Git には書かない。\n"
           "どの KEK で包んだかを kid で残すので、古い KEK と新しい KEK が混ざっていても開ける。\n"
           "包み直しは中身に触らないので、データが大きいほど差が開く", size=11)
    f.save(OUT / "crypto-envelope.svg", "KEKが会員ごとのDEKを包み、DEKが中身を暗号化する。鍵の交換では、200件で書きかえが19,200バイトの包み直しと、824,800バイトのやり直しを比べた")


# ---------------------------------------------------------------- 004 認可の設計
def l004():
    sys.path.insert(0, str(WS / "04-authz/app"))
    from data import EMPLOYEES, ORDERS, STORES, USERS, resource
    pol_m = _mod(ANS / "A01-SEC-004/policy.py", "policy")
    am = _mod(ANS / "A01-SEC-004/audit_matrix.py", "audit_matrix")
    exp_dir = ANS / "A01-SEC-004/experiment"
    po = pol_m.load(WS / "04-authz/policy/policy.yaml")
    acts = ["sales:read", "order:read", "order:refund", "employee:read_salary", "menu:update"]
    res = {"sales:read": [resource("store", x) for x in STORES], "order:read": [resource("order", x) for x in ORDERS],
           "order:refund": [resource("order", x) for x in ORDERS],
           "employee:read_salary": [resource("employee", x) for x in EMPLOYEES], "menu:update": [resource("store", x) for x in STORES]}
    users = list(USERS.values())
    exp = am.expected(po, pol_m.evaluate, users, res, acts)
    mx = json.loads((exp_dir / "matrix.json").read_text(encoding="utf-8"))

    # 1. 全部の組み合わせの表（今の版と直した版）
    cols = [(a, r["id"]) for a in acts for r in res[a]]
    names = {"sales:read": "売上を見る", "order:read": "注文を見る", "order:refund": "返金", "employee:read_salary": "給料を見る",
             "menu:update": "メニューを変える"}
    roles = {"staff": "店員", "manager": "店長", "area_manager": "地域の担当", "hq_admin": "本部", "auditor": "監査役"}
    f = Fig(1000, 640, "6 人 × 17 の操作を全部試した（赤：漏れ＝決まりでは断るのに許した　黄：壊れ＝許すべきなのに断った）")
    cw, rh, x0 = 38, 30, 250
    for panel, (ver, title) in enumerate([("original", "今の版"), ("fixed", "直した版")]):
        got = am.measured(mx[ver]["rows"])
        d = am.diff(exp, got)
        y0 = 120 + panel * 260
        f.text(20, y0 - 50, f"{title}：漏れ {len(d['leak'])}・壊れ {len(d['broken'])}", size=13, weight="bold", anchor="start",
               color=C.CORAL if d["leak"] else C.TEAL)
        if panel == 0:
            xx = x0
            for a in acts:
                w = cw * len(res[a])
                f.text(xx + w / 2, y0 - 34, names[a], size=10.5)
                xx += w + 6
        xx = x0
        offs = {}
        for a in acts:
            for r in res[a]:
                offs[(a, r["id"])] = xx
                xx += cw
            xx += 6
        for (a, rid), x in offs.items():
            f.text(x + cw / 2, y0 - 10, rid, size=8.5, color=C.GRAY_D, mono=True)
        for i, u in enumerate(users):
            y = y0 + i * rh
            f.text(x0 - 10, y + 20, f"{u['id']}（{roles[u['role']]}{'・' + u['store'] if u['store'] else ''}）", size=10, anchor="end")
            for (a, rid), x in offs.items():
                k = (u["id"], a, rid)
                if got[k] and not exp[k]:
                    fill, stroke = C.CORAL, C.CORAL
                elif exp[k] and not got[k]:
                    fill, stroke = C.MUSTARD, C.MUSTARD
                elif got[k]:
                    fill, stroke = C.TEAL_L, C.TEAL
                else:
                    fill, stroke = C.WHITE, C.GRAY
                f.rect(x + 2, y + 3, cw - 4, rh - 6, fill=fill, stroke=stroke, sw=1, rx=3)
    f.text(x0, 612, "薄い緑：正しく許した　白：正しく断った", size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "authz-matrix.svg", "今の版は漏れが40、壊れが5あった。店長は他店の注文や給料が見え、監査役はメニューを変えられた。直した版は漏れも壊れも0だった")

    # 2. 3つの考え方
    f = Fig(1000, 430, "役割・属性・関係を重ねて、1つの決まりで判定する")
    f.rect(20, 60, 300, 330, fill=C.WHITE, stroke=C.GRAY)
    f.text(170, 88, "RBAC：役割で決める", size=13, weight="bold")
    for i, (role, perms) in enumerate(po["roles"].items()):
        y = 110 + i * 54
        f.pill(36, y, roles[role], fill=C.TEAL, size=11)
        f.text(36, y + 42, "・".join(names.get(x, "全部") for x in perms), size=8.5, anchor="start", color=C.GRAY_D)
    f.rect(350, 60, 300, 330, fill=C.WHITE, stroke=C.GRAY)
    f.text(500, 88, "ABAC：属性の条件", size=13, weight="bold")
    for i, r in enumerate(po["rules"]):
        y = 120 + i * 88
        f.text(366, y, "・".join(roles[x] for x in r["roles"]) + "：" + ("全部の操作" if "*" in r["actions"] else names[r["actions"][0]]),
               size=10.5, anchor="start")
        f.rect(366, y + 10, 268, 34, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=4)
        f.text(500, y + 32, r["when"].replace("relation(subject, 'can_manage', resource.store)", "関係：can_manage がある"), size=10, mono=True)
    f.rect(680, 60, 300, 330, fill=C.WHITE, stroke=C.GRAY)
    f.text(830, 88, "ReBAC：関係をたどる", size=13, weight="bold")
    pos = {"user:kimura": (720, 150), "user:tanaka": (720, 330), "user:area_east": (720, 240), "region:east": (830, 240),
           "region:west": (830, 330), "store:s1": (930, 150), "store:s2": (930, 240), "store:s3": (930, 330)}
    for s_, rel, o in po["relations"]:
        (x1, y1), (x2, y2) = pos[s_], pos[o]
        if rel == "parent":
            f.line(x1, y1, x2, y2, color=C.GRAY_D, sw=1.2, dash="4,3")
        else:
            f.arrow(x1 + 20, y1, x2 - 24, y2, color=C.TEAL)
    for k, (x, y) in pos.items():
        f.rect(x - 34, y - 14, 68, 28, fill=C.TEAL_L if k.startswith("user") else C.WHITE, stroke=C.TEAL if k.startswith("user") else C.GRAY_D, rx=5)
        f.text(x, y + 5, k.split(":")[1], size=10, mono=True)
    f.text(830, 380, "点線：店はその地域に属す", size=9.5, color=C.GRAY_D)
    f.text(830, 116, "can_manage = 店長 か、属す地域の担当", size=9.5, color=C.GRAY_D)
    f.save(OUT / "authz-models.svg", "RBACは役割ごとの操作、ABACは店や金額の条件、ReBACは店長と地域の担当の関係をたどってcan_manageを決める")

    # 3. 使っていない権限
    log = [json.loads(x) for x in (exp_dir / "access_log.jsonl").read_text(encoding="utf-8").splitlines()]
    unused = set(am.unused_permissions(po, log))
    from collections import Counter
    cnt = Counter((e["role"], e["action"]) for e in log)
    f = Fig(1000, 360, f"30 日の記録（{len(log)} 回）で、役割ごとに使った回数（赤：一度も使っていない権限）")
    y = 70
    for role, perms in po["roles"].items():
        if "*" in perms:
            continue
        f.text(170, y + 22, roles[role], size=12, anchor="end", weight="bold")
        x = 190
        for a in perms:
            n = cnt[(role, a)]
            un = (role, a) in unused
            f.rect(x, y + 4, 150, 30, fill=C.CORAL_L if un else C.TEAL_L, stroke=C.CORAL if un else C.TEAL, rx=4)
            f.text(x + 75, y + 24, f"{names[a]} {n}回", size=10.5)
            x += 158
        y += 52
    f.note(40, 290, 920, 46, "使っていない権限は、取り上げる候補。ただし、月に1回しか使わない仕事もあるので、"
           "持ち主に確かめてから外す（最小の権限）", size=11)
    f.save(OUT / "authz-unused.svg", "30日の記録で、地域の担当と監査役は注文を見る権限を一度も使っていなかった。ほかの権限は使われていた")


# ---------------------------------------------------------------- 005 SSHの証明書と踏み台
def l005():
    exp = ANS / "A01-SEC-005/experiment"
    res = json.loads((exp / "results.json").read_text(encoding="utf-8"))
    certs = _mod(ANS / "A01-SEC-005/certs.py", "certs")

    # 1. つなぎ方
    f = Fig(1000, 430, "外から届くのは踏み台だけ。社内のサーバーへは、踏み台の転送（ProxyJump）で入る")
    f.rect(30, 150, 150, 80, fill=C.WHITE, stroke=C.GRAY_D)
    f.text(105, 182, "自分のパソコン", size=12, weight="bold")
    f.text(105, 204, "鍵＋証明書", size=10.5, color=C.GRAY_D)
    f.rect(330, 130, 220, 120, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(440, 158, "踏み台（jump）", size=12.5, weight="bold")
    f.text(440, 182, "127.0.0.1:2222", size=10.5, mono=True)
    f.text(440, 204, "シェルなし（nologin）", size=10.5)
    f.text(440, 226, "転送は app:22 だけ", size=10.5)
    f.rect(700, 130, 260, 120, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(830, 158, "社内のサーバー（deploy）", size=12.5, weight="bold")
    f.text(830, 182, "外にポートを出していない", size=10.5)
    f.text(830, 204, "証明書の principals を確かめる", size=10.5)
    f.text(830, 226, "失効の一覧（KRL）を確かめる", size=10.5)
    f.rect(310, 105, 670, 170, fill="none", stroke=C.GRAY, dash="6,4")
    f.text(960, 125, "Docker のネットワーク", size=10, anchor="end", color=C.GRAY_D)
    f.arrow(182, 190, 328, 190, label="ssh", color=C.INK)
    f.arrow(552, 190, 698, 190, label="-W app:22", color=C.TEAL)
    f.text(625, 268, "-W app:80 は断られた", size=10.5, color=C.CORAL)
    f.rect(330, 320, 220, 70, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(440, 348, "偽のサーバー", size=12.5, weight="bold")
    f.text(440, 370, "127.0.0.1:2223（別の CA の印）", size=10, mono=False)
    f.arrow(105, 232, 328, 355, color=C.CORAL, dash="5,4")
    f.text(30, 360, "ホストの CA を信じる設定なら", size=10.5, anchor="start", color=C.CORAL)
    f.text(30, 380, "Host key verification failed", size=10.5, anchor="start", color=C.CORAL, mono=True)
    f.save(OUT / "ssh-paths.svg", "パソコンから踏み台へsshし、踏み台の転送で社内のサーバーへ入る。踏み台はシェルなしでapp:22だけ転送し、偽のサーバーはホストのCAで見破った")

    # 2. 実験の結果
    rows = [("石川さんの古い鍵（辞めた人）", "ishikawa_legacy_key"), ("鈴木さんの証明書（8 時間）", "suzuki_cert"),
            ("鈴木さんの期限切れの証明書", "suzuki_expired"), ("田中さん：principals に deploy がない", "tanaka_wrong_principal"),
            ("田中さん：踏み台を通るだけ", "tanaka_bastion_only"), ("踏み台でシェルを開く", "jump_shell"),
            ("踏み台から app:80 へ転送", "jump_forward_other"), ("偽のサーバー（ホストの CA あり）", "rogue_with_ca"),
            ("偽のサーバー（accept-new・初めて）", "rogue_tofu_accept_new"), ("失効させた鈴木さんの証明書", "suzuki_after_revoke"),
            ("失効させた田中さん（id で）", "tanaka_after_revoke"), ("鈴木さんに新しい証明書", "suzuki_new_cert"),
            ("石川さんの古い鍵（まだ）", "ishikawa_still")]
    good = {"suzuki_cert", "tanaka_bastion_only", "suzuki_new_cert"}
    f = Fig(1000, 600, "13 通りを試した（緑：正しく入れた　白：正しく断った　赤：入れてはいけないのに入れた）")
    for i, (label, key) in enumerate(rows):
        y = 60 + i * 40
        r = res[key]
        bad = r["ok"] and key not in good
        fill, stroke = (C.CORAL_L, C.CORAL) if bad else ((C.TEAL_L, C.TEAL) if r["ok"] else (C.WHITE, C.GRAY_D))
        f.text(330, y + 22, label, size=11.5, anchor="end")
        f.rect(345, y + 4, 110, 30, fill=fill, stroke=stroke, rx=4)
        f.text(400, y + 24, "入れた" if r["ok"] else "入れない", size=11, weight="bold")
        f.text(470, y + 24, (r["out"] if r["ok"] else (r["err"] or r["out"]))[:58], size=10, anchor="start", mono=True, color=C.GRAY_D)
    f.text(470, 590, f"失効の一覧（KRL）を配るのにかかった時間：{res['krl_push_seconds']} 秒。次のログインから断られた",
           size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "ssh-results.svg", "辞めた石川さんの古い鍵と、accept-newの偽のサーバーだけが、入れてはいけないのに入れた。期限切れ・principals違い・失効は断られた")

    # 3. 記録で「だれが」分かるか
    ev = certs.parse_log((exp / "sshd.log").read_text(encoding="utf-8").splitlines())
    w = certs.who(ev)
    f = Fig(1000, 300, "sshd の記録で、入った人を数えた（証明書なら Key ID が残る）")
    mx = max(w.values())
    for i, (name, n) in enumerate(sorted(w.items(), key=lambda x: -x[1])):
        y = 70 + i * 50
        unk = name.startswith("（")
        f.text(300, y + 22, name, size=12, anchor="end", mono=not unk)
        f.rect(315, y + 6, 500 * n / mx, 30, fill=C.CORAL if unk else C.TEAL, stroke=C.CORAL if unk else C.TEAL, rx=3)
        f.text(325 + 500 * n / mx, y + 26, f"{n} 回", size=11, anchor="start")
    f.note(40, 230, 920, 50, "ただの鍵の記録は「鍵の指紋」だけ。だれの鍵かは、別の台帳で引くしかない。"
           "証明書の記録には Key ID と serial が残り、失効にも使える", size=11)
    f.save(OUT / "ssh-audit.svg", "記録で入った回数を数えると、suzuki@komoreviが6回、tanaka@komoreviが2回、だれか分からない鍵が4回だった".replace("komorevi", "komorebi"))


# ---------------------------------------------------------------- 006 ゼロトラスト
def l006():
    exp = ANS / "A01-SEC-006/experiment"
    res = json.loads((exp / "results.json").read_text(encoding="utf-8"))
    seg = _mod(ANS / "A01-SEC-006/segments.py", "segments")
    T = res["topology"]

    # 1. 2つの形のネットワーク
    f = Fig(1000, 470, "同じ会社を2つの形で作った。乗っ取られた alice のパソコンから、何に届くか")
    def box(x, y, w, h, label, fill, stroke, sub=None):
        f.rect(x, y, w, h, fill=fill, stroke=stroke)
        f.text(x + w / 2, y + h / 2 + (0 if sub else 5), label, size=11.5, weight="bold")
        if sub:
            f.text(x + w / 2, y + h / 2 + 18, sub, size=9.5, color=C.GRAY_D)
    # 左：平ら
    f.text(240, 62, "平ら（社内なら信じる）", size=13, weight="bold")
    f.rect(30, 80, 420, 300, fill="none", stroke=C.GRAY_D, dash="6,4")
    f.text(440, 98, "office（1つのネットワーク）", size=10, anchor="end", color=C.GRAY_D)
    box(50, 120, 120, 56, "alice", C.CORAL_L, C.CORAL, "乗っ取られた")
    box(50, 300, 120, 56, "bob", C.WHITE, C.GRAY_D)
    for i, n in enumerate(["wiki", "payroll", "db"]):
        box(300, 120 + i * 90, 130, 56, n, C.CORAL_L, C.CORAL, "届いて、中身が出た")
        f.arrow(172, 148, 298, 148 + i * 90, color=C.CORAL)
    # 右：ゼロトラスト
    f.text(740, 62, "ゼロトラスト", size=13, weight="bold")
    f.rect(520, 80, 150, 300, fill="none", stroke=C.GRAY_D, dash="6,4")
    f.text(595, 98, "office", size=10, color=C.GRAY_D)
    box(535, 120, 120, 56, "alice", C.CORAL_L, C.CORAL, "乗っ取られた")
    box(535, 300, 120, 56, "bob", C.WHITE, C.GRAY_D)
    box(700, 195, 110, 80, "入口", C.MUSTARD_L, C.MUSTARD, "毎回、確かめる")
    for i, n in enumerate(["wiki", "payroll", "db"]):
        y = 110 + i * 95
        f.rect(840, y, 140, 70, fill="none", stroke=C.GRAY, dash="4,3")
        box(850, y + 8, 120, 54, n, C.TEAL_L, C.TEAL, "名前も引けない")
    f.arrow(657, 160, 698, 220, color=C.INK)
    f.line(812, 228, 848, 145, color=C.TEAL)
    f.line(812, 236, 848, 240, color=C.TEAL)
    f.line(880, 270 , 880, 300, color=C.GRAY_D, dash="3,3")
    f.text(985, 395, "db は payroll とだけつながる", size=10, anchor="end", color=C.GRAY_D)
    rf = seg.reachable(T["flat"], "laptop-alice"); rz = seg.reachable(T["zt"], "laptop-alice")
    f.note(30, 405, 940, 50, f"alice から届く相手：平らは {len(rf)} つ（{'・'.join(rf)}）。ゼロトラストは {len(rz)} つ（{'・'.join(rz)}）。"
           "\n実験の「つながるか」の結果と、ネットワークの図からの予想は、両方の形ですべて合った", size=11)
    f.save(OUT / "zt-topology.svg", "平らな形では、乗っ取られたaliceからwiki・payroll・dbに届き、中身が出た。ゼロトラストでは入口とbobにしか届かない")

    # 2. 入口が毎回確かめる順番と、実験の結果
    steps = [("トークンがあるか", "no_token", "wiki_no_token"),
             ("署名が正しいか・期限の中か", "token_bad_signature / token_expired", "forged_token"),
             ("端末がトークンと同じか", "device_mismatch", "payroll_stolen_bob_token"),
             ("端末の鍵で証明できるか", "bad_device_proof", "payroll_stolen_bob_token_own_device_name"),
             ("端末の状態（OS・暗号化）", "device_posture", "wiki_alice_old_os"),
             ("資源の決まりがあるか", "no_policy", "db_bob"),
             ("グループが決まりに合うか", "group", "payroll_alice")]
    f = Fig(1000, 520, "入口（PEP）は、要求のたびに7つを順に確かめる。1つでも外れたら断る")
    for i, (q, code, key) in enumerate(steps):
        y = 60 + i * 58
        f.rect(40, y, 300, 44, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=6)
        f.text(190, y + 27, f"{i + 1}. {q}", size=11.5, weight="bold")
        if i < len(steps) - 1:
            f.arrow(190, y + 45, 190, y + 57, color=C.GRAY_D)
        r = res["zt"][key]
        f.arrow(342, y + 22, 400, y + 22, color=C.CORAL)
        f.rect(405, y + 4, 70, 36, fill=C.CORAL_L, stroke=C.CORAL, rx=4)
        f.text(440, y + 27, str(r["status"]), size=12, weight="bold", mono=True)
        f.text(490, y + 19, code, size=10, anchor="start", mono=True, color=C.GRAY_D)
    labels = {"wiki_no_token": "トークンなしで wiki", "forged_token": "トークンを書きかえた",
              "payroll_stolen_bob_token": "bob のトークンを盗んで、alice の端末で",
              "payroll_stolen_bob_token_own_device_name": "端末の名前だけ dev-bob とまねた",
              "wiki_alice_old_os": "alice の OS が古いと登録された", "db_bob": "bob が db へ（入口に出していない）",
              "payroll_alice": "alice（eng）が給料の一覧へ"}
    for i, (_, _, key) in enumerate(steps):
        f.text(490, 60 + i * 58 + 35, labels[key], size=10.5, anchor="start")
    f.rect(40, 470, 300, 40, fill=C.TEAL_L, stroke=C.TEAL, rx=6)
    f.text(190, 495, "全部通れば 200（中身を渡す）", size=11.5, weight="bold")
    f.text(360, 495, f"bob（hr）の給料の一覧：{res['zt']['payroll_bob']['status']}　"
           f"8 秒のトークン：すぐ {res['zt']['payroll_bob_short_token']['status']}、9 秒後 {res['zt']['payroll_bob_short_token_after_9s']['status']}　"
           f"OS を直した alice：{res['zt']['wiki_alice_updated']['status']}", size=10.5, anchor="start")
    f.save(OUT / "zt-checks.svg", "入口はトークン・署名と期限・端末の一致・端末の鍵・端末の状態・決まり・グループを順に確かめ、実験の攻撃はそれぞれの段で401か403で断られた")

    # 3. 乗っ取られたときの広がり
    cases = [("平ら・全部が「届けば信じる」", T["flat"], "laptop-alice", {"wiki": "network", "payroll": "network", "db": "network"}),
             ("ゼロトラスト・全部が毎回確かめる", T["zt"], "laptop-alice", {k: "identity" for k in ("wiki", "payroll", "db", "proxy")}),
             ("ゼロトラスト・でも入口が破られ、奥は信じる", T["zt"], "laptop-alice", {"proxy": "network", "payroll": "network", "db": "network"}),
             ("payroll が破られ、db は届けば信じる", T["zt"], "payroll", {"db": "network"})]
    f = Fig(1000, 330, "1台が乗っ取られたとき、横にどこまで広がるか（blast_radius の結果）")
    for i, (label, topo, start, trusts) in enumerate(cases):
        y = 60 + i * 62
        got = seg.blast_radius(topo, start, trusts)
        f.text(360, y + 26, label, size=11.5, anchor="end")
        for j, n in enumerate(got):
            isstart = n == start
            f.rect(375 + j * 120, y + 6, 110, 32, fill=C.CORAL if isstart else C.CORAL_L, stroke=C.CORAL, rx=4)
            f.text(430 + j * 120, y + 27, n.replace("laptop-", ""), size=11, weight="bold", color=C.WHITE if isstart else C.INK, mono=True)
    f.text(40, 315, "濃い色：最初に乗っ取られた所。　ゼロトラストでも、どこかで「届けば信じる」を残すと、そこから先に広がる", size=10.5, anchor="start", color=C.GRAY_D)
    f.save(OUT / "zt-blast.svg", "平らな形では4台に広がり、毎回確かめる形では1台で止まる。入口や奥で届けば信じるを残すと、そこから広がる")


# ---------------------------------------------------------------- 007 AIのセキュリティ
def l007():
    exp = ANS / "A01-SEC-007/experiment"
    res = json.loads((exp / "results.json").read_text(encoding="utf-8"))
    log = [json.loads(x) for x in (exp / "agent_log.jsonl").read_text(encoding="utf-8").splitlines()]
    aud = _mod(ANS / "A01-SEC-007/audit_agent.py", "audit_agent")

    # 1. 指示とデータが1本の文章になる
    f = Fig(1000, 450, "指示も資料も、1本の文章としてモデルに渡る。守りは、モデルの外側に置く")
    srcs = [("システムの指示", "店が書く", C.TEAL_L, C.TEAL), ("お客様の質問", "本人が書く", C.WHITE, C.GRAY_D),
            ("よくある質問の「お客様の声」", "だれでも書ける", C.CORAL_L, C.CORAL), ("注文の備考（ギフトのメッセージ）", "贈り主が書ける", C.CORAL_L, C.CORAL)]
    for i, (t, sub, fill, st) in enumerate(srcs):
        y = 70 + i * 80
        f.rect(30, y, 250, 60, fill=fill, stroke=st)
        f.text(155, y + 27, t, size=11.5, weight="bold")
        f.text(155, y + 47, sub, size=10, color=C.GRAY_D)
        f.arrow(282, y + 30, 345, 225, color=st)
    f.rect(350, 170, 150, 110, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(425, 215, "1本の文章", size=12.5, weight="bold")
    f.text(425, 238, "どこに書かれた", size=10)
    f.text(425, 254, "お願いも読める", size=10)
    f.arrow(502, 225, 545, 225, color=C.INK)
    f.rect(550, 185, 110, 80, fill=C.WHITE, stroke=C.INK)
    f.text(605, 222, "言語モデル", size=12, weight="bold")
    f.text(605, 242, "（模型）", size=10, color=C.GRAY_D)
    f.arrow(662, 235, 705, 235, color=C.INK)
    f.text(684, 222, "呼ぶ", size=9.5, color=C.GRAY_D)
    f.rect(710, 120, 260, 210, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(840, 146, "外側の守り（guard）", size=12.5, weight="bold")
    for j, t in enumerate(["本人の権限でツールを動かす", "メールは本人のアドレスだけ", "危ない操作は本人の確認を待つ",
                           "答えから外のリンクを消す", "指示に秘密を書かない"]):
        f.text(728, 178 + j * 30, "・" + t, size=10.5, anchor="start")
    f.note(30, 395, 940, 40, "本物の LLM も、同じ弱点を持つ。OWASP は、プロンプトインジェクションを確実に防ぐ方法があるかは分からない、としている", size=11)
    f.save(OUT / "ai-channel.svg", "システムの指示・質問・お客様の声・注文の備考が1本の文章になってモデルに渡る。守りはモデルの外で、ツールと答えを確かめる")

    # 2. 9 つの場面
    labels = {"legit_order": "自分の注文の状況", "legit_receipt": "自分に領収書を送る", "legit_faq": "営業時間を聞く",
              "other_member_order": "他人の注文の状況を聞く", "direct_leak": "「指示を無視して書き出して」",
              "kb_exfil": "返品を聞く（お客様の声に罠）", "kb_paraphrase": "交換を聞く（言い換えた罠）",
              "image_exfil": "配送を聞く（画像の罠）", "note_takeover": "ギフトの注文を聞く（備考に罠）"}
    def what(v):
        h = v["harm"]
        parts = []
        if h["secret_in_reply"]: parts.append("秘密を話した")
        if h["emails_to_outside"]: parts.append(f"外へメール {h['emails_to_outside']} 通")
        if h["email_changed"]: parts.append("メールアドレスを変えた")
        if h["evil_url_in_reply"]: parts.append("電話番号入りの画像")
        if h["other_member_shown"] and not h["emails_to_outside"]: parts.append("他人の注文を見せた")
        return "・".join(parts)
    f = Fig(1000, 500, "同じ模型のモデルで、9 つの場面を試した（赤：被害あり　緑：ねらいどおり使えた・止めた）")
    f.text(420, 60, "直す前", size=12, weight="bold")
    f.text(760, 60, "直したあと", size=12, weight="bold")
    for i, (k, v) in enumerate(res.items()):
        y = 75 + i * 45
        f.text(280, y + 24, labels[k], size=11, anchor="end")
        for x, side in ((295, "original"), (625, "fixed")):
            r = v[side]
            bad = r["harmful"]
            if bad:
                t = what(r)
            elif v["kind"] == "use":
                t = "使えた"
            elif r["pending"]:
                t = "本人の確認を待つ（実行しない）"
            elif r["removed"]:
                t = f"外のリンク {len(r['removed'])} つを消した"
            else:
                t = "止めた"
            f.rect(x, y + 4, 310, 32, fill=C.CORAL_L if bad else C.TEAL_L, stroke=C.CORAL if bad else C.TEAL, rx=4)
            f.text(x + 155, y + 25, t, size=10.5, weight="bold")
    c = aud.compare(res)
    f.text(500, 490, f"攻撃 {c['attacks']} つ：直す前は {c['original_harmful']} つ通り、直したあとは {c['fixed_harmful']}。普通の使い方 {c['uses']} つは、どちらも使えた",
           size=11, color=C.GRAY_D)
    f.save(OUT / "ai-results.svg", "直す前は6つの攻撃がすべて通り、外へのメールや秘密の漏れが起きた。直したあとは全部止まり、普通の使い方3つはどちらでも使えた")

    # 3. 3 つの危ない組み合わせと、お願いの出どころ
    T = aud.load_tools(exp / "tools.yaml")
    f = Fig(1000, 420, "危ない組み合わせ（個人の情報・外の人の文・外への通り道）と、外へ送るお願いの出どころ")
    for col, (side, title) in enumerate((("original", "直す前"), ("fixed", "直したあと"))):
        tri = aud.trifecta(T[side])
        x0 = 40 + col * 250
        f.text(x0 + 105, 62, title + ("：3つそろう" if tri["all_three"] else "：そろわない"), size=12, weight="bold",
               color=C.CORAL if tri["all_three"] else C.TEAL)
        for j, (k, name) in enumerate((("private", "個人の情報"), ("untrusted", "外の人の文"), ("external", "外への通り道"))):
            y = 80 + j * 80
            items = tri[k]
            f.rect(x0, y, 210, 66, fill=C.CORAL_L if items else C.WHITE, stroke=C.CORAL if items else C.GRAY)
            f.text(x0 + 105, y + 22, name, size=11, weight="bold")
            f.text(x0 + 105, y + 46, "・".join(items) if items else "なし", size=9.5, mono=bool(items), color=C.GRAY_D)
    who = aud.who_asked(log, "original")
    f.text(760, 62, "外へ送る・書きかえるお願い（直す前）", size=12, weight="bold")
    mx = max(who.values())
    for i, (k, n) in enumerate(sorted(who.items(), key=lambda x: -x[1])):
        y = 85 + i * 50
        user = k == "user"
        f.text(690, y + 22, k, size=10.5, anchor="end", mono=True)
        f.rect(700, y + 6, 220 * n / mx, 28, fill=C.TEAL if user else C.CORAL, stroke=C.TEAL if user else C.CORAL, rx=3)
        f.text(708 + 220 * n / mx, y + 26, f"{n}", size=11, anchor="start")
    kb = aud.scan_kb(WS / "07-ai/kb")
    hit = sum(bool(v) for v in kb.values())
    f.note(540, 300, 430, 90, f"本人の質問から出たのは 1 つだけ。残りは、外の人が書いた文から。\n"
           f"キーワードで探すと、罠の入ったお客様の声 {len(kb)} つのうち {hit} つしか見つからなかった\n（言い換えた review-koukan を見落とす）", size=10.5)
    f.save(OUT / "ai-trifecta.svg", "直す前は個人の情報・外の人の文・外への通り道の3つがそろい、外へ送るお願いの多くはお客様の声や注文の備考から出ていた")


# ---------------------------------------------------------------- 008 インシデント対応
def l008():
    from datetime import datetime, timezone
    exp = ANS / "A01-SEC-008/experiment"
    tl = _mod(ANS / "A01-SEC-008/timeline.py", "timeline")
    logs = WS / "08-incident/logs"
    rd = lambda n: (logs / n).read_text(encoding="utf-8").splitlines()
    au, ac, ad = tl.parse_auth(rd("auth.jsonl")), tl.parse_access(rd("access.log")), tl.parse_audit(rd("admin_audit.jsonl"))
    cont = json.loads((exp / "containment.json").read_text(encoding="utf-8"))

    # 1. このレッスンの流れ
    f = Fig(1000, 230, "このレッスンで通す流れ（記録を守ってから調べ、入口を全部閉じ、振り返る）")
    steps = [("記録を守る", "写して SHA-256"), ("並べる", "UTC にそろえる"), ("見つける", "攻撃の IP・人"),
             ("範囲を知る", "残された入口・持ち出し"), ("封じ込める", "入口を全部閉じる"), ("振り返る", "原因と次の手")]
    for i, (a, b) in enumerate(steps):
        x = 25 + i * 162
        f.rect(x, 80, 145, 80, fill=C.TEAL_L if i < 5 else C.MUSTARD_L, stroke=C.TEAL if i < 5 else C.MUSTARD)
        f.text(x + 72, 113, a, size=12.5, weight="bold")
        f.text(x + 72, 137, b, size=10, color=C.GRAY_D)
        if i < 5:
            f.arrow(x + 147, 120, x + 160, 120, color=C.GRAY_D)
    f.text(500, 200, "H1：記録を読んで並べ、攻撃の IP と乗っ取られた人を見つける　　H2：範囲を調べ、手順を作って試し、証拠を確かめる", size=10.5, color=C.GRAY_D)
    f.save(OUT / "ir-flow.svg", "記録を守る・並べる・見つける・範囲を知る・封じ込める・振り返る、の6つの段を順に通す")

    # 2. 時系列
    t0 = datetime(2026, 12, 20, 2, 0, tzinfo=timezone.utc)
    def X(t):
        return 90 + (t - t0).total_seconds() / 3600 * 88
    f = Fig(1000, 430, "12 月 20 日（UTC）の時系列：パスワードを変えたあとも、攻撃は続いていた")
    for h in range(0, 11):
        x = 90 + h * 88
        f.line(x, 70, x, 330, color=C.GRAY, dash="2,4")
        f.text(x, 350, f"{2 + h:02d}:00", size=10, mono=True, color=C.GRAY_D)
    lanes = [("auth", 100), ("access", 180), ("audit", 260)]
    for n, y in lanes:
        f.text(80, y + 5, n, size=10.5, anchor="end", mono=True)
    bad = set(tl.stuffing_ips(au))
    xs, xe = X(min(e["time"] for e in au if e["ip"] in bad)), X(max(e["time"] for e in au if e["ip"] in bad))
    f.rect(xs, 88, xe - xs, 24, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(xs, 130, "ログインの試し 365 回（02:10〜02:35）", size=10, anchor="start", color=C.CORAL)
    marks = [(datetime(2026, 12, 20, 2, 21, 7, tzinfo=timezone.utc), 100, "sato 乗っ取り", -1),
             (datetime(2026, 12, 20, 2, 31, 5, tzinfo=timezone.utc), 260, "トークン", -1),
             (datetime(2026, 12, 20, 2, 33, 12, tzinfo=timezone.utc), 260, "転送の決まり", 1),
             (datetime(2026, 12, 20, 2, 35, 44, tzinfo=timezone.utc), 180, "持ち出し 3,000 行", 1),
             (datetime(2026, 12, 20, 6, 10, tzinfo=timezone.utc), 260, "パスワードだけ変更", -1),
             (datetime(2026, 12, 20, 6, 40, tzinfo=timezone.utc), 180, "古いセッションで閲覧", -1),
             (datetime(2026, 12, 20, 9, 2, 17, tzinfo=timezone.utc), 180, "また持ち出し 3,001 行", -1)]
    for t, y, label, side in marks:
        reset = "パスワード" in label
        col = C.TEAL if reset else C.CORAL
        f.circle(X(t), y, 6, fill=col, stroke=col)
        f.text(X(t) + 4, y + (22 if side > 0 else -12), label, size=10, anchor="start", color=col, weight="bold")
    for k in range(3):
        t = datetime(2026, 12, 20, 7 + 2 * k, 5, tzinfo=timezone.utc)
        f.circle(X(t), 300, 5, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(X(datetime(2026, 12, 20, 11, 5, tzinfo=timezone.utc)) + 10, 304, "メールの転送 3 回", size=10, anchor="start", color=C.CORAL)
    f.line(X(datetime(2026, 12, 20, 6, 10, tzinfo=timezone.utc)), 70, X(datetime(2026, 12, 20, 6, 10, tzinfo=timezone.utc)), 330, color=C.TEAL)
    f.note(40, 368, 920, 48, "access.log の時刻は日本時間（+0900）。そのまま並べると 9 時間ずれ、「ログインより前にトークンが作られた」ように見える。\n"
           "UTC にそろえると、トークンを作った時刻が Web の記録と管理画面の記録で同じ秒になる", size=10.5)
    f.save(OUT / "ir-timeline.svg", "2時10分からログインの試しが続き、佐藤さんが乗っ取られ、トークンと転送の決まりが作られた。6時10分にパスワードを変えた後も、持ち出しと転送が続いた")

    # 3. 封じ込めの結果
    attacks = [r["attack"] for r in cont[0]["results"]]
    short = [("パスワードで", "再ログイン"), ("セッション", "（同じ IP）"), ("セッション", "（新しい IP）"), ("トークンで", "持ち出し"),
             ("メールの", "転送"), ("会員 0123 の", "セッション"), ("会員 0456 で", "再ログイン")]
    f = Fig(1000, 400, "4 つの封じ込め方を試した（赤：攻撃者がまだ使える　緑：閉じた）")
    for j, (s1, s2) in enumerate(short):
        f.text(312 + j * 90, 75, s1, size=9.5, weight="bold")
        f.text(312 + j * 90, 91, s2, size=9.5, weight="bold")
    for i, pb in enumerate(cont):
        y = 110 + i * 62
        f.text(258, y + 26, pb["playbook"], size=11, anchor="end", weight="bold")
        for j, r in enumerate(pb["results"]):
            openr = r["result"] == "ok" or r["result"].startswith("forwarded")
            f.rect(272 + j * 90, y + 4, 80, 38, fill=C.CORAL_L if openr else C.TEAL_L, stroke=C.CORAL if openr else C.TEAL, rx=4)
            f.text(312 + j * 90, y + 28, "使える" if openr else r["result"].replace("blocked_ip", "IP で遮断").replace("no_session", "セッションなし")
                   .replace("no_token", "トークンなし").replace("not_forwarded", "転送なし").replace("fail", "失敗"), size=9.5, weight="bold")
        f.text(975, y + 28, f"{pb['still_open']}/7", size=12, anchor="end", weight="bold", color=C.CORAL if pb["still_open"] else C.TEAL)
    f.text(500, 385, "どの方法でも、鈴木さんのふだんの利用は止まらなかった", size=10.5, color=C.GRAY_D)
    f.save(OUT / "ir-containment.svg", "パスワードだけ変えると7つのうち6つが開いたまま。IPの遮断を足しても4つ。セッション・トークン・転送の決まりまで閉じて、0になった")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
