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


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
