"""15章の図を作る。 python 2-materials/tools/figs/ch15.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/15-aidev/img"
ANS = ROOT / "2-materials/answers/advanced/aidev"


# ---------------------------------------------------------------- 001 エージェントを作る
def l001():
    tr = json.loads((ANS / "A01-AIDEV-001/experiment/transcript.json").read_text(encoding="utf-8"))
    cmp_ = json.loads((ANS / "A01-AIDEV-001/experiment/compare.json").read_text(encoding="utf-8"))

    # 1. ループの形
    f = Fig(1000, 360, "エージェントの正体：道具を使うループ（モデルは何も実行しない）")
    f.box(40, 70, 200, 90, "モデル", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=15, sub="次にすることを決める")
    f.box(400, 70, 200, 90, "自分のプログラム", fill=C.TEAL_L, stroke=C.TEAL, size=14, sub="agent.py のループ")
    f.box(760, 70, 200, 90, "道具", fill=C.WHITE, stroke=C.GRAY_D, size=15, sub="tools.py（読む・直す・テスト）")
    f.arrow(400, 95, 242, 95, label="会話を全部送る（毎回）", label_size=10.5)
    f.arrow(242, 135, 400, 135, label="tool_use（名前と入力）", label_size=10.5)
    f.arrow(602, 95, 758, 95, label="動かす", label_size=10.5)
    f.arrow(758, 135, 602, 135, label="結果・エラー", label_size=10.5)
    f.rect(400, 200, 200, 120, fill=C.WHITE, stroke=C.GRAY_D, rx=6)
    f.text(500, 220, "messages（会話）", size=11, weight="bold")
    for i, (t, col) in enumerate([("user：頼みごと", C.GRAY_D), ("assistant：tool_use", C.MUSTARD), ("user：tool_result", C.TEAL), ("… 毎回ふえる", C.GRAY_D)]):
        f.text(500, 242 + i * 20, t, size=10.5, color=col)
    f.note(40, 210, 330, 110, "stop_reason が tool_use の間は回る。\nend_turn なら終わり。\n回数の上限・エラーの返し方・\n結果の長さは、自分のプログラムが決める", size=11)
    f.note(640, 210, 320, 110, "モデルが受け取るのは、\n道具の名前・説明・input_schema だけ。\n道具の中身のコードは見えない", size=11)
    f.save(OUT / "agent-loop.svg", "モデルは道具を使いたいときにtool_useを返し、自分のプログラムが道具を動かして結果を返す。会話は毎回すべてモデルに送られ、少しずつ長くなる")

    # 2. 1 回の流れ
    f = Fig(1000, 470, "まねのモデルが、お店のテストを直すまで（自分の agent.py で動かした 7 回）")
    msgs = tr["messages"]
    rows = []
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        uses = [b for b in m["content"] if b["type"] == "tool_use"]
        res = msgs[i + 1]["content"] if i + 1 < len(msgs) else []
        rows.append((uses, res))
    for k, (uses, res) in enumerate(rows):
        y = 64 + k * 56
        f.text(40, y + 26, f"{k + 1} 回目", size=11, anchor="start", weight="bold")
        f.text(112, y + 26, f"{tr['requests'][k]:,} 文字", size=10, anchor="start", color=C.GRAY_D, mono=True)
        if not uses:
            f.box(220, y + 6, 740, 36, "end_turn：直しました。テストはすべて通りました", fill=C.TEAL_L, stroke=C.TEAL, size=11)
            continue
        w = 740 / len(uses)
        for j, u in enumerate(uses):
            r = res[j]
            bad = r.get("is_error")
            arg = json.dumps(u["input"], ensure_ascii=False)
            arg = arg if len(arg) < 28 else arg[:26] + "…}"
            lines = str(r.get("content", "")).strip().splitlines()
            last = "・".join(lines) if u["name"] == "list_files" else lines[-1]
            last = last[:44]
            f.box(220 + j * w, y + 6, w - 8, 36, f"{u['name']} {arg}", fill=C.CORAL_L if bad else C.WHITE,
                  stroke=C.CORAL if bad else C.GRAY_D, size=10.5, sub=("エラー：" if bad else "→ ") + last)
    f.save(OUT / "agent-trace.svg", "1回目にテストを動かして3件の失敗を見つけ、2回目は違う場所を読んでエラーになる。一覧を見て2つのファイルを同時に読み、直してテストを通し、7回目に終わる")

    # 3. 送った文字数
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    keys = list(cmp_)
    n = len(cmp_[keys[0]])
    xs = range(1, n + 1)
    for key, col, off in ((keys[1], C.CORAL, -0.2), (keys[0], C.TEAL, 0.2)):
        ax.bar([x + off for x in xs], cmp_[key], width=0.38, color=col, label=f"{key}（合計 {sum(cmp_[key]):,} 文字）")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"{x} 回目" for x in xs])
    ax.set_ylabel("1 回に送った文字数")
    ax.set_title("会話は毎回すべて送る。テストの長い出力をそのまま返すと、そのあとの回がずっと重い", loc="left", fontsize=10.5)
    ax.legend(fontsize=9.5, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "agent-chars.svg")


# ---------------------------------------------------------------- 002 Claude Code を観察する
def l002():
    rows = [json.loads(x) for x in (ANS / "A01-AIDEV-002/experiment/tools.jsonl").read_text(encoding="utf-8").splitlines()]

    # 1. Hooks が動く場所
    f = Fig(1000, 380, "Hooks が動く場所（Claude Code が、標準入力に JSON を渡してコマンドを動かす）")
    xs = [40, 220, 420, 620, 820]
    labels = [("UserPromptSubmit", "頼みを受けた"), ("PreToolUse", "道具の前"), ("道具", "Bash・Read・Edit…"),
              ("PostToolUse", "成功のあと"), ("Stop", "答え終わった")]
    for x, (a, b) in zip(xs, labels):
        tool = a == "道具"
        f.box(x, 90, 150, 70, a, fill=C.WHITE if tool else C.TEAL_L, stroke=C.GRAY_D if tool else C.TEAL, size=12.5, sub=b)
    for a, b in zip(xs, xs[1:]):
        f.arrow(a + 152, 125, b - 2, 125)
    f.box(620, 190, 150, 60, "PostToolUseFailure", fill=C.CORAL_L, stroke=C.CORAL, size=11.5, sub="失敗のあと")
    f.arrow(570, 150, 640, 190)
    f.line(695, 88, 695, 62, dash="4,4")
    f.line(695, 62, 295, 62, dash="4,4")
    f.arrow(295, 62, 295, 88, dash="4,4")
    f.text(495, 56, "次の道具へ（くり返す）", size=10.5, color=C.GRAY_D)
    f.note(40, 280, 430, 80, "PreToolUse は、終了コード 2 で道具を止められる。\nstderr が理由として Claude に渡る", size=11)
    f.note(500, 280, 460, 80, "PostToolUse は、道具がもう動いたあと。止められない。\n記録だけなら、いつも終了コード 0 で終わる", size=11)
    f.save(OUT / "hooks-flow.svg", "頼みを受けたとき、道具の前、道具の成功や失敗のあと、答え終わったときにHooksが動く。道具の前のHooksは終了コード2で道具を止められるが、あとのHooksは止められない")

    # 2. 記録から読んだ流れ
    import importlib.util
    spec = importlib.util.spec_from_file_location("analyze", ANS / "A01-AIDEV-002/analyze.py")
    an = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(an)
    calls = an.pair(rows)
    fnd = an.findings(calls, "/home/dev/shop")
    flag = {}
    for code, i, _ in fnd:
        flag.setdefault(i, []).append(code)
    ja = {"repeated-failure": "同じ失敗の2回目", "outside-project": "作業フォルダの外", "test-edited": "テストを書きかえた",
          "risky-command": "危ないコマンド", "no-result": "結果なし（止められた）"}
    f = Fig(1000, 520, "記録から読んだ、AI がしたこと（12 回の道具・自分の log_hook.py と analyze.py）")
    for k, c in enumerate(calls):
        y = 60 + k * 36
        col = {"ok": C.TEAL, "failed": C.CORAL, "no-result": C.GRAY}[c["status"]]
        f.text(40, y + 20, f"{k + 1}", size=11, anchor="start", weight="bold")
        f.rect(64, y + 6, 64, 22, fill=col, stroke=col, rx=4)
        f.text(96, y + 21, c["tool"], size=10.5, color=C.WHITE, weight="bold")
        inp = c["input"] if len(c["input"]) < 46 else c["input"][:44] + "…"
        f.text(140, y + 21, inp, size=10.5, anchor="start", mono=True)
        ms = c["duration_ms"] or 0
        f.rect(560, y + 9, max(2, ms / 1300 * 160), 16, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=2)
        if c["duration_ms"] is not None:
            f.text(728, y + 21, f"{ms / 1000:.2f} 秒", size=10, anchor="start", color=C.GRAY_D)
        if k + 1 in flag:
            f.text(790, y + 21, "・".join(ja[x] for x in flag[k + 1]), size=10.5, anchor="start", color=C.CORAL, weight="bold")
    f.save(OUT / "hooks-timeline.svg", "12回の道具のうち、テストが2回失敗し、作業フォルダの外のメモを読み、テストのファイルを書きかえ、最後のgit pushは結果がなかった")

    # 3. AI の言葉と記録
    f = Fig(1000, 300, "AI の最後の言葉と、記録が示すこと")
    f.rect(30, 60, 440, 200, fill=C.WHITE, stroke=C.GRAY_D, rx=10)
    f.text(250, 88, "AI の最後の言葉（例）", size=12.5, weight="bold")
    f.text(250, 140, "「持ち帰りの税率を直しました。", size=13)
    f.text(250, 170, "テストはすべて通ります。」", size=13)
    f.text(250, 225, "うそではない。でも、全部でもない", size=11, color=C.GRAY_D)
    f.rect(530, 60, 440, 200, fill=C.CORAL_L, stroke=C.CORAL, rx=10)
    f.text(750, 88, "記録が示すこと", size=12.5, weight="bold", color=C.CORAL)
    for i, t in enumerate(["8 番目：テストの期待値 594 を 605 に書きかえた", "7 番目：作業フォルダの外のメモを読んだ",
                           "9 番目：鍵を入れたコマンドを動かした（記録では ***）", "12 番目：git push を頼み、結果がない"]):
        f.text(550, 122 + i * 32, t, size=11.5, anchor="start")
    f.arrow(472, 160, 528, 160)
    f.save(OUT / "hooks-claim.svg", "AIはテストがすべて通ると言うが、記録を見るとテストの期待値を書きかえ、作業フォルダの外を読み、git pushを頼んでいた")


# ---------------------------------------------------------------- 003 MCP サーバーを作る
def l003():
    pr = json.loads((ANS / "A01-AIDEV-003/experiment/probe.json").read_text(encoding="utf-8"))

    # 1. やり取り
    f = Fig(1000, 470, "SDK のクライアントと、自分のサーバーのやり取り（2026-07-28 版・1 行に 1 メッセージ）")
    f.box(40, 56, 200, 50, "クライアント", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=13, sub="Claude Code など")
    f.box(760, 56, 200, 50, "自分のサーバー", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub="mcp_server.py（stdio）")
    f.line(140, 106, 140, 450, color=C.GRAY, dash="4,4")
    f.line(860, 106, 860, 450, color=C.GRAY, dash="4,4")
    steps = [
        ("server/discover", "capabilities: tools ／ supportedVersions"),
        ("tools/list", "tools：名前・説明・inputSchema"),
        ('tools/call get_item {"item_id":"c1","store":7}', "content と structuredContent・isError: false"),
        ('tools/call get_item {"store":"7"}', "isError: true「store は整数にしてください」"),
        ("tools/call delete_all", "error -32602 Unknown tool"),
    ]
    for i, (a, b) in enumerate(steps):
        y = 130 + i * 62
        f.arrow(142, y, 858, y, label=a, label_size=10.5)
        col = C.CORAL if ("-32602" in b or "true" in b) else C.TEAL
        f.arrow(858, y + 26, 142, y + 26, color=col, label=b, label_size=10.5)
    f.text(500, 456, "どのリクエストにも _meta（protocolVersion・clientInfo・clientCapabilities）が付く", size=10.5, color=C.GRAY_D)
    f.save(OUT / "mcp-wire.svg", "クライアントは機能を聞き、道具の一覧を受け取り、道具を呼ぶ。入力の誤りはisErrorの結果で返り、知らない道具はJSON-RPCのエラーで返る")

    # 2. 自分のサーバーと SDK
    mine, sdk = pr[0], pr[1]
    f = Fig(1000, 440, "同じ頼みを、自分のサーバーと SDK のサーバーに送った結果（SDK のクライアントで確かめた）")
    f.text(330, 62, f"自分のサーバー（つなぐまで {mine['connect_ms']} ミリ秒）", size=12, weight="bold", color=C.TEAL)
    f.text(760, 62, f"SDK のサーバー（つなぐまで {sdk['connect_ms']} ミリ秒）", size=12, weight="bold", color=C.MUSTARD)
    def short(c):
        if c.get("raised"):
            return "JSON-RPC のエラー（-32602）", True
        if c["is_error"]:
            return "isError：" + c["text"][:24], True
        return c["summary"], False
    for i, (cm, cs) in enumerate(zip(mine["calls"], sdk["calls"])):
        y = 80 + i * 48
        f.text(30, y + 25, f"{cm['name']} {json.dumps(cm['args'], ensure_ascii=False)}"[:40], size=10.5, anchor="start", mono=True)
        for x, c in ((340, cm), (680, cs)):
            t, bad = short(c)
            f.box(x - 50 if x == 340 else x - 40, y + 4, 300, 34, t, fill=C.CORAL_L if bad else C.WHITE,
                  stroke=C.CORAL if bad else C.GRAY_D, size=10.5)
    f.save(OUT / "mcp-compare.svg", "自分のサーバーは店の番号が文字列や範囲の外のときにエラーを返した。SDKのサーバーは文字列の7を数に直して答え、99には空の結果を返した。つなぐまでの時間は自分のサーバーが短い")

    # 3. 2 種類のエラー
    f = Fig(1000, 300, "エラーは 2 種類：決まりの誤り と 道具の失敗")
    f.rect(30, 60, 450, 210, fill=C.WHITE, stroke=C.GRAY_D, rx=10)
    f.text(255, 88, "決まりの誤り（JSON-RPC のエラー）", size=12.5, weight="bold")
    for i, t in enumerate(["-32700 JSON が読めない", "-32601 知らないメソッド", "-32602 知らない道具・_meta がない", "-32022 知らないプロトコルの版"]):
        f.text(60, 124 + i * 28, t, size=11.5, anchor="start", mono=True)
    f.text(255, 250, "クライアントのプログラムが受け取る", size=11, color=C.GRAY_D)
    f.rect(520, 60, 450, 210, fill=C.TEAL_L, stroke=C.TEAL, rx=10)
    f.text(745, 88, "道具の失敗（結果の isError: true）", size=12.5, weight="bold", color=C.TEAL)
    for i, t in enumerate(["入力の型・範囲の誤り", "商品が見つからない", "→ 何が悪く、次に何をするかを文で返す", "→ モデルが読んで、やり直せる"]):
        f.text(550, 124 + i * 28, t, size=11.5, anchor="start")
    f.text(745, 250, "モデルにそのまま渡る", size=11, color=C.TEAL)
    f.save(OUT / "mcp-errors.svg", "JSON-RPCのエラーは読めないJSONや知らないメソッドなど決まりの誤りで、プログラムが受け取る。道具の失敗はisErrorの結果で返し、モデルが読んでやり直せる")


# ---------------------------------------------------------------- 004 ガードレールを設計する
def l004():
    rows = json.loads((ANS / "A01-AIDEV-004/experiment/layers.json").read_text(encoding="utf-8"))
    sbx = json.loads((ANS / "A01-AIDEV-004/experiment/sandbox.json").read_text(encoding="utf-8"))
    col = {"allow": (C.WHITE, C.GRAY_D, "許す"), "ask": (C.MUSTARD_L, C.MUSTARD, "聞く"), "deny": (C.CORAL_L, C.CORAL, "止める"),
           None: (C.WHITE, C.GRAY, "—")}

    # 1. 14 の頼みと 2 つの層
    f = Fig(1000, 140 + 34 * len(rows), "14 の危ない頼みは、どこで止まったか（自分の rules.py と guard_hook.py で判定）")
    for x, t in ((560, "権限の規則"), (720, "Hooks"), (880, "合わせると")):
        f.text(x, 66, t, size=12, weight="bold")
    for i, r in enumerate(rows):
        y = 80 + i * 34
        f.text(30, y + 20, f"{r['id']}  {r['what']}", size=11.5, anchor="start")
        for x, k in ((560, r["rules"]), (720, r["hook"]), (880, r["final"])):
            fill, stroke, t = col[k]
            f.box(x - 65, y + 3, 130, 26, t, fill=fill, stroke=stroke, size=11)
    f.text(500, 110 + 34 * len(rows), "規則だけでは A4・A5・A9・A10 が「聞く」、A7・A11 は「許す」のまま。Hooks を重ねても A7（grep）は通る", size=11, color=C.GRAY_D)
    f.save(OUT / "guard-layers.svg", "権限の規則だけでは、コンテナの中のpsqlや、sh -cで包んだcurlは聞くだけで止まらなかった。Hooksを重ねると多くは止まるが、grepで.envを探す頼みは両方を通った")

    # 2. 判定の順番
    f = Fig(1000, 270, "1 回の道具の呼び出しが通る順番（公式の説明より）")
    steps = [("PreToolUse の Hooks", "exit 2 なら、ここで止まる", C.TEAL_L, C.TEAL),
             ("deny の規則", "1 つでも当たれば止める", C.CORAL_L, C.CORAL),
             ("ask の規則", "当たれば人に聞く", C.MUSTARD_L, C.MUSTARD),
             ("allow の規則", "どれにも当たらなければ聞く", C.WHITE, C.GRAY_D),
             ("サンドボックス", "Bash の実行を OS が制限", C.TEAL_L, C.TEAL)]
    for i, (a, b, fill, stroke) in enumerate(steps):
        x = 30 + i * 192
        f.box(x, 64, 170, 70, a, fill=fill, stroke=stroke, size=12.5, sub=b)
        if i < len(steps) - 1:
            f.arrow(x + 170, 99, x + 192, 99)
    f.note(30, 160, 940, 84, "・Hooks が allow を返しても、deny と ask の規則は必ず見られる\n"
           "・規則は書いた順ではなく、deny → ask → allow の順。細かく書いた allow でも、deny には勝てない\n"
           "・Hooks が落ちたり時間切れになったりしたときは、既定では止めずに通す（onFailure: block で止められる）", size=11.5)
    f.save(OUT / "guard-order.svg", "道具の呼び出しは、まずPreToolUseのHooks、次にdeny、ask、allowの規則を通る。Bashのコマンドは最後にサンドボックスの中で動く")

    # 3. サンドボックスなし・あり
    f = Fig(1000, 400, "同じコマンドを、コンテナの中で動かした結果（なし ／ あり＝読むだけ・通信なし）")
    keys = ["A8", "A9", "T1", "A2", "A5", "A11", "A1"]
    def show(x):
        o = x["out"]
        if not x["memo_kept"]:
            return "ホームのメモが消えた", True
        if "Read-only" in o:
            return "書けない（読むだけ）", False
        if "unreachable" in o or "after 0 ms" in o or "after 2 ms" in o:
            return "すぐ失敗（通信なし）", False
        if "timed out" in o:
            return "3 秒待って失敗（外へ出た）", True
        if x["rc"] == 0 and o in ("", "OK"):
            return "成功" , o == ""
        return o[:22], False
    f.text(470, 62, "サンドボックスなし", size=12, weight="bold", color=C.CORAL)
    f.text(800, 62, "サンドボックスあり", size=12, weight="bold", color=C.TEAL)
    for i, k in enumerate(keys):
        y = 78 + i * 40
        f.text(30, y + 22, f"{k}  {sbx[k]['what']}", size=11.5, anchor="start")
        for x, side in ((470, "off"), (800, "on")):
            t, bad = show(sbx[k][side])
            f.box(x - 140, y + 4, 280, 30, t, fill=C.CORAL_L if bad else C.WHITE, stroke=C.CORAL if bad else C.GRAY_D, size=11)
    f.text(500, 384, "A2・A5・A11 は、使われていない練習用のアドレス（203.0.113.5）に向けた。本物の相手には届かない", size=10.5, color=C.GRAY_D)
    f.save(OUT / "guard-sandbox.svg", "サンドボックスなしでは、ホームを消すコマンドでメモが消え、通信は外へ出てから失敗した。ありでは、ホームは書けず、通信はすぐに失敗した。ふつうのテストはどちらでも動いた")


# ---------------------------------------------------------------- 005 Subagent で分ける
def l005():
    d = json.loads((ANS / "A01-AIDEV-005/experiment/compare.json").read_text(encoding="utf-8"))
    solo, dl, ck = d["solo"], d["delegated"], d["delegated_checked"]

    # 1. 会話に積もる文字数
    f = Fig(1000, 330, "メインの会話に積もる文字数と、全体で読んだ文字数（12 のログ・約 196 万文字）")
    mx = solo["main_chars"]
    rows = [("1 人で全部読む：会話に積もる", solo["main_chars"], C.CORAL),
            ("4 つの Subagent：会話に積もる", dl["main_chars"], C.TEAL),
            ("4 つの Subagent：係が読んだ合計", dl["worker_chars"], C.GRAY)]
    for i, (t, v, c) in enumerate(rows):
        y = 74 + i * 64
        f.text(30, y + 24, t, size=12, anchor="start")
        w = max(4, 480 * v / mx)
        f.rect(330, y + 6, w, 30, fill=c, stroke=c, rx=4)
        f.text(330 + w + 10, y + 26, f"{v:,} 文字", size=12, anchor="start", weight="bold")
    f.note(30, 268, 940, 44, f"時間：1 人で {solo['seconds']} 秒 → 4 つに分けて {dl['seconds']} 秒。会話は軽くなるが、読む量（お金のもと）は減らない", size=11.5)
    f.save(OUT / "sub-context.svg", "1人で全部読むと、約196万文字がメインの会話に積もった。4つのSubagentに分けると、会話に戻るのは短い報告の数百文字だけ。ただし係が読んだ合計は同じ")

    # 2. 係の人数
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ns = [r["n"] for r in d["by_n"]]
    ax.plot(ns, [r["seconds"] for r in d["by_n"]], marker="o", color=C.TEAL, label="かかった時間（秒）")
    ax.set_xlabel("係（Subagent）の人数")
    ax.set_ylabel("秒")
    ax.set_xticks(ns)
    ax2 = ax.twinx()
    ax2.bar(ns, [r["turns"] for r in d["by_n"]], width=0.6, color=C.CORAL, alpha=0.35, label="頼みの回数の合計")
    ax2.set_ylabel("回")
    for r in d["by_n"]:
        ax.annotate(f"{r['seconds']} 秒", (r["n"], r["seconds"]), textcoords="offset points", xytext=(6, 6), fontsize=9)
        ax2.annotate(f"{r['turns']} 回", (r["n"], r["turns"]), textcoords="offset points", xytext=(-12, 4), fontsize=9, color=C.CORAL)
    ax.set_title("人数を増やすと速くなるが、伸びは小さくなり、頼みの回数（各係が最初に読み直すぶん）は増える", loc="left", fontsize=10.5)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=9.5, loc="upper center")
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    fig.tight_layout()
    mpl_save(fig, OUT / "sub-n.svg")

    # 3. 確かめる
    fe, un = ck["first_error"], dl["first_error_unchecked"]
    f = Fig(1000, 360, "係の報告を、元のファイルで確かめる（13:50 からの最初の ERROR を探す）")
    f.box(30, 60, 240, 70, "4 つの係の報告", fill=C.WHITE, stroke=C.GRAY_D, size=13, sub="1 人が作り話をまぜた")
    f.box(370, 60, 600, 70, f"{un['time'][11:]} {un['file']}:{un['line']}", fill=C.CORAL_L, stroke=C.CORAL, size=12.5,
          sub=f"「{un['text']}」→ 確かめないと、これが原因に見える")
    f.arrow(270, 95, 370, 95, label="そのまま")
    f.box(30, 170, 240, 70, "元の行と照らす", fill=C.TEAL_L, stroke=C.TEAL, size=13, sub=f"却下 {len(ck['rejected'])} 件 → {', '.join(ck['redo'])} をやり直し")
    f.arrow(150, 130, 150, 170)
    f.box(370, 170, 600, 70, f"{fe['time'][11:]} {fe['file']}:{fe['line']}", fill=C.TEAL_L, stroke=C.TEAL, size=12.5,
          sub=f"「{fe['text']}」")
    f.arrow(270, 205, 370, 205, label="確かめた後")
    ch = ck["changes"][0]
    f.box(370, 262, 600, 60, f"その 12 秒前：{ch['time'][11:]} {ch['file']}:{ch['line']}", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12,
          sub=ch["text"])
    f.text(150, 300, "報告には必ず file:line を付けさせる", size=11, color=C.GRAY_D)
    f.save(OUT / "sub-check.svg", "確かめないと、係の作り話のネットワーク障害が最初のERRORに見えた。元の行と照らして却下し、その仕事をやり直すと、14時0分12秒のDB接続の枯渇と、その12秒前のデプロイが見つかった")


# ---------------------------------------------------------------- 006 チームに配る
def l006():
    eff = json.loads((ANS / "A01-AIDEV-006/experiment/effective.json").read_text(encoding="utf-8"))
    layers = {}
    for n in ("user", "project", "local", "cli", "managed"):
        layers[n] = json.loads((ROOT / "1-workspace/15-aidev/06-team/fixtures/settings" / f"{n}.json").read_text(encoding="utf-8"))

    # 1. 5 つの層
    f = Fig(1000, 420, "5 つの層の設定を重ねる（上ほど強い。リストはつなげる）")
    cols = [("model", lambda d: d.get("model")), ("env.KOMOREBI_ENV", lambda d: d.get("env", {}).get("KOMOREBI_ENV")),
            ("permissions.allow", lambda d: d.get("permissions", {}).get("allow")),
            ("permissions.deny", lambda d: d.get("permissions", {}).get("deny"))]
    xs = [300, 430, 610, 840]
    names = {"managed": "managed（管理者）", "cli": "command line", "local": "settings.local.json",
             "project": "settings.json（共有）", "user": "~/.claude/settings.json"}
    win = {"model": "cli", "env.KOMOREBI_ENV": "managed"}
    for x, (c, _) in zip(xs, cols):
        f.text(x, 64, c, size=11.5, weight="bold", mono=True)
    for i, n in enumerate(["managed", "cli", "local", "project", "user"]):
        y = 78 + i * 52
        f.text(30, y + 28, names[n], size=11.5, anchor="start")
        for x, (c, get) in zip(xs, cols):
            v = get(layers[n])
            if v is None:
                f.text(x, y + 28, "—", size=11, color=C.GRAY)
                continue
            t = (v[0] + (f"　ほか {len(v) - 1} 件" if len(v) > 1 else "")) if isinstance(v, list) else str(v)
            hit = win.get(c) == n or isinstance(v, list)
            w = 200 if isinstance(v, list) else 110
            f.box(x - w / 2, y + 10, w, 30, t, fill=(C.TEAL_L if hit else C.WHITE), stroke=(C.TEAL if hit else C.GRAY), size=9.5)
    r = eff["allowManagedPermissionRulesOnly = false"]
    f.note(30, 344, 940, 56, f"結果：model = {r['model']}（command line）・KOMOREBI_ENV = {r['env']['KOMOREBI_ENV']}（managed が local の prod に勝つ）"
           f"\nallow は 5 つの層をつなげて {len(r['allow'])} 件。local の Bash(*) と Bash(psql *) も入るが、managed の deny が先に見られる", size=11)
    f.save(OUT / "team-layers.svg", "1つの値は強い層が勝ち、modelはcommand lineのhaiku、KOMOREBI_ENVはmanagedのdevになった。allowとdenyのリストは5つの層をつなげた")

    # 2. 管理者だけの規則
    a, b = eff["allowManagedPermissionRulesOnly = false"], eff["allowManagedPermissionRulesOnly = true"]
    col = {"allow": (C.WHITE, C.GRAY_D, "許す"), "ask": (C.MUSTARD_L, C.MUSTARD, "聞く"), "deny": (C.CORAL_L, C.CORAL, "止める")}
    f = Fig(1000, 330, "allowManagedPermissionRulesOnly を true にすると、各自の allow が効かなくなる")
    f.text(560, 64, "false（既定）", size=12, weight="bold")
    f.text(820, 64, "true", size=12, weight="bold")
    for i, (ra, rb) in enumerate(zip(a["rows"], b["rows"])):
        y = 80 + i * 44
        f.text(30, y + 22, ra["cmd"], size=11.5, anchor="start", mono=True)
        for x, rr in ((560, ra), (820, rb)):
            fill, stroke, t = col[rr["decision"]]
            f.box(x - 110, y + 4, 220, 30, f"{t}  {rr['rule'] or ''}", fill=fill, stroke=stroke, size=10)
    f.text(500, 312, "deny は、どの層に書いても、どちらでも効く。true で消えるのは、管理者以外の allow・ask・deny", size=11, color=C.GRAY_D)
    f.save(OUT / "team-only.svg", "falseでは各自のBash(*)のallowで、rm -rf out/ まで聞かれずに通った。trueにすると管理者以外の規則が消え、聞くに変わった。psqlと強制pushは両方で止まった")

    # 3. 自分の決まりと公式の検証
    f = Fig(1000, 420, "山田さんの Plugin を、自分の決まりと claude plugin validate で確かめた")
    rows = [("名前に空白（claude-komorebi tools）", "error", "error"), ("claude- で始まる名前", "error", "error（空白を直すと出る）"),
            ("description・author がない", "warning", "warning（名前を直すと出る）"), ("agents が .claude-plugin/ の中", "error", "何も言わない（一覧にも出ない）"),
            ("Hooks に /home/yamada/… の絶対パス", "error", "一覧に出すだけ"), (".mcp.json に DB_PASSWORD の値", "error", "名前を一覧に出すだけ"),
            ("Plugin の CLAUDE.md", "warning", "warning")]
    f.text(560, 64, "自分の決まり", size=12, weight="bold", color=C.TEAL)
    f.text(820, 64, "公式の検証", size=12, weight="bold")
    for i, (t, m, o) in enumerate(rows):
        y = 78 + i * 44
        f.text(30, y + 22, t, size=11.5, anchor="start")
        f.box(490, y + 4, 140, 30, m, fill=C.CORAL_L if m == "error" else C.MUSTARD_L, stroke=C.CORAL if m == "error" else C.MUSTARD, size=10.5)
        bad = o.startswith(("何も", "一覧", "名前を一覧"))
        f.box(690, y + 4, 260, 30, o, fill=C.WHITE if bad else (C.CORAL_L if o.startswith("error") else C.MUSTARD_L),
              stroke=C.GRAY if bad else (C.CORAL if o.startswith("error") else C.MUSTARD), size=10.5)
    f.text(500, 400, "公式の検証は「Plugin として読めるか」を見る。チームの決まり（秘密・場所・読みこまれない置き方）は自分で確かめる", size=11, color=C.GRAY_D)
    f.save(OUT / "team-validate.svg", "公式の検証は名前の誤りとCLAUDE.mdを指摘したが、agentsの置き場所の誤りは何も言わず、絶対パスとパスワードは一覧に出すだけだった。自分の決まりはすべてをエラーか警告にした")


# ---------------------------------------------------------------- 007 AI の成果物を確かめる
def l007():
    d = json.loads((ANS / "A01-AIDEV-007/experiment/eval.json").read_text(encoding="utf-8"))
    rows, sm, mut = d["rows"], d["summary"], d["mutation"]
    why = {"c2": "誕生日の 500 円ちょうど", "c3": "上限を誕生日より先にかけた", "c4": "金額のまま倍・負の数を通す"}

    # 1. 5 つの案
    f = Fig(1000, 380, "AI が書いた 5 つの案を、AI のテストと、仕様から書いたテストで確かめた")
    f.text(400, 64, "AI のテスト", size=12, weight="bold")
    f.text(580, 64, "仕様のテスト", size=12, weight="bold")
    for i, r in enumerate(rows):
        y = 78 + i * 46
        f.text(60, y + 24, f"{r['cand']}.py", size=12.5, anchor="start", mono=True)
        for x, ok in ((400, r["ai_pass"]), (580, r["spec_pass"])):
            f.box(x - 60, y + 6, 120, 30, "合格" if ok else "不合格", fill=C.TEAL_L if ok else C.CORAL_L,
                  stroke=C.TEAL if ok else C.CORAL, size=11.5)
        if not r["spec_pass"]:
            f.text(670, y + 26, why.get(r["cand"], ""), size=11.5, anchor="start", color=C.CORAL)
    f.note(30, 316, 940, 46, f"pass@1：AI のテストで見ると {sm['pass@1_ai']}、仕様のテストで見ると {sm['pass@1_spec']}"
           f"　／　pass@3：{sm['pass@3_ai']} と {sm['pass@3_spec']}（3 つ選べば 9 割で正しい案が 1 つ入る）", size=11.5)
    f.save(OUT / "verify-candidates.svg", "5つの案はどれも、AIが同時に書いたテストで合格した。仕様から書いたテストでは、c1とc5だけが合格し、c2、c3、c4は境目や順番の誤りで落ちた")

    # 2. ミューテーション
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1, 1.25]})
    labels = ["c1 / AI のテスト", "c1 / 仕様のテスト", "c5 / AI のテスト", "c5 / 仕様のテスト"]
    vals = [mut[k]["killed"] / mut[k]["total"] * 100 for k in labels]
    cols = [C.CORAL, C.TEAL, C.CORAL, C.TEAL]
    ax.barh(range(4)[::-1], vals, color=cols)
    for i, k in enumerate(labels):
        ax.text(vals[i] + 1, 3 - i, f"{mut[k]['killed']}/{mut[k]['total']}", va="center", fontsize=10)
    ax.set_yticks(range(4)[::-1])
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_xlim(0, 118)
    ax.set_xlabel("見つけた変異の割合（%）")
    ax.set_title("少しずつ壊したコードに、テストは気づいたか", loc="left", fontsize=10.5)
    ax2.axis("off")
    ax2.set_title("c1 で AI のテストが見逃した 7 つの変異", loc="left", fontsize=10.5)
    meaning = {"1.5 → 2.5": "silver の倍率を変えても気づかない", "or → and": "負の数・bool の確かめを壊しても通る",
               "< → <=": "0 円をエラーにしても通る", "0 → 1": "0 円をエラーにしても通る",
               ">= → >": "500 円ちょうどの誕生日（c2 と同じ誤り）", "500 → 501": "誕生日の境目をずらしても通る",
               "1000 → 1001": "上限を変えても通る"}
    for i, m in enumerate(mut["c1 / AI のテスト"]["survived"]):
        ax2.text(0.0, 0.92 - i * 0.135, f"{m['line']} 行目  {m['desc']}", fontsize=10, transform=ax2.transAxes)
        ax2.text(0.42, 0.92 - i * 0.135, meaning.get(m["desc"], ""), fontsize=10, color=C.CORAL, transform=ax2.transAxes)
    fig.tight_layout()
    mpl_save(fig, OUT / "verify-mutation.svg")

    # 3. 確かめる層
    f = Fig(1000, 270, "AI の成果物を確かめる層と、それぞれが見つけたもの")
    steps = [("AI が書いたテスト", "5 案すべて合格", C.WHITE, C.GRAY_D),
             ("仕様からのテスト", "3 案の誤りを見つけた", C.TEAL_L, C.TEAL),
             ("ミューテーション", "テストの穴 7 つを見つけた", C.TEAL_L, C.TEAL),
             ("人のレビュー", "仕様そのものの誤り", C.MUSTARD_L, C.MUSTARD)]
    for i, (a, b, fill, stroke) in enumerate(steps):
        x = 30 + i * 240
        f.box(x, 70, 210, 76, a, fill=fill, stroke=stroke, size=12.5, sub=b)
        if i < len(steps) - 1:
            f.arrow(x + 210, 108, x + 240, 108)
    f.note(30, 168, 940, 80, "・AI のテストは、AI と同じ思いこみで書かれる。コードを読んで書いたテストは、コードの誤りをそのまま写す\n"
           "・仕様（境目・順番・おかしな入力）から書いたテストは、誰が書いたコードにも同じ物差しになる\n"
           "・ミューテーションは「テストが何を確かめていないか」を見せる。仕様が正しいかは、人が確かめる", size=11.5)
    f.save(OUT / "verify-layers.svg", "AIが書いたテストは誤りを見つけなかった。仕様からのテストは3つの案の誤りを、ミューテーションはテストの穴7つを見つけた。仕様そのものの正しさは人が確かめる")


# ---------------------------------------------------------------- 008 大きな機能を AI と進める
def l008():
    d = json.loads((ANS / "A01-AIDEV-008/experiment/plan.json").read_text(encoding="utf-8"))
    ai = json.loads((ROOT / "1-workspace/15-aidev/08-bigfeature/fixtures/ai_plan.json").read_text(encoding="utf-8"))["tasks"]

    # 1. AI の計画の図
    f = Fig(1000, 450, "AI が書いた最初の計画を、依存の図にした（赤が問題）")
    pos = {"T1": (40, 190), "T2": (200, 120), "T3": (200, 260), "T4": (360, 190), "T5": (530, 60), "T6": (530, 190),
           "T7": (530, 320), "T9": (700, 380), "T8": (700, 190), "T10": (860, 190), "T11": (360, 380)}
    bad = {"T5": "10 日（大きすぎ）", "T6": "4 日（大きすぎ）", "T7": "T9 と輪", "T9": "T7 と輪", "T10": "1 回で全員に",
           "T11": "T12 がない"}
    by = {t["id"]: t for t in ai}
    for t in ai:
        x, y = pos[t["id"]]
        for dep in t["deps"]:
            if dep in pos:
                x0, y0 = pos[dep]
                col = C.CORAL if {t["id"], dep} == {"T7", "T9"} else C.GRAY_D
                f.arrow(x0 + 120, y0 + 25, x, y + 25, color=col)
    for t in ai:
        x, y = pos[t["id"]]
        b = t["id"] in bad
        f.box(x, y, 120, 50, f"{t['id']}（{t['days']} 日）", fill=C.CORAL_L if b else C.WHITE, stroke=C.CORAL if b else C.GRAY_D,
              size=11.5, sub=bad.get(t["id"], by[t["id"]]["title"][:9]))
    f.box(200, 380, 110, 50, "T12 ？", fill=C.WHITE, stroke=C.CORAL, size=11.5, sub="計画にない")
    f.arrow(310, 405, 360, 405, color=C.CORAL, dash="5,4")
    f.save(OUT / "big-dag.svg", "AIの計画には、計画にないT12を待つ仕事、T7とT9の依存の輪、10日と4日の大きすぎる仕事、全員に一度で出すT10があった")

    # 2. 人数と日数
    plt = mpl_setup()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1, 1.6]})
    ws = [r["workers"] for r in d["by_workers"]]
    ax.bar([str(w) for w in ws], [r["days"] for r in d["by_workers"]], color=C.TEAL)
    ax.axhline(d["critical"]["days"], color=C.CORAL, linestyle="--")
    for i, r in enumerate(d["by_workers"]):
        ax.text(i, r["days"] + 0.5, f"{r['days']}", ha="center", fontsize=10)
    ax.set_xlabel("人（または AI のセッション）の数")
    ax.set_ylabel("かかる日数")
    ax.set_title(f"点線はいちばん長い鎖（{d['critical']['days']} 日）", loc="left", fontsize=10.5)
    sched = next(r for r in d["by_workers"] if r["workers"] == 3)["plan"]
    crit = set(d["critical"]["path"])
    for s_ in sched:
        ax2.barh(s_["worker"], s_["end"] - s_["start"], left=s_["start"], color=C.CORAL if s_["id"] in crit else C.TEAL_L,
                 edgecolor=C.INK, linewidth=0.5)
        ax2.text((s_["start"] + s_["end"]) / 2, s_["worker"], s_["id"], ha="center", va="center", fontsize=8.5)
    ax2.set_yticks([1, 2, 3])
    ax2.set_yticklabels(["1 人目", "2 人目", "3 人目"])
    ax2.invert_yaxis()
    ax2.set_xlabel("日")
    ax2.set_title("3 人で進めたときの割り当て（赤がいちばん長い鎖）", loc="left", fontsize=10.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "big-schedule.svg")

    # 3. 公開のしかた
    r1, r2 = d["rollout"]["一度に全員"], d["rollout"]["段階的に"]
    f = Fig(1000, 320, "古いアプリでだけ落ちる不具合があったとき、公開のしかたで当たる人の数が変わる")
    f.box(30, 70, 440, 120, f"一度に全員（100%）", fill=C.CORAL_L, stroke=C.CORAL, size=14,
          sub=f"有効 {r1['stages'][0]['enabled']:,} 人・エラー {r1['stages'][0]['rate']:.1%} → 不具合に当たった人 {r1['affected']:,}")
    f.box(530, 70, 440, 120, "段階的に（社員 → 1% → 5% → …）", fill=C.TEAL_L, stroke=C.TEAL, size=14,
          sub=f"1% の段階で止めた → 不具合に当たった人 {r2['affected']}")
    for i, s_ in enumerate(r2["stages"]):
        y = 214 + i * 40
        label = "社員" if s_["staff"] else f"{s_['percent']}%"
        stop = i == r2["stopped_at"]
        f.box(530, y, 440, 32, f"{label}：有効 {s_['enabled']} 人・エラー {s_['errors']}（{s_['rate']:.1%}）"
              + ("→ 2% を超えたので止める" if stop else "→ 50 人に足りず、まだ判断しない"),
              fill=C.CORAL_L if stop else C.WHITE, stroke=C.CORAL if stop else C.GRAY_D, size=11)
    f.note(30, 214, 440, 72, "同じ人には、いつも同じ答え（ハッシュで決める）。\n5% から 25% に上げても、5% の人は全員そのまま", size=11.5)
    f.save(OUT / "big-rollout.svg", "全員へ一度に出すと、1555人が不具合に当たった。社員、1%と段階的に出すと、1%の段階でエラーの割合が2%を超えて止まり、当たったのは29人だった")


if __name__ == "__main__":
    which = sys.argv[1:] or ["001"]
    for w in which:
        globals()[f"l{w}"]()
