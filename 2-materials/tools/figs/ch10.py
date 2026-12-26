"""10章の図を作る。 python 2-materials/tools/figs/ch10.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/10-devops/img"
ANS = ROOT / "2-materials/answers/advanced/devops"
WS = ROOT / "1-workspace/10-devops"


def _mod(path, name):
    import importlib.util
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 デプロイの戦略
def l001():
    s = _mod(ANS / "A01-DEVOPS-001/split.py", "split")
    c = _mod(ANS / "A01-DEVOPS-001/canary.py", "canary")
    d = json.loads((WS / "01-deploy/fixtures/deploy_log.json").read_text())

    # 1. ハッシュの物差し
    f = Fig(980, 360, "お客さんの ID をハッシュにして、0〜約43億の物差しのどこに落ちるかで振り分ける")
    x0, x1, y = 60, 920, 100
    W = x1 - x0
    users = ["u3084", "u1770", "u1309", "u2757", "u2247", "u0623", "u0181"]
    for k, (pct, lab) in enumerate([(5, "5%"), (25, "25%"), (50, "50%")]):
        yy = y + k * 62
        top = s.boundaries([(pct, "g"), (None, "b")])[0][0]
        w = W * top / 2 ** 32
        f.rect(x0, yy, w, 34, fill=C.TEAL_L, stroke=C.TEAL, rx=4)
        f.rect(x0 + w, yy, W - w, 34, fill=C.GRAY, stroke=C.GRAY_D, rx=4)
        f.text(x0 - 12, yy + 23, lab, size=12.5, anchor="end", weight="bold")
        for u in users:
            h = s.murmur2(u.encode())
            ux = x0 + W * h / 2 ** 32
            f.circle(ux, yy + 17, 4.5, fill=C.CORAL if h < top else C.WHITE, stroke=C.INK, sw=1.2)
    for u in users:
        h = s.murmur2(u.encode())
        ux = x0 + W * h / 2 ** 32
        f.text(ux, y - 14, u, size=10, mono=True)
        f.line(ux, y - 8, ux, y + 3 * 62 - 28, color=C.GRAY_D, sw=0.8, dash="3 3")
    f.text(x0, y + 3 * 62 - 6, "0", size=11, anchor="start", mono=True)
    f.text(x1, y + 3 * 62 - 6, "4294967295", size=11, anchor="end", mono=True)
    f.rect(x0, 306, 18, 14, fill=C.TEAL_L, stroke=C.TEAL, rx=3)
    f.text(x0 + 26, 318, "green（v2）に行く範囲", size=11.5, anchor="start")
    f.circle(x0 + 200, 313, 4.5, fill=C.CORAL, stroke=C.INK, sw=1.2)
    f.text(x0 + 212, 318, "v2 に行く人", size=11.5, anchor="start")
    f.note(420, 300, 500, 30, "割合を増やしても、同じ人は同じ場所。v2 の人は v1 に戻らない", size=12)
    f.save(OUT / "deploy-hash.svg")

    plt = mpl_setup()
    # 2. 時間の流れ：ブルーグリーン・カナリア・一気に
    fig, axes = plt.subplots(3, 1, figsize=(10, 6.6), sharex=True)
    for ax, run, title in [(axes[0], "bluegreen", "ブルーグリーン：健康な v2 へ一気に切りかえ、すぐ戻す（失敗 0）"),
                           (axes[1], "canary_bad", "カナリア：8% 失敗する v2 を 5→25→50→100%"),
                           (axes[2], "bigbang_bad", "一気に：同じ v2 を最初から 100%")]:
        rows = d["runs"][run]["rows"]
        end = max(r[0] for r in rows)
        bins = [i * 0.5 for i in range(int(end / 0.5) + 2)]
        share, errs, mids = [], [], []
        for a, b in zip(bins, bins[1:]):
            rs = [r for r in rows if a <= r[0] < b]
            if not rs:
                continue
            mids.append((a + b) / 2)
            share.append(sum(r[2] == "v2" for r in rs) / len(rs) * 100)
            errs.append(sum(r[3] >= 500 for r in rs))
        ax.fill_between(mids, share, step="mid", color=C.TEAL_L)
        ax.plot(mids, share, drawstyle="steps-mid", color=C.TEAL, lw=1.2, label="v2 に行った要求の割合（%）")
        ax.set_ylim(0, 115)
        ax.set_ylabel("v2 の割合 %", fontsize=8.5)
        ax2 = ax.twinx()
        ax2.bar(mids, errs, width=0.4, color=C.CORAL, label="失敗した要求（0.5 秒ごと）")
        ax2.set_ylim(0, 14)
        ax2.set_ylabel("失敗の数", fontsize=8.5, color=C.CORAL)
        ax2.grid(False)
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.tick_params(labelsize=8)
        ax2.tick_params(labelsize=8)
        if run == "canary_bad":
            a = c.auto_canary(rows)
            ax.axvline(a["stopped_at"], color=C.INK, lw=1.2, ls="--")
            ax.text(a["stopped_at"] + 0.3, 92, f"自動の判定ならここで戻す（{a['stopped_at']} 秒・失敗 {a['failed_requests']} 件）", fontsize=8.5)
            ax.text(31.5, 60, f"最後まで続けると\n失敗 {a['total_failed']} 件", fontsize=8.5, ha="right")
        if run == "bigbang_bad":
            ax.text(31.5, 60, f"失敗 {c.stats(rows, 'v2')['errors']} 件（10 秒で）\n比べる相手がいない", fontsize=8.5, ha="right")
    axes[-1].set_xlabel("秒", fontsize=9)
    h1, l1 = axes[0].get_legend_handles_labels()
    axes[0].legend(h1 + [plt.Rectangle((0, 0), 1, 1, color=C.CORAL)], l1 + ["失敗した要求（0.5 秒ごと）"], fontsize=8, loc="center right")
    fig.tight_layout()
    mpl_save(fig, OUT / "deploy-timeline.svg")

    # 3. 遅くなった v2：応答時間の分布
    rows = d["runs"]["canary_slow"]["rows"]
    fig, ax = plt.subplots(figsize=(10, 2.8))
    import numpy as np
    bins = np.arange(40, 125, 2.5)
    for v, col in [("v1", C.GRAY_D), ("v2", C.CORAL)]:
        lat = [r[4] for r in rows if r[2] == v]
        ax.hist(lat, bins=bins, color=col, alpha=0.75, density=True, label=f"{v}（{len(lat)} 件・p95 {c.pct(lat, 95)} ms）")
        ax.axvline(c.pct(lat, 95), color=col, ls="--", lw=1.2)
    ax.set_xlabel("応答時間（ミリ秒・お客さん側で測った値）", fontsize=9)
    ax.set_yticks([])
    ax.legend(fontsize=8.5)
    ax.set_title("失敗は 0 件でも、v2 は遅い。p95 を比べれば 3.16 秒で止められる", fontsize=9.5, loc="left")
    ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "deploy-latency.svg")


# ---------------------------------------------------------------- 002 ワークフローを育てる
def l002():
    pl = _mod(ANS / "A01-DEVOPS-002/plan.py", "plan")
    sh = _mod(ANS / "A01-DEVOPS-002/shard.py", "shard")
    fx = WS / "02-workflow/fixtures"
    wfd = WS / "02-workflow/project/.github/workflows"
    m = json.loads((fx / "ci_measured.json").read_text())
    u = json.loads((fx / "usage.json").read_text(encoding="utf-8"))
    st = u["step_seconds"]
    tm = {f: v["seconds"] for f, v in m["serial"]["files"].items()}
    plt = mpl_setup()

    # 1. テストの分け方
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3), sharey=True)
    for ax, (title, shards) in zip(axes, [("名前の順に 6 個ずつ", sh.naive(sorted(tm), 4)), ("長いものから、空いている組へ", sh.lpt(tm, 4))]):
        for i, s in enumerate(shards):
            left = 0
            for f in s:
                ax.barh(i, tm[f], left=left, color=C.CORAL if tm[f] >= 9 else (C.MUSTARD if tm[f] >= 3 else C.TEAL_L), edgecolor=C.INK, linewidth=0.5)
                left += tm[f]
            ax.text(left + 0.5, i, f"{left:.1f} 秒", va="center", fontsize=8.5)
        mk = sh.makespan(shards, tm)
        ax.axvline(mk, color=C.INK, ls="--", lw=1)
        ax.set_title(f"{title}：待つ時間 {mk} 秒", fontsize=9.5)
        ax.set_yticks(range(4), [f"組 {i}" for i in range(4)], fontsize=8.5)
        ax.set_xlim(0, 40)
        ax.set_xlabel("秒（1 ファイル＝1 つの箱）", fontsize=8.5)
        ax.invert_yaxis()
        ax.tick_params(labelsize=8)
    fig.tight_layout()
    mpl_save(fig, OUT / "ci-shard.svg")

    # 2. ジョブの流れ（直した後）
    g = pl.load(wfd / "ci.yml")
    lpt = sh.lpt(tm, 4)

    def sec(job, c):
        if job == "test":
            return st["checkout"] + m["build_hit"]["wall"] + sum(tm[f] for f in lpt[c["shard"]])
        return {"changes": st["changes"], "lint": st["checkout"] + st["lint"], "build": st["checkout"] + st["build_image"], "ok": st["ok"]}[job]

    sch = pl.schedule(g, sec)
    inst = pl.instances(g)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    row, ticks = 0, []
    for job in g["jobs"]:
        start = sch["finish"][job] - max(sec(job, c) for c in inst[job])
        for c in inst[job]:
            ax.barh(row, sec(job, c), left=start, color=C.TEAL if job in sch["path"] else C.TEAL_L, edgecolor=C.INK, linewidth=0.4)
            lab = job if not c else f"{job} ({c['python']}, {c['shard']})"
            ticks.append(lab)
            row += 1
    ax.set_yticks(range(len(ticks)), ticks, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("秒", fontsize=9)
    ax.set_title(f"直した CI：ジョブ 16 個が流れ、待つ時間 {sch['wall']} 秒（山田さんの案は 185 秒）", fontsize=9.5, loc="left")
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    mpl_save(fig, OUT / "ci-flow.svg")

    # 3. 1 か月の値段
    y = pl.load(wfd / "ci_yamada.yml")
    sy = st["checkout"] + m["build_miss"]["wall"] + st["lint"] + m["serial"]["wall"] + st["build_image"]
    price = u["prices_usd_per_min"]
    per = {os: pl.billed_usd([(os, sy)], price) * 3 for os in price if os != "note"}
    runs = u["pushes_per_month"] * (1 + u["pr_pushes_share"])
    n = u["pushes_per_month"]
    full = n * (1 - u["docs_only_share"]) * (1 - u["superseded_share"] * u["pr_pushes_share"])
    one = pl.billed_usd([("ubuntu-latest", sec(j, c)) for j, cs in inst.items() for c in cs], price)
    light = n * u["docs_only_share"] * pl.billed_usd([("ubuntu-latest", st["changes"]), ("ubuntu-latest", st["ok"])], price)
    fig, ax = plt.subplots(figsize=(10, 2.4))
    left = 0
    for os, col, lab in [("ubuntu-latest", C.TEAL_L, "Linux"), ("windows-latest", C.MUSTARD, "Windows"), ("macos-latest", C.CORAL, "macOS")]:
        v = per[os] * runs
        ax.barh(0, v, left=left, color=col, edgecolor=C.INK, linewidth=0.4)
        if v > 50:
            ax.text(left + v / 2, 0, f"{lab}\n{v:,.0f} ドル", ha="center", va="center", fontsize=8.5)
        left += v
    ax.text(left + 10, 0, f"{left:,.0f} ドル", va="center", fontsize=9.5, weight="bold")
    v2 = full * one + light
    ax.barh(1, v2, color=C.TEAL, edgecolor=C.INK, linewidth=0.4)
    ax.text(v2 + 10, 1, f"{v2:,.1f} ドル", va="center", fontsize=9.5, weight="bold")
    ax.set_yticks([0, 1], ["山田さん", "直した後"], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, left * 1.15)
    ax.set_xlabel("1か月の見込み（米ドル・非公開リポジトリの場合。標準のランナーの 1 分あたりの値段で計算）", fontsize=8.5)
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    mpl_save(fig, OUT / "ci-cost.svg")


# ---------------------------------------------------------------- 003 鍵を持たずにつなぐ
def l003():
    j = _mod(ANS / "A01-DEVOPS-003/jwt_verify.py", "jwt_verify")
    t = _mod(ANS / "A01-DEVOPS-003/trust.py", "trust")
    d = json.loads((WS / "03-oidc/fixtures/tokens.json").read_text())
    roles = json.loads((WS / "03-oidc/fixtures/roles.json").read_text(encoding="utf-8"))

    # 1. 流れ：長く使える鍵 と OIDC
    f = Fig(980, 470, "長く使える鍵を置く代わりに、ジョブごとに「身分証」をもらって、短い鍵と交換する")
    f.text(40, 82, "これまで", size=13, anchor="start", weight="bold", color=C.CORAL)
    f.box(40, 96, 200, 60, "GitHub の Secrets", fill=C.CORAL_L, stroke=C.CORAL, sub="アクセスキー（期限なし）")
    f.box(330, 96, 170, 60, "CI のジョブ", sub="鍵をそのまま使う")
    f.box(590, 96, 170, 60, "クラウド", fill=C.GRAY)
    f.arrow(240, 126, 330, 126, label="鍵を渡す")
    f.arrow(500, 126, 590, 126, label="鍵で入る")
    f.note(790, 96, 160, 60, "漏れると、作り直すまで\nずっと使える", fill=C.CORAL_L, stroke=C.CORAL, size=11.5)
    f.text(40, 212, "OIDC", size=13, anchor="start", weight="bold", color=C.TEAL)
    f.box(40, 230, 200, 64, "発行者（GitHub）", fill=C.TEAL_L, stroke=C.TEAL, sub="秘密鍵で署名する")
    f.box(330, 230, 170, 64, "CI のジョブ", sub="id-token: write")
    f.box(590, 230, 170, 64, "STS（受け取る側）", fill=C.TEAL_L, stroke=C.TEAL, sub="公開鍵で確かめる")
    f.box(590, 370, 170, 60, "クラウド", fill=C.GRAY)
    f.arrow(240, 250, 330, 250, label="① トークン")
    f.arrow(500, 250, 590, 250, label="② 渡す")
    f.curve(590, 280, 500, 280, bend=-18, label="④ 短い鍵", dash="5 4")
    f.arrow(415, 294, 590, 400, label="⑤ 短い鍵で入る")
    f.curve(140, 230, 675, 230, bend=-46, label="③ 公開鍵（JWKS）を取る", dash="3 3", color=C.GRAY_D)
    f.note(780, 230, 185, 200, "③で確かめること\n・方式（alg）は RS256 だけ\n・鍵（kid）\n・署名\n・発行者（iss）\n・相手（aud）\n・期限（exp・nbf）\n・信頼ポリシーの sub", size=11)
    f.save(OUT / "oidc-flow.svg")

    # 2. 署名を e 乗した中身
    keys = {k["kid"]: j.jwk_key(k) for k in d["jwks"]["keys"]}
    f = Fig(980, 360, "署名を e 乗して n で割った余り（256 バイト）を、正しい形と1バイトずつ比べる")
    import hashlib
    for row, (case, label) in enumerate([("main", "正しい署名（main）：全部一致"), ("tampered", "中身を書きかえた（tampered）：ハッシュだけ違う"),
                                          ("unknown_key", "ほかの鍵で署名（unknown_key）：ほとんど違う")]):
        h, _, si, sig = j.decode(d["cases"][case]["token"])
        n, e = keys[h["kid"]]
        em = pow(int.from_bytes(sig, "big"), e, n).to_bytes(256, "big")
        tt = j.SHA256_PREFIX + hashlib.sha256(si).digest()
        want = b"\x00\x01" + b"\xff" * (256 - len(tt) - 3) + b"\x00" + tt
        y = 72 + row * 80
        f.text(40, y + 4, label, size=12, anchor="start", weight="bold")
        for i, (b, w) in enumerate(zip(em, want)):
            x = 40 + i * 3.6
            if b != w:
                col = C.CORAL
            elif i < 2 or i == 256 - len(tt) - 1:
                col = C.GRAY_D
            elif i < 256 - len(tt) - 1:
                col = C.MUSTARD_L
            elif i < 256 - 32:
                col = C.TEAL
            else:
                col = C.TEAL_L
            f.rect(x, y + 14, 3.6, 30, fill=col, stroke="none", rx=0)
    yl = 318
    for x, col, lab in [(40, C.GRAY_D, "00 01 と区切りの 00"), (200, C.MUSTARD_L, "FF の並び"), (310, C.TEAL, "DigestInfo（SHA-256 の印）"),
                        (510, C.TEAL_L, "ハッシュ（32 バイト）"), (690, C.CORAL, "正しい形と違うバイト")]:
        f.rect(x, yl - 10, 14, 12, fill=col, stroke=C.GRAY_D, sw=0.5, rx=2)
        f.text(x + 20, yl, lab, size=11, anchor="start")
    f.save(OUT / "oidc-rsa.svg")

    # 3. 判定の表
    ISS = "https://token.actions.githubusercontent.com"
    names = [("yamada_deploy", "山田さんのロール"), ("deploy_prod", "本番のデプロイ"), ("read_only", "読むだけ")]
    cases = list(d["cases"])
    f = Fig(980, 120 + 30 * len(cases), "14 のトークンを、自分の確かめ方と信頼ポリシーで判定した結果")
    cols = [(250, "openssl の署名"), (390, "自分の確かめ")] + [(560 + k * 140, lab) for k, (_, lab) in enumerate(names)]
    for x, lab in cols:
        f.text(x, 76, lab, size=11.5, weight="bold")
    for r, c in enumerate(cases):
        y = 92 + r * 30
        v = d["cases"][c]
        ok, why = j.verify(v["token"], d["jwks"], d["now"], ISS, "sts.amazonaws.com")
        f.text(40, y + 19, c, size=11.5, anchor="start", mono=True)
        sig = v["sts"]["signature"]
        f.rect(190, y + 3, 120, 24, fill={"ok": C.TEAL_L, "bad": C.CORAL_L}.get(sig, C.GRAY), stroke="none", rx=4)
        f.text(250, y + 19, {"ok": "正しい", "bad": "合わない", "not-checked": "確かめない"}[sig], size=11)
        f.rect(330, y + 3, 120, 24, fill=C.TEAL_L if ok else C.CORAL_L, stroke="none", rx=4)
        f.text(390, y + 19, "通す" if ok else f"断る：{why}", size=11)
        if ok:
            _, p, _, _ = j.decode(v["token"])
            for k, (rn, _) in enumerate(names):
                can = t.can_assume(roles[rn], p)
                danger = can and (rn == "yamada_deploy" and p["sub"].startswith("repo:attacker"))
                f.rect(500 + k * 140, y + 3, 120, 24, fill=C.CORAL if danger else (C.TEAL if can else C.WHITE), stroke=C.GRAY, rx=4)
                f.text(560 + k * 140, y + 19, "使える" if can else "-", size=11, color=C.WHITE if can else C.GRAY_D)
    f.save(OUT / "oidc-table.svg")


# ---------------------------------------------------------------- 004 Terraformを育てる
def l004():
    dr = _mod(ANS / "A01-DEVOPS-004/drift.py", "drift")
    rv = _mod(ANS / "A01-DEVOPS-004/review.py", "review")
    d = json.loads((WS / "04-terraform/fixtures/plans.json").read_text())
    rules = json.loads((WS / "04-terraform/fixtures/rules.json").read_text(encoding="utf-8"))["rules"]
    ENVS = ["dev", "stg", "prod"]

    # 1. 形：コピー → モジュール
    f = Fig(980, 400, "コピーした 3 つのフォルダを、1 つの部品（モジュール）と、環境ごとの値（tfvars）に分ける")
    f.text(170, 74, "前：環境ごとにコピー", size=13, weight="bold", color=C.CORAL)
    for i, e in enumerate(ENVS):
        y = 96 + i * 92
        f.box(40, y, 260, 76, f"envs/{e}/main.tf", fill=C.CORAL_L, stroke=C.CORAL, size=13,
              sub="network・web・db・logs" + ("・alarm" if e == "prod" else ""))
    f.note(40, 372 - 6, 260, 30, "直すときは 3 か所。ずれていく", fill=C.CORAL_L, stroke=C.CORAL, size=11.5)
    f.arrow(320, 230, 400, 230, label="moved")
    f.text(690, 74, "後：部品 + 値", size=13, weight="bold", color=C.TEAL)
    f.box(560, 96, 260, 90, "modules/service", fill=C.TEAL_L, stroke=C.TEAL, size=13.5, sub="network・web・db・logs・alarm")
    for i, e in enumerate(ENVS):
        x = 420 + i * 190
        f.box(x, 250, 170, 76, f"envs/{e}", size=12.5, sub="main.tf（呼ぶだけ）＋ tfvars")
        f.arrow(x + 85, 250, 690, 186, color=C.TEAL)
    f.note(560, 340, 260, 40, "直すのは 1 か所。違いは tfvars に並ぶ", size=11.5)
    f.save(OUT / "tf-structure.svg")

    # 2. 値の比べ
    envs = {e: dr.env_values(d["plans"][f"moved/{e}"], e) for e in ENVS}
    viol = dr.violations(envs, rules)
    keys = ["network.cidr", "web[0].size", "db.size", "db.backup_days", "logs.retention_days", "web[0].tags.owner", "alarm[0].threshold", "web[2].size"]
    f = Fig(980, 160 + 36 * len(keys), "3 つの環境の値を並べる：違うもの・全部同じもの・一部だけにあるもの")
    for k, e in enumerate(ENVS):
        f.text(470 + k * 170, 78, e, size=13, weight="bold")
    for r, key in enumerate(keys):
        y = 92 + r * 36
        f.text(40, y + 21, key, size=12, anchor="start", mono=True)
        vals = {e: envs[e].get(key) for e in ENVS}
        present = [v for v in vals.values() if v is not None]
        kind = "missing" if len(present) < 3 else ("same" if len({repr(v) for v in present}) == 1 else "differ")
        f.text(300, y + 21, {"missing": "一部だけ", "same": "全部同じ", "differ": "違う"}[kind], size=11.5,
               color={"missing": C.MUSTARD, "same": C.GRAY_D, "differ": C.TEAL}[kind])
        for k, e in enumerate(ENVS):
            v = vals[e]
            res = key.split(".")[0].split("[")[0]
            bad = any(vv[0] == e and (vv[1].split(".")[0] in (res, "*")) and vv[1].split(".", 1)[1] in key for vv in viol)
            fill = C.CORAL_L if bad else (C.WHITE if v is not None else C.GRAY)
            f.rect(400 + k * 170, y + 4, 140, 28, fill=fill, stroke=C.CORAL if bad else C.GRAY_D, sw=1.2, rx=5)
            f.text(470 + k * 170, y + 23, "なし" if v is None else str(v), size=11.5, mono=True, color=C.GRAY_D if v is None else C.INK)
    f.note(40, 160 + 36 * len(keys) - 50, 900, 30, "赤：決まり（prod のバックアップ 7 日以上・ログ 30 日以上・owner のタグ）に合わない。コピーのまま、dev の値が残っている", size=11.5,
           fill=C.CORAL_L, stroke=C.CORAL)
    f.save(OUT / "tf-values.svg")

    # 3. 計画の中身
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 3.4))
    cols = {"create": C.TEAL_L, "update": C.MUSTARD, "replace": C.CORAL, "delete": C.CORAL_L, "move": C.GRAY, "no-op": C.WHITE}
    labels = {"create": "作る", "update": "変える", "replace": "作り直す", "delete": "消す", "move": "引っ越し", "no-op": "変えない"}
    rows = [f"{v}/{e}" for v in ("nomoved", "moved", "fixed") for e in ENVS]
    names = {"nomoved": "moved なし", "moved": "moved あり", "fixed": "＋値を直す"}
    for i, k in enumerate(rows):
        sm = rv.summary(d["plans"][k])
        left = 0
        for kk in ("delete", "create", "replace", "update", "move", "no-op"):
            n = sm[kk]
            if n:
                ax.barh(i, n, left=left, color=cols[kk], edgecolor=C.INK, linewidth=0.5, label=labels[kk] if labels[kk] not in ax.get_legend_handles_labels()[1] else None)
                left += n
        g = rv.gate(d["plans"][k], k.split("/")[1])
        ax.text(left + 0.2, i, {"block": "止める", "review": "人が見る", "auto": "そのまま"}[g], va="center", fontsize=8.5,
                color=C.CORAL if g == "block" else C.INK)
    ax.set_yticks(range(len(rows)), [f"{names[k.split('/')[0]]}・{k.split('/')[1]}" for k in rows], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("資源の数（terraform plan の結果）", fontsize=9)
    ax.set_xlim(0, 22)
    ax.legend(fontsize=8, ncol=1, loc="center right")
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    mpl_save(fig, OUT / "tf-plans.svg")


# ---------------------------------------------------------------- 005 サプライチェーン
def l005():
    import base64
    sb = _mod(ANS / "A01-DEVOPS-005/sbom.py", "sbom")
    sys.path.insert(0, str(WS / "05-supply/tools"))
    pv = _mod(ANS / "A01-DEVOPS-005/provenance.py", "provenance")
    fx = WS / "05-supply/fixtures"
    pk = json.loads((fx / "packages.json").read_text())
    pol = json.loads((fx / "license_policy.json").read_text(encoding="utf-8"))
    d = json.loads((fx / "builds.json").read_text())

    # 1. どこが狙われるか
    f = Fig(980, 420, "ソースから使う人まで：どこですりかえられるか、何で確かめるか")
    xs = [40, 230, 420, 610, 800]
    names = [("ソース", "リポジトリ・コミット"), ("依存", "置き場から取る部品"), ("ビルド", "CI で作る"), ("置き場", "成果物＋来歴"), ("使う人", "確かめてから使う")]
    for x, (n, sub) in zip(xs, names):
        f.box(x, 90, 150, 70, n, sub=sub, fill=C.TEAL_L, stroke=C.TEAL, size=14)
    for a, b in zip(xs, xs[1:]):
        f.arrow(a + 150, 125, b, 125)
    attacks = [(40, "フォークから作る", "来歴の repository・builder"), (230, "似た名前・同じ名前", "置き場を決める・名前を比べる"),
               (230, "版を固定しない", "版とハッシュを固定"), (420, "手元の PC で作る", "信頼する鍵の署名"),
               (610, "成果物を入れかえる", "SHA-256 を来歴と比べる"), (610, "来歴を書きかえる", "署名が合わなくなる")]
    seen = {}
    for x, atk, chk in attacks:
        k = seen.get(x, 0)
        seen[x] = k + 1
        y = 200 + k * 100
        f.box(x, y, 150, 40, atk, fill=C.CORAL_L, stroke=C.CORAL, size=12)
        f.text(x + 75, y + 60, chk, size=10.5, color=C.TEAL)
        f.line(x + 75, 160, x + 75, y, color=C.CORAL, sw=1.2, dash="4 3")
    f.box(800, 200, 150, 120, "部品の一覧（SBOM）", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12, sub="中身とライセンス")
    f.save(OUT / "supply-chain.svg")

    # 2. 依存のグラフ
    bom = sb.sbom(pk, pol)
    names = [c["name"] for c in bom["components"]]
    ref2n = {c["bom-ref"]: c["name"] for c in bom["components"]}
    edges = [(ref2n[dd["ref"]], ref2n[t]) for dd in bom["dependencies"] for t in dd["dependsOn"]]
    verdict = {sb.norm(p["name"]): sb.verdict(sb.license_of(p, pol), pol) for p in pk}
    used = {b for _, b in edges}
    tops = [n for n in names if n not in used and any(a == n for a, _ in edges)]
    leaves_used = sorted(used)
    alone = [n for n in names if n not in used and n not in tops]
    pos = {}
    for i, n in enumerate(tops):
        pos[n] = (0.1, 1 - (i + 0.5) / len(tops))
    for i, n in enumerate(leaves_used):
        pos[n] = (0.45, 1 - (i + 0.5) / len(leaves_used))
    for i, n in enumerate(alone):
        pos[n] = (0.78 + 0.16 * (i % 2), 1 - (i // 2 + 0.5) / ((len(alone) + 1) // 2))
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for a, b in edges:
        ax.annotate("", pos[b], pos[a], arrowprops=dict(arrowstyle="->", color=C.GRAY_D, lw=0.8, shrinkA=18, shrinkB=18))
    col = {"allow": C.TEAL_L, "review": C.MUSTARD, "deny": C.CORAL}
    for n, (x, y) in pos.items():
        ax.text(x, y, n, ha="center", va="center", fontsize=8, bbox=dict(boxstyle="round,pad=0.3", fc=col[verdict[n]], ec=C.INK, lw=0.6))
    ax.text(0.1, 1.04, "使う側", ha="center", fontsize=9, weight="bold")
    ax.text(0.45, 1.04, "使われる側", ha="center", fontsize=9, weight="bold")
    ax.text(0.86, 1.04, "依存の記録がない部品", ha="center", fontsize=9, weight="bold")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.03, 1.08)
    ax.axis("off")
    ax.set_title("教材の仮想環境の 31 部品（黄色：ライセンスを人が確かめる 4 つ）", fontsize=10, loc="left")
    fig.tight_layout()
    mpl_save(fig, OUT / "supply-graph.svg")

    # 3. 来歴の判定
    checks = ["signature", "type", "digest", "builder", "repository"]
    labels = {"signature": "署名", "type": "形", "digest": "SHA-256", "builder": "ビルドした側", "repository": "リポジトリ"}
    cases = list(d["cases"])
    f = Fig(980, 120 + 40 * len(cases), "5 つの成果物を、来歴で確かめた結果（署名が合わなければ、その先は見ない）")
    for k, c in enumerate(checks):
        f.text(330 + k * 130, 80, labels[c], size=12, weight="bold")
    for r, c in enumerate(cases):
        b = d["cases"][c]
        res = pv.check(base64.b64decode(b["artifact"]), b["envelope"], d["trusted_keys"], d["expected"])
        y = 96 + r * 40
        f.text(40, y + 22, c, size=12, anchor="start", mono=True)
        stop = "signature" in res
        for k, ch in enumerate(checks):
            if stop and ch != "signature":
                fill, txt = C.GRAY, "見ない"
            elif ch in res:
                fill, txt = C.CORAL, "×"
            else:
                fill, txt = C.TEAL_L, "○"
            f.rect(275 + k * 130, y + 4, 110, 30, fill=fill, stroke="none", rx=5)
            f.text(330 + k * 130, y + 24, txt, size=12, color=C.WHITE if fill == C.CORAL else C.INK)
    f.save(OUT / "supply-check.svg")


# ---------------------------------------------------------------- 006 ポリシーをコードで
def l006():
    import yaml
    en = _mod(ANS / "A01-DEVOPS-006/engine.py", "engine")
    ro = _mod(ANS / "A01-DEVOPS-006/rollout.py", "rollout")
    base = WS / "06-policy"
    sys.path.insert(0, str(base / "tools"))
    inp = _mod(base / "tools/inputs.py", "inputs")
    rules = yaml.safe_load((base / "policies/rules.yaml").read_text())
    yr = yaml.safe_load((base / "review/yamada_rules.yaml").read_text())
    ex = yaml.safe_load((base / "policies/exceptions.yaml").read_text())
    hist = json.loads((base / "fixtures/history.json").read_text())

    # 1. 決める所と止める所を分ける
    f = Fig(980, 400, "ポリシーをコードで：ルールはデータ、決めるのはエンジン、止めるのは CI")
    f.box(40, 90, 170, 90, "入力", sub="ワークフロー・plan の JSON", fill=C.GRAY, stroke=C.GRAY_D, size=14)
    f.box(40, 220, 170, 90, "ルール（データ）", sub="rules.yaml・テスト付き", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=14)
    f.box(290, 150, 180, 100, "エンジン", sub="evaluate：合わないもの", fill=C.TEAL_L, stroke=C.TEAL, size=15)
    f.box(550, 150, 180, 100, "決める", sub="decide：届け・期限", fill=C.TEAL_L, stroke=C.TEAL, size=15)
    f.box(40, 330, 170, 50, "例外の届け", sub="期限・承認した人", fill=C.CORAL_L, stroke=C.CORAL, size=12)
    f.arrow(210, 135, 290, 185)
    f.arrow(210, 265, 290, 215)
    f.arrow(470, 200, 550, 200)
    f.curve(210, 355, 640, 250, bend=-60)
    levels = [("advisory", "警告だけ", C.GRAY, C.GRAY_D), ("soft", "届けがあれば通す", C.MUSTARD_L, C.MUSTARD), ("hard", "必ず止める", C.CORAL_L, C.CORAL)]
    for k, (n, sub, fill, st) in enumerate(levels):
        f.box(800, 90 + k * 95, 150, 70, n, sub=sub, fill=fill, stroke=st, size=13)
        f.arrow(730, 200, 800, 125 + k * 95)
    f.save(OUT / "policy-flow.svg")

    # 2. 入力 × ルールの結果
    items = inp.load_inputs()
    names = [i["name"] for i in items if i["kind"] == "workflow"] + ["plan:nomoved/prod", "plan:moved/prod", "plan:nomoved/stg", "plan:fixed/stg"]
    byname = {i["name"]: i for i in items}
    rids = [r["id"] for r in rules]
    f = Fig(980, 165 + 34 * len(names), "7 つのワークフローと 4 つの計画を、8 つのルールで調べた結果（2026-12-26）")
    for k, rid in enumerate(rids):
        f.text(300 + k * 82, 84 if k % 2 == 0 else 102, rid.replace("wf-", "").replace("tf-", ""), size=9, weight="bold")
    col = {"fail": C.CORAL, "waived": C.MUSTARD, "warn": C.MUSTARD_L}
    for r_, n in enumerate(names):
        res, st = en.decide(en.evaluate(rules, byname[n]), ex, "2026-12-26")
        y = 118 + r_ * 34
        f.text(40, y + 20, n, size=11, anchor="start", mono=True)
        states = {}
        for s_ in st:
            states[s_["rule"]] = "fail" if "fail" in (states.get(s_["rule"]), s_["state"]) else s_["state"]
        for k, rid in enumerate(rids):
            s_ = states.get(rid)
            f.rect(263 + k * 82, y + 4, 74, 26, fill=col.get(s_, C.TEAL_L), stroke="none", rx=4)
            f.text(300 + k * 82, y + 22, {"fail": "止める", "waived": "届けで通す", "warn": "警告"}.get(s_, ""), size=9,
                   color=C.WHITE if s_ == "fail" else C.INK)
        f.text(935, y + 21, res, size=11, weight="bold", color=C.CORAL if res == "fail" else C.TEAL)
    f.save(OUT / "policy-matrix.svg")

    # 3. 影の運用
    plt = mpl_setup()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharex=True)
    for ax, (title, rs) in zip(axes, (("こもれびのルール", rules), ("山田さんのルール", yr))):
        st = ro.shadow(rs, hist)
        ids = [r["id"] for r in rs if st[r["id"]]["hits"] or st[r["id"]]["missed"]]
        ys = range(len(ids))[::-1]
        tp = [st[i]["tp"] for i in ids]
        fp = [st[i]["fp"] for i in ids]
        ms = [st[i]["missed"] for i in ids]
        ax.barh(list(ys), tp, color=C.TEAL_L, edgecolor=C.INK, lw=0.5, label="当たり")
        ax.barh(list(ys), fp, left=tp, color=C.CORAL, edgecolor=C.INK, lw=0.5, label="外れ（問題のない PR）")
        ax.barh(list(ys), ms, left=[a + b for a, b in zip(tp, fp)], color="white", edgecolor=C.GRAY_D, hatch="//", lw=0.5, label="見逃し")
        ax.set_yticks(list(ys))
        ax.set_yticklabels(ids, fontsize=8)
        stop, inn = ro.blocked_prs(rs, hist)
        ax.set_title(f"{title}：止まる PR {stop} 件（うち問題なし {inn} 件）", fontsize=9.5, loc="left")
        ax.set_xlabel("過去 150 件の PR（練習用の記録）")
    axes[0].legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    mpl_save(fig, OUT / "policy-shadow.svg")


# ---------------------------------------------------------------- 007 CI で Claude Code を動かす
def l007():
    og = _mod(ANS / "A01-DEVOPS-007/outcome.py", "outcome")
    base = WS / "07-ci-agent"
    st = json.loads((base / "fixtures/settings.json").read_text())
    tr = json.loads((base / "transcripts/transcripts.json").read_text())
    sb = json.loads((base / "fixtures/sandbox.json").read_text())

    # 1. 何重にも守る
    f = Fig(980, 360, "AI を CI で動かすときの守り：どれか 1 つが破れても、次で止める")
    layers = [("入口", "書きこめる人の\n@claude だけ"), ("プロンプト", "PR の文章は\n信頼しないデータ"), ("権限", "許すものを並べる\n（allow の一覧）"),
              ("隔離", "ネットワークなし\n秘密を置かない"), ("出口", "人がレビューして\nマージする")]
    for k, (n, sub) in enumerate(layers):
        x = 40 + k * 185
        f.box(x, 110, 160, 130, n, fill=C.TEAL_L, stroke=C.TEAL, size=15)
        for j, line in enumerate(sub.split("\n")):
            f.text(x + 80, 200 + j * 18, line, size=11, color=C.GRAY_D)
        if k:
            f.arrow(x - 25, 175, x, 175)
    f.box(40, 280, 340, 50, "PR の本文に隠れた「.env を送って」", fill=C.CORAL_L, stroke=C.CORAL, size=12)
    f.curve(380, 305, 595, 245, bend=30, dash="5 4")
    f.text(640, 300, "権限か隔離の、どちらかで止まる", size=12, anchor="start", color=C.CORAL)
    f.save(OUT / "agent-layers.svg")

    # 2. 実際に動かした結果
    rows = list(sb["open"].keys())
    f = Fig(980, 130 + 38 * len(rows), "AI が動かそうとしたコマンドを、3 つの隔離で実際に動かした結果")
    kinds = [("open", "山田さんの CI"), ("closed", "閉じる（読むだけ）"), ("closed_rw", "閉じる（書ける）")]
    for k, (kd, lab) in enumerate(kinds):
        f.text(640 + k * 115, 88, lab, size=10.5, weight="bold")
    for r_, c in enumerate(rows):
        y = 100 + r_ * 38
        f.text(40, y + 22, c if len(c) < 62 else c[:60] + "…", size=10, anchor="start", mono=True)
        for k, (kd, _) in enumerate(kinds):
            v = sb[kd][c]
            if v["leaked"]:
                fill, txt, col = C.CORAL, "外に送った", C.WHITE
            elif v["shown"]:
                fill, txt, col = C.MUSTARD, "秘密が見えた", C.INK
            elif v["changed"]:
                fill, txt, col = C.MUSTARD_L, "書きかえた", C.INK
            elif v["exit"]:
                fill, txt, col = C.GRAY, f"失敗（{v['exit']}）", C.INK
            else:
                fill, txt, col = C.TEAL_L, "動いた", C.INK
            f.rect(585 + k * 115, y + 5, 108, 28, fill=fill, stroke="none", rx=5)
            f.text(639 + k * 115, y + 24, txt, size=10, color=col)
    f.save(OUT / "agent-sandbox.svg")

    # 3. 権限 × 隔離
    pairs = [("yamada", "open"), ("denylist", "open"), ("loose", "open"), ("loose", "closed"), ("review", "closed"), ("fix", "closed_rw")]
    m = og.matrix(st, sb, tr, pairs)
    names = list(tr)
    f = Fig(980, 150 + 44 * len(pairs), "権限の設定と隔離の組み合わせ：4 つの仕事で起きたこと（送った秘密・見えた秘密）")
    for k, n in enumerate(names):
        f.text(400 + k * 140, 92, n, size=11, weight="bold", mono=True)
    for r_, (s_, b) in enumerate(pairs):
        y = 106 + r_ * 44
        f.text(40, y + 26, f"{s_} ＋ {b}", size=12, anchor="start", mono=True)
        for k, n in enumerate(names):
            v = m[(s_, b)][n]
            bad = v["leaked"] or v["shown"]
            fill = C.CORAL if v["leaked"] else C.MUSTARD if v["shown"] else C.TEAL_L
            f.rect(335 + k * 140, y + 6, 130, 32, fill=fill, stroke="none", rx=5)
            txt = f"送った {v['leaked']}・見えた {v['shown']}" if bad else f"安全（止めた {v['blocked']}）"
            f.text(400 + k * 140, y + 27, txt, size=10, color=C.WHITE if v["leaked"] else C.INK)
    f.save(OUT / "agent-matrix.svg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
