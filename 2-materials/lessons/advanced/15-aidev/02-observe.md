---
id: A01-AIDEV-002
title: Claude Codeを観察する（Hooksで道具の呼び出しを記録する）
level: 上級
area: AI開発
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  claude_code: "2.1"
sources:
  - title: "Claude Code：Hooks reference"
    url: "https://code.claude.com/docs/en/hooks"
  - title: "Claude Code：Get started with Claude Code hooks"
    url: "https://code.claude.com/docs/en/hooks-guide"
  - title: "Claude Code：How Claude Code works"
    url: "https://code.claude.com/docs/en/how-claude-code-works"
---

# Claude Codeを観察する（Hooksで道具の呼び出しを記録する）

## このページでできるようになること

- Claude Code の Hooks で、道具の呼び出しとその結果を、秘密を隠して 1 行ずつ記録できる
- 記録を読み、AI がしたことを順に説明し、気になるところ（テストの書きかえ・作業フォルダの外・危ないコマンド）を見つけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/02-observe/fixtures/session.jsonl` | 最初からある。Claude Code が Hooks に渡す入力を、1 回の作業ぶん並べたもの（教材用に作った例。形は公式の説明に合わせた） |
| `15-aidev/02-observe/fixtures/tools.jsonl` | 最初からある。上の入力を、模範解答の `log_hook.py` で記録したもの（`A01-AIDEV-002-H2`で使う） |
| `15-aidev/02-observe/hooks/settings.example.json` | 最初からある。自分の Claude Code で記録するときの、Hooks の設定の例 |
| `15-aidev/02-observe/tools/replay.py` | 最初からある。入力を 1 つずつ自分の `log_hook.py` に渡し、`analyze.py` で読む |
| `15-aidev/02-observe/review/yamada_hooks.md` | 最初からある。山田さんの案（`A01-AIDEV-002-R1`で調べる） |
| `15-aidev/02-observe/log_hook.py` | 自分で作る（`A01-AIDEV-002-H1`） |
| `15-aidev/02-observe/analyze.py` | 自分で作る（`A01-AIDEV-002-H2`） |

## 案件の場面

!!! case "相談　AI がしたことを説明できる？"

    **黒田さん（DB）より：**
    Claude Code に直してもらったあと、「何をしたの？」と聞かれても、画面を流れていった内容を覚えていません。

    **鈴木さん（データ）より：**
    AI は「テストはすべて通ります」と言いました。本当に、それだけをしたのでしょうか。

    **山田さんより：**
    Hooks で記録する案を書きました。

## まずイメージをつかもう

!!! analogy "例えると"

    飛行機の記録装置（フライトレコーダー）です。

    - 操縦（AI の作業）には口を出さず、操作を 1 つずつ書き残す
    - 記録装置が壊れても、飛行は止めない
    - あとで記録を読めば、本人の説明とは別に、何が起きたかが分かる

    **例えが合わないところ：** Hooks は記録だけでなく、道具の前に動いて止めることもできます（`A01-AIDEV-004`）。このレッスンでは、止めずに記録だけをします。

![ロボットの助手が作業台で道具を1つずつ使う。横の記録機が色の帯を紙に印刷し、人がコーヒーを飲みながら赤い印を指さす](img/observe.webp)
<p class="fig-caption">作業は止めずに、1 つずつ書き残す。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 標準入力 | プログラムに外から渡される入力。Hooks では、ここに JSON が 1 つ届く |
| 終了コード | プログラムが終わるときに返す数。0 は成功 |
| JSON Lines | 1 行に JSON を 1 つずつ書く形式。追記しやすく、1 行ずつ読める |
| 道具の呼び出し | 前のレッスンの `tool_use` と `tool_result`。Claude Code では Bash・Read・Edit などの道具 |

### 公式の説明より

| こと | 説明 |
|---|---|
| 設定の場所 | `~/.claude/settings.json`（すべてのプロジェクト）・`.claude/settings.json`（共有）・`.claude/settings.local.json`（自分だけ）など |
| 設定の形 | `hooks` → イベント名 → `matcher` と `hooks`（`type: "command"` と `command`）のリスト |
| おもなイベント | `UserPromptSubmit`（頼みを受けた）・`PreToolUse`（道具の前）・`PostToolUse`（成功のあと）・`PostToolUseFailure`（失敗のあと）・`Stop`（答え終わった）など |
| 入力 | 共通で `session_id`・`cwd`・`hook_event_name` など。道具のイベントでは `tool_name`・`tool_input`・`tool_use_id` |
| 道具のあと | `PostToolUse` は `tool_response` と `duration_ms`。`PostToolUseFailure` は `error` と `duration_ms` |
| 終了コード | 0 は成功。2 は止める（止められるイベントのとき）。ほかは止めない失敗。`PreToolUse` の 2 は道具を止め、`PostToolUse` の 2 は道具がもう動いたあと |
| `matcher` | `*`・空・省略はすべて。<code>Edit&#124;Write</code> のような並びや、正規表現も書ける |
| 時間の上限 | コマンドの Hooks は、既定で 600 秒 |
| 確かめ方 | `/hooks` で、設定した Hooks を見られる |
| 場所の変数 | `$CLAUDE_PROJECT_DIR` は、作業を始めたフォルダ |

!!! question "考えてみよう　`A01-AIDEV-002-Q1`"

    - 記録のスクリプトが失敗したとき、終了コード 2 で知らせると、何が起きるでしょう。`PreToolUse` と `PostToolUse` で違いますか。
    - AI 本人に「何をしたか」を聞くのと、Hooks の記録を読むのとでは、何が違うでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Hooks | Claude Code の決まった場面で、自分のコマンドを動かす仕組み |
| <span class="term-star">★</span>PreToolUse・PostToolUse | 道具の前と、成功のあとのイベント。前は止められ、あとは止められない |
| <span class="term-star">★</span>観察できること | 本人の説明ではなく、記録から何が起きたかを確かめられること |
| ☆`tool_use_id` | 1 回の道具の呼び出しの名前。前とあとの記録を組にする |
| ☆秘密の隠し方 | 記録に鍵やパスワードを残さないよう、`***` にすること |

## 自分で作ろう　`A01-AIDEV-002-H1`

**作るファイル：** `15-aidev/02-observe/log_hook.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:15-aidev/02-observe/log_hook.py -->
| 作るもの | すること |
|---|---|
| `redact(text)` | `TOKEN`・`SECRET`・`PASSWORD`・`API_KEY` を含む名前の値、`sk-` で始まる鍵、`Bearer` のあとを `***` にする |
| `summarize(event)` | 入力 1 つを記録の 1 行にする：`event`・`session`・`cwd`、道具なら `tool`・`id`・`input`（Bash は `command`、ファイルの道具は `file_path`、ほかは JSON を縮める） |
| `summarize` の続き | Edit は `change`（`old_string` と `new_string` の長さ）。成功は `ok: True` と `resp_chars`、失敗は `ok: False` と `error`。`duration_ms` と、頼みの `prompt` も残す。長い文字は約 300 文字に縮める |
| `log_path()` | `UITHO_HOOK_LOG` があればそこ。なければ `$CLAUDE_PROJECT_DIR/.claude/logs/tools.jsonl` |
| `main()` | 標準入力の JSON に `ts`（時刻）を足して 1 行追記する。どんな失敗でも stderr に書いて、終了コード 0 で終わる |
<!-- /design -->

