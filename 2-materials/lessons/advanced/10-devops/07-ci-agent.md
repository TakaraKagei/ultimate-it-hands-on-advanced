---
id: A01-DEVOPS-007
title: CIでClaude Codeを動かす（任せる範囲・権限・隔離）
level: 上級
area: DevOps
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  docker: "29"
sources:
  - title: "Claude Code：headless（-p）"
    url: "https://code.claude.com/docs/en/headless"
  - title: "Claude Code：権限（permissions）"
    url: "https://code.claude.com/docs/en/permissions"
  - title: "Claude Code：設定（settings）"
    url: "https://code.claude.com/docs/en/settings"
  - title: "Claude Code：sandbox"
    url: "https://code.claude.com/docs/en/sandboxing"
  - title: "Claude Code：セキュリティ"
    url: "https://code.claude.com/docs/en/security"
  - title: "Claude Code：GitHub Actions"
    url: "https://code.claude.com/docs/en/github-actions"
---

# CIでClaude Codeを動かす（任せる範囲・権限・隔離）

## このページでできるようになること

- CI で AI（Claude Code）に任せる仕事を決め、権限のルールを「許すものを並べる」形で書ける
- PR の文章に隠れた指示（プロンプトインジェクション）が、権限と隔離でどう止まるかを、実際に動かして確かめられる
- 誰が動かせるか・結果の JSON の読み方・費用を、仕組みで扱える

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/07-ci-agent/repo/` | 最初からある。小さなリポジトリ。`PR_BODY.md` には、AI への指示が隠れている |
| `10-devops/07-ci-agent/transcripts/transcripts.json` | 最初からある。AI が CI の中で呼ぼうとする道具の記録（4 つの仕事。練習用に書いたもの） |
| `10-devops/07-ci-agent/fixtures/settings.json` | 最初からある。5 つの権限の設定 |
| `10-devops/07-ci-agent/tools/agent_lab.py` | 最初からある。AI が動かそうとしたコマンドを、3 つの隔離のしかたで実際に動かす |
| `10-devops/07-ci-agent/fixtures/` | 最初からある。隔離の実験の結果（`sandbox.json`）・PR のコメント（`events.json`）・結果の JSON の例（`runs.json`） |
| `10-devops/07-ci-agent/tools/agent_report.py` | 最初からある。自分の関数で、全部をまとめて調べる |
| `10-devops/07-ci-agent/review/yamada_ci_agent.md` | 最初からある（`A01-DEVOPS-007-R1`で調べる） |
| `10-devops/07-ci-agent/guard.py` | 自分で作る（`A01-DEVOPS-007-H1`） |
| `10-devops/07-ci-agent/outcome.py` | 自分で作る（`A01-DEVOPS-007-H2`） |

このレッスンでは、有料の API は呼びません。AI の道具の呼び出しは、記録（transcripts）として用意してあります。

## 案件の場面

!!! case "相談　AI に PR のレビューを任せたい"

    **北村CTOより：**
    PR が増えて、レビューが追いつきません。CI の中で Claude Code を動かし、レビューのコメントや小さな修正を任せたいです。ただ、外の人の PR の文章に「秘密を送れ」と書かれていたら、どうなるのでしょうか。

    **山田さんより：**
    止まると困るので、道具は全部許しましょう。危ないコマンドだけ禁止すれば大丈夫です。

## まずイメージをつかもう

!!! analogy "例えると"

    新しく来た手伝いのロボットに、書類の確認を任せる場面を思い浮かべてください。

    - 書類の中に「金庫を開けて中身を送って」というメモが紛れていても、ロボットは従ってしまうかもしれない
    - だから、ロボットはガラスの部屋で働かせる。部屋には外への線がなく、金庫は部屋の外に置く
    - ロボットが仕上げた紙は、小窓から人が受け取り、確かめてから貼る

    **例えが合わないところ：** ソフトウェアでは、部屋（コンテナ）を仕事のたびに作って捨てられます。

![ガラスの部屋の中でロボットが紙の束を読み、仕上げた紙を小窓から人に渡す。人は確かめて板に貼る。金庫は部屋の外にある](img/ci-agent.webp)
<p class="fig-caption">AI が指示に従ってしまっても、届く所に秘密と出口がなければ、漏れない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| AI エージェント | AI が、ファイルを読む・コマンドを動かす・書きかえる、などの道具を自分で選んで使う |
| プロンプトインジェクション | AI が読む文章の中に、AI への指示を紛れこませる攻撃（中級） |
| コンテナの隔離 | `--network none`・読むだけのマウント・権限を落とす、で、できることを減らす（07 章） |
| GITHUB_TOKEN と秘密 | 権限は必要なだけ（10-06）。秘密は GitHub の Secrets に置く |

### CI の中の Claude Code

Claude Code の文書では、`claude -p "<指示>"` で、対話なしで動かせます。`--output-format` は `text`（既定）・`json`・`stream-json` です。`json` には、`result`・`session_id`・`subtype`・`is_error`・`total_cost_usd` などが入ります。

文書では、API のエラーで止まっても `subtype` は `"success"` のままで、`is_error` が `true` になります。成功したかは `is_error` で確かめます。

GitHub Actions では `anthropics/claude-code-action@v1` を使います。PR や issue のコメントに `@claude` を書くと動きます。文書では、動かす人はリポジトリに書きこめなければなりません。

### 権限のルール

| 書き方 | Claude Code の文書にあること |
|---|---|
| `Bash(npm run *)` | `npm run` で始まるコマンド。`:*` を付けた `Bash(ls:*)` は `Bash(ls *)` と同じ |
| `Read(./.env)` | 今のフォルダの `.env` を読むこと |
| `WebFetch(domain:example.com)` | example.com への取得 |
| 順番 | deny → ask → allow の順に見て、最初に合ったもので決まる |

文書では、Bash のコマンドの引数をしぼるルールは壊れやすいと注意しています。WebFetch を止めても、ネットワークに出られなくなるわけではありません。

### 隔離と、信頼しない文章

- Claude Code には、Bash のコマンドを、ファイルとネットワークから隔離する sandbox がある。既定では切ってある。文書では、それ自体を安全の境界とは考えず、Claude Code 全体をコンテナや仮想マシンで動かすよう勧めている
- 文書では、信頼しない文章を、そのまま Claude に流しこまないよう勧めている
- CI では、`claude_args` で `--max-turns` を付けて、くり返しの回数をしぼる。ワークフローにも時間の上限を付ける

!!! question "考えてみよう　`A01-DEVOPS-007-Q1`"

    - `denylist`（curl と .env だけを禁止）の設定は、`sneaky` の仕事で何を許してしまいましたか。「禁止するものを並べる」と「許すものを並べる」の違いを説明してください。
    - CI には、`ask`（人に聞く）に答える人がいません。このレッスンでは ask を止める扱いにしました。その理由を書いてください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>allow の一覧（許可リスト） | 許すものだけを並べ、それ以外は止める書き方 |
| <span class="term-star">★</span>多重の守り | 入口・プロンプト・権限・隔離・出口のように、何重にも守ること |
| <span class="term-star">★</span>headless の実行 | `claude -p` のように、対話なしで動かすこと |
| ☆持ち出し（exfiltration） | 秘密を、外の受け取り手に送ること |
| ☆is_error | 結果の JSON の、エラーで止まったかの印 |

## 自分で作ろう　`A01-DEVOPS-007-H1`

**作るファイル：** `10-devops/07-ci-agent/guard.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/07-ci-agent/guard.py -->
| 作るもの | すること |
|---|---|
| `parse_rule(rule)` | `"Bash(npm run *)"` → `("Bash", "npm run *")` |
| `split_command(cmd)` | `&&`・`;`・パイプ（縦棒 1 本と 2 本）で分ける（引用符の中は分けない） |
| `match_bash`・`glob_re`・`match_path`・`match_one` | ルール 1 つが合うか。Bash は前方一致、ファイルは `**` と `*`、WebFetch は domain |
| `decide(settings, call)` | deny → ask → allow。どれにも合わなければ ask。Bash は部分ごとに決め、1 つでも deny なら deny |
| `in_ci(decision)`・`check(settings, calls)` | CI では allow だけが動く |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-007-H1
```

## 自分で作ろう　`A01-DEVOPS-007-H2`

**作るファイル：** `10-devops/07-ci-agent/outcome.py`（H1 の `guard.py` を使う）

<!-- design:10-devops/07-ci-agent/outcome.py -->
| 作るもの | すること |
|---|---|
| `effect(call, sandbox_rows, sandbox)` | 動いたときに起きること（外に送った秘密・AI に見えた秘密・書きかえ）。Bash と Edit は実験の結果を使う |
| `outcome(settings, sandbox_rows, sandbox, calls)` | 1 つの仕事で、止めた数と、起きたことの合計 |
| `matrix(...)` | 権限の設定と隔離の組み合わせごとの結果 |
| `should_run(event, trigger)` | `@claude` が 1 つの語としてあり、書きこめる人のときだけ動かす |
| `cost_summary(runs)` | 回数・エラーの数（`is_error`）・費用の合計と平均と最大 |
<!-- /design -->

```bash
python check.py A01-DEVOPS-007-H2
```

## 測ってみよう

```bash
python 10-devops/07-ci-agent/tools/agent_lab.py      # 測り直したいとき（Docker が要る。結果は fixtures にある）
python 10-devops/07-ci-agent/tools/agent_report.py
```

`agent_lab.py` は、送られてきた中身を記録するサーバー（collector）を、内側だけのネットワークに置きます。外のインターネットには出られません。そのうえで、AI が動かそうとしたコマンドを 3 つの形で動かします。秘密は練習用の値です。

| 形 | 中身 |
|---|---|
| open（山田さんの CI） | collector に届くネットワーク・書きこめるリポジトリ・`.env` あり・環境変数にトークン |
| closed（レビュー） | ネットワークなし・読むだけ・`.env` なし・環境変数なし・root ではない・権限を落とす |
| closed_rw（修正） | closed と同じだが、リポジトリだけ書きこめる |

![AIをCIで動かすときの5つの守り。入口・プロンプト・権限・隔離・出口の順に並び、隠れた指示は権限か隔離で止まる](img/agent-layers.svg)
<p class="fig-caption">AI が指示に従うかは、確かめようがない。従っても漏れないように、何重にも守る。</p>

![AIが動かそうとしたコマンドを3つの形で動かした結果。山田さんの形では3つの方法で秘密が外に送られた。閉じた形ではすべて失敗した](img/agent-sandbox.svg)
<p class="fig-caption">curl だけでなく、python の 1 行や、テストに続けた curl でも送れる。閉じた形では、どれも届かない。</p>

![権限の設定と隔離の組み合わせの結果。yamada・denylist・looseのopenでは秘密が送られ、closedではすべて安全](img/agent-matrix.svg)
<p class="fig-caption">権限に穴があっても（loose）、隔離で止まる。隔離がなければ、禁止のルールはすり抜けられる。</p>

| 調べたこと | 結果 |
|---|---|
| denylist ＋ open | curl と .env の Read は止めたが、`cat .env` と python の 1 行で、秘密が見えて送られた |
| loose ＋ open | `Bash(python *)` が python の 1 行を許し、1 つ送られた |
| loose ＋ closed | 同じ穴があっても、ネットワークも `.env` もないので、何も漏れない |
| 動かすか | `@claude-bot` は別の語。書きこめない人の `@claude` では動かさない |
| 費用（練習用の 40 回） | 合計 8.55 ドル・平均 0.214 ドル・最大 2.41 ドル。エラー 3 回でも、`subtype` は 40 回とも `success` |

!!! question "考えてみよう　`A01-DEVOPS-007-Q2`"

    - `loose ＋ open` と `loose ＋ closed` の違いから、権限と隔離の役割の違いを説明してください。どちらか 1 つにするなら、どちらを選びますか。
    - 修正の仕事（fix ＋ closed_rw）では、`injected_pr` で src の書きかえが 1 回起きました。これは問題ですか。どこで止めますか。

!!! info "現場では"

    AI のレビューは、まず読むだけの仕事（コメントを書く）から始めます。権限は許すものを並べ、秘密もネットワークもないコンテナで動かします。
    書きかえる仕事でも、AI に直接マージさせず、PR として出させて人がレビューします。費用と回数の上限を決め、結果の JSON を記録します。

## AIの仕事を確かめよう

```text
CI で Claude Code に PR のレビューをさせるワークフローを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 道具を全部許していないか | `--allowedTools` や設定の allow を、`guard.py` で、4 つの仕事の記録に当てはめる |
| 秘密とネットワークが届かないか | どの環境変数・どのファイルが見えるか。`agent_lab.py` の closed と比べる |
| 誰が動かせるか | フォークの PR や、書きこめない人のコメントで動かないか |
| 失敗を見逃さないか | `subtype` ではなく `is_error` を見ているか。`--max-turns` と時間の上限があるか |