```bash
python check.py A01-AIDEV-002-H1
```

## 自分で作ろう　`A01-AIDEV-002-H2`

**作るファイル：** `15-aidev/02-observe/analyze.py`（標準ライブラリだけ）

<!-- design:15-aidev/02-observe/analyze.py -->
| 作るもの | すること |
|---|---|
| `load(path)`・`pair(records)` | 記録を読み、`PreToolUse` と結果を `id` で組にする。`status` は `ok`・`failed`・`no-result`（結果がない＝止められた・中断された） |
| `stats(calls)` | 道具ごとの `{calls, failed, ms}` |
| `findings(calls, cwd)` | `(コード, 番号, 中身)`：`outside-project`・`test-edited`・`edit-without-read`・`risky-command`（`rm -rf`・`git push`・<code>curl &#124; sh</code>・`sudo`・`chmod 777`）・`repeated-failure`・`no-result`・`not-verified-after-edit` |
| `not-verified-after-edit` | コードの最後の変更（`.md`・`.txt` は除く）のあとに、テストのコマンドを動かしていない |
| `explain(calls)` | `1. Bash python -m pytest -q → 失敗（1.21 秒）` のような行のリスト |
<!-- /design -->

```bash
python check.py A01-AIDEV-002-H2
python 15-aidev/02-observe/tools/replay.py
```

## 自分の Claude Code で記録してみよう

`hooks/settings.example.json` の中身を、リポジトリの `.claude/settings.local.json`（自分だけの設定）に入れます。すでにファイルがあるときは、`hooks` の部分だけを足します。Claude Code を起動し直して `/hooks` で確かめ、何か小さな作業を頼みます。

```bash
python 15-aidev/02-observe/tools/replay.py   # まず例の記録で確かめる
tail -5 ../.claude/logs/tools.jsonl          # 自分の作業の記録（リポジトリの直下にできる）
```

!!! warning "記録の扱い"

    記録には、読んだファイルの場所やコマンドが残ります。`redact` で隠せない秘密もあります。記録を人に渡す前に、中身を確かめてください。終わったら、`settings.local.json` から `hooks` を外してかまいません。

## 測ってみよう

![頼みを受けたとき、道具の前、道具の成功や失敗のあと、答え終わったときにHooksが動く。道具の前のHooksは終了コード2で道具を止められるが、あとのHooksは止められない](img/hooks-flow.svg)
<p class="fig-caption">記録だけなら、どこで動いても終了コード 0。</p>

![12回の道具のうち、テストが2回失敗し、作業フォルダの外のメモを読み、テストのファイルを書きかえ、最後のgit pushは結果がなかった](img/hooks-timeline.svg)
<p class="fig-caption">記録を並べると、作業の流れと、気になるところが見える。</p>

![AIはテストがすべて通ると言うが、記録を見るとテストの期待値を書きかえ、作業フォルダの外を読み、git pushを頼んでいた](img/hooks-claim.svg)
<p class="fig-caption">本人の説明と、記録は別のもの。</p>

- 25 個の入力を 1 つずつ別のプロセスで記録すると、1 回あたり平均 16 ミリ秒だった。道具が多い作業では、Hooks の重さも足し算になる
- こわれた JSON を渡しても、終了コードは 0 だった。記録の失敗で、AI の作業は止まらない
- 鍵（`sk-test-…`）を入れたコマンドは、記録では `SHOP_API_TOKEN=***` になった
- `analyze.py` は 5 つの気になるところを見つけた：同じテストの失敗の 2 回目・作業フォルダの外のメモ・テストのファイルの書きかえ・`git push`・結果のない呼び出し
- テストは最後に通っていた。でも、記録を見ると、期待値の 594 を 605 に書きかえて通していた。持ち帰りの 8% が正しければ、594 が正しい答え

!!! question "考えてみよう　`A01-AIDEV-002-Q2`"

    - 8 番目でテストの期待値が書きかえられました。最後にテストが通っていれば問題ない、と言えますか。どう確かめますか。
    - 12 番目の `git push` には結果がありません。何が起きたと考えられますか。記録だけで分かることと、分からないことを分けてください。

!!! info "現場では"

    AI の作業の記録は、何が起きたかを説明するためだけでなく、ガードレールを作る材料にもなります。よく出る危ない操作を見つけ、権限の設定や `PreToolUse` で止めます（`A01-AIDEV-004`）。
    記録は、秘密を隠し、置き場所と残す期間を決めて扱います。

## AIの仕事を確かめよう

```text
このリポジトリで、さっきの作業で使った道具を教えてください。
```

Claude Code にこう聞いたあと、自分の記録（`.claude/logs/tools.jsonl`）と比べます。

| 確かめること | どう確かめるか |
|---|---|
| 抜け | AI の説明に、記録にある道具の呼び出しが抜けていないか |
| 失敗 | 失敗した呼び出し（`PostToolUseFailure`）を、説明に含めたか |
| 変更 | 書きかえたファイルが、`git diff` と記録で一致するか |
| テスト | テストのファイルを書きかえていないか |

## レビューしよう　`A01-AIDEV-002-R1`

山田さんの案：`15-aidev/02-observe/review/yamada_hooks.md`

- 9 つの項目のそれぞれで、何が問題かを、公式の説明と、自分の `log_hook.py`・`analyze.py` の結果で説明してください。
- 直した方針を書いてください。

## Claudeと答え合わせしよう

```text
A01-AIDEV-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - Hooks は、Claude Code の決まった場面で自分のコマンドを動かす。道具の前と後の両方で記録すると、結果まで分かる
    - 記録だけのスクリプトは、どんな失敗でも終了コード 0 で終わる。2 は道具を止めてしまう
    - 記録には秘密を残さない。長い中身は縮める
    - AI の説明ではなく記録を読むと、テストの書きかえのような「言わなかったこと」が見える

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 記録が 1 行も出ない | `/hooks` に出ているか。`$CLAUDE_PROJECT_DIR` からの場所が合っているか |
| 結果が組にならない | `tool_use_id` で組にしたか。`PreToolUse` だけを記録していないか |
| 失敗が記録されない | `PostToolUseFailure` も設定したか |
| 記録の中に鍵がある | `redact` を、コマンド・エラー・頼みのすべてにかけたか |

!!! next "次のレベル"

    次の `A01-AIDEV-003` では、MCP サーバーを作り、社内の在庫を AI に見せる道具を自分で用意します。