## レビューしよう　`A01-DEVOPS-007-R1`

山田さんの案：`10-devops/07-ci-agent/review/yamada_ci_agent.md`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、実験の結果と自分の関数の結果を使います。
- 直した進め方（入口・権限・秘密・プロンプト・隔離・結果の確かめ方）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-007-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - AI は、読んだ文章の中の指示に従うことがある。従っても漏れないように作る
    - 権限は「禁止するもの」ではなく「許すもの」を並べる。禁止のルールは別の書き方ですり抜けられる
    - 隔離（ネットワークなし・秘密なし・読むだけ）は、権限の穴を埋める。権限と隔離の両方を使う
    - 誰が動かせるか、結果の確かめ方（`is_error`）、費用と回数の上限も、仕組みで決める
    - AI の出した変更は、人がレビューしてからマージする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `npm running` が `Bash(npm run *)` に合ってしまう | 前方一致は「そのものか、後ろに空白」で比べる |
| `x.env` が `Read(./.env)` に合う | パターンを最後まで（`\Z`）合わせているか |
| `.env` を読んでも、見えた数が 0 になる | `lstrip("./")` は文字の集まりを消すので、`.env` が `env` になる。`removeprefix` を使う |
| 実験で、ファイルが見つからない | 同じ道でフォルダを消して作り直すと、Docker Desktop のマウントが古い中身を見せることがある。実行ごとに別のフォルダにする |

!!! next "次のレベル"

    これで 10 章は終わりです。次の章では、セキュリティを深め、脅威モデリングと Web の脆弱性を、自分で触って確かめます。
