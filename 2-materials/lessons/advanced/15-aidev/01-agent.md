---
id: A01-AIDEV-001
title: エージェントを作る（道具を使うループ）
level: 上級
area: AI開発
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
sources:
  - title: "Claude API：How tool use works"
    url: "https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works"
  - title: "Claude API：Handle tool calls"
    url: "https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls"
  - title: "Claude Code：How Claude Code works"
    url: "https://code.claude.com/docs/en/how-claude-code-works"
  - title: "Claude Code：Tools reference"
    url: "https://code.claude.com/docs/en/tools-reference"
---

# エージェントを作る（道具を使うループ）

## このページでできるようになること

- モデル・ループ・道具の 3 つで、エージェントを自分で作れる
- 道具の失敗をモデルに返す方法、回数の上限、結果の長さを、自分のプログラムが決めることを説明できる
- 会話が毎回すべて送られることを、送った文字数で確かめ、長い結果を縮める理由を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/01-agent/fixtures/shop/` | 最初からある。テストが 3 件落ちている、お店の値段の計算 |
| `15-aidev/01-agent/tools/mock_model.py` | 最初からある。言語モデルの代わりに、決まった筋書きで答える「まねのモデル」 |
| `15-aidev/01-agent/tools/run_agent.py` | 最初からある。自分の `agent.py` と `tools.py` で、まねのモデルにテストを直させる |
| `15-aidev/01-agent/review/yamada_agent.md` | 最初からある。山田さんの案（`A01-AIDEV-001-R1`で調べる） |
| `15-aidev/01-agent/agent.py` | 自分で作る（`A01-AIDEV-001-H1`） |
| `15-aidev/01-agent/tools.py` | 自分で作る（`A01-AIDEV-001-H2`） |

## 案件の場面

!!! case "相談　Claude Code は何をしている？"

    **鈴木さん（データ）より：**
    Claude Code に「テストを直して」と頼むと、ファイルを読んで、直して、テストまで動かします。AI が自分でコマンドを打っているのですか。

    **山田さんより：**
    社内向けに、同じようなコード直しの AI を作りたいです。案を書きました。

    **黒田さん（DB）より：**
    中身が分からないものに、お店のコードを触らせるのは怖いです。何が起きているのか、仕組みで説明してください。

## まずイメージをつかもう

!!! analogy "例えると"

    厨房の受け渡し口です。

    - 料理長（モデル）は、自分では火に触れない。「この鍋の温度を測って」とカードに書いて渡すだけ
    - 助手（自分のプログラム）が道具を使い、結果をお盆にのせて返す
    - 料理長は、それまでのカードとお盆を全部見直してから、次のカードを書く。だから、カードとお盆はどんどん積み重なる

    **例えが合わないところ：** 本物の料理長は、前のカードを覚えています。言語モデルは、毎回の頼みで送られた会話だけを見ます。だから、プログラムが毎回すべてを送り直します。

![厨房の受け渡し口で、料理長が頼みのカードを書いて渡し、助手が道具を使って結果を返す。料理長の横には、古いカードと結果が積み重なっていく](img/agent.webp)
<p class="fig-caption">モデルは頼むだけ。動かすのは、こちらのプログラム。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 言語モデル | 会話（文章）を読んで、続きの文章を作る。それ自体は何も実行しない |
| API | プログラムからモデルを呼ぶ窓口。会話を送ると、応答が返る |
| JSON Schema | JSON の形を書く決まり。道具の入力の形を、モデルに伝えるのに使う |
| 例外 | プログラムの実行中の失敗。捕まえないと、プログラムが止まる |

### 公式の説明より

| こと | 説明 |
|---|---|
| 道具の約束 | モデルは自分では何も実行しない。決まった形の頼み（`tool_use`）を出し、こちらのコードが動かし、結果が会話に戻る |
| ループ | `stop_reason` が `"tool_use"` の間、道具を動かして会話を続ける。`"end_turn"` などで終わる |
| 結果の返し方 | 応答の `content` をそのまま assistant のメッセージとして足し、すべての `tool_use` に 1 つずつ `tool_result` を入れた user のメッセージを足す。道具が失敗したときも返す |
| 失敗 | 道具が失敗したら `is_error: true` で返す。モデルはやり直すことがあるので、回数を制限する |
| 道具の中身 | モデルが受け取るのは、道具の名前・説明・`input_schema` と結果だけ。中身のコードは受け取らない |
| Claude Code | 作業は「調べる・動かす・確かめる」のループ。道具の結果がループに戻り、次の判断に使われる |
| 会話の量 | 会話・読んだファイル・コマンドの出力が、モデルが一度に読める量（コンテキスト）を使う。いっぱいに近づくと、会話を要約して縮める |

!!! question "考えてみよう　`A01-AIDEV-001-Q1`"

    - Claude Code に「テストを直して」と頼んだとき、コマンドを実際に動かしているのは誰でしょう。モデルは何を出していますか。
    - 道具が失敗したとき、例外でループを止めずに `is_error` で返すと、何がよいのでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>エージェント | モデルが道具を選び、プログラムが動かし、結果を返す、をくり返す仕組み |
| <span class="term-star">★</span>tool_use・tool_result | モデルからの道具の頼みと、こちらからの結果。`id` で対応させる |
| <span class="term-star">★</span>コンテキスト | モデルが一度に読む会話の全体。道具の結果もここに積み重なる |
| ☆`stop_reason` | モデルが止まった理由。`tool_use` なら道具を待っている |
| ☆まねのモデル | 決まった筋書きで答える、テスト用の偽物のモデル |

## 自分で作ろう　`A01-AIDEV-001-H1`

**作るファイル：** `15-aidev/01-agent/agent.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:15-aidev/01-agent/agent.py -->
| 作るもの | すること |
|---|---|
| `validate(schema, data)` | 入力が `input_schema` に合わない点のリスト：required がない・型が違う（`True` は integer ではない）・`additionalProperties: false` で知らない項目 |
| `tool_specs(tools)` | モデルに渡す `{name, description, input_schema}` のリスト。`tools` は名前 → 道具（`name`・`description`・`input_schema`・`fn`）の辞書 |
| `call_tool(tools, block)` | 1 つの `tool_use` を動かして `tool_result` を返す。知らない道具・入力の誤り・例外は、`is_error: True` と、次にどうすればよいかが分かる文で返す |
| `run(model, tools, task, max_turns=20)` | `model.create(messages=, tools=, system=)` を呼び、応答をそのまま足し、結果を 1 つの user のメッセージにまとめて足す。`stop_reason` が `tool_use` でなければ終わり。`max_turns` で `"max_turns"` |
| `run` が返すもの | `messages`・`turns`・`stop`・`requests`（1 回ごとの `usage.input_chars`）・`usage` の合計・`tool_calls`（`(名前, エラーか)` のリスト） |
<!-- /design -->

```bash
python check.py A01-AIDEV-001-H1
```

## 自分で作ろう　`A01-AIDEV-001-H2`

**作るファイル：** `15-aidev/01-agent/tools.py`（標準ライブラリだけ）

<!-- design:15-aidev/01-agent/tools.py -->
| 作るもの | すること |
|---|---|
| `Tool` | `name`・`description`・`input_schema`・`fn` を持つ dataclass |
| `safe_path(root, rel)` | `root` の中の場所を返す。`..`・絶対パス・外を指すシンボリックリンクは `PermissionError` |
| `truncate(text, limit=2000)` | 長い結果は、最初と最後の `limit // 2` 文字だけを残し、真ん中に省いた文字数を書く |
| `make_tools(root, limit=2000)` | `list_files`・`read_file(path)`・`edit_file(path, old, new)`・`run_tests()` の辞書 |
| `edit_file` | `old` がちょうど 1 か所のときだけ置きかえる。0 か所・2 か所以上は `ValueError` |
| `run_tests` | `pytest` を 60 秒の上限で動かし、出力を `truncate` して返す |
<!-- /design -->

```bash
python check.py A01-AIDEV-001-H2
python 15-aidev/01-agent/tools/run_agent.py
python 15-aidev/01-agent/tools/run_agent.py --runaway
python 15-aidev/01-agent/tools/run_agent.py --compare
```

## 測ってみよう

![モデルは道具を使いたいときにtool_useを返し、自分のプログラムが道具を動かして結果を返す。会話は毎回すべてモデルに送られ、少しずつ長くなる](img/agent-loop.svg)
<p class="fig-caption">エージェントは、モデル・ループ・道具の 3 つでできている。</p>

![1回目にテストを動かして3件の失敗を見つけ、2回目は違う場所を読んでエラーになる。一覧を見て2つのファイルを同時に読み、直してテストを通し、7回目に終わる](img/agent-trace.svg)
<p class="fig-caption">エラーを返すと、モデルは別の手を試せる。</p>

![会話は毎回すべて送る。テストの長い出力を縮めずに返すと、そのあとの回がずっと重くなり、合計は約6倍になった](img/agent-chars.svg)
<p class="fig-caption">道具の結果は、そのあとのすべての回で送られる。</p>

- まねのモデルは 7 回で直し終えた。道具は 7 回使い、そのうち 1 回（存在しない `src/price.py` を読む）がエラーだった
- エラーを `is_error` で返したので、モデルは一覧を見て、正しい場所を読み直した。例外で止めていたら、ここで終わっていた
- 4 回目は、2 つのファイルを同時に読む頼み（`tool_use` が 2 つ）だった。結果は 1 つの user のメッセージに、順に入れた
- 1 回に送った文字数は 927 → 7,871 文字と増えた。モデルは前の会話を覚えていないので、毎回すべてを送る
- テストの出力（約 2 万 3 千文字）を縮めずに返すと、2 回目以降がすべて重くなり、合計は 178,340 文字になった。2,000 文字に縮めると 30,321 文字（約 6 分の 1）
- 止まらないモデルは、`max_turns=8` で止まった。上限がなければ、送る量が増え続ける

!!! question "考えてみよう　`A01-AIDEV-001-Q2`"

    - 道具の結果を縮めると、送る量は減ります。代わりに何を失う心配がありますか。どう補いますか。
    - 道具を `shell`（どんなコマンドも動かせる）1 つにすると、作るのは簡単です。何が困りますか。

!!! info "現場では"

    道具を使うループは、SDK の道具の仕組み（Tool Runner など）や、Claude Code のような完成品で使うことが多いです。それでも、回数の上限・エラーの返し方・結果の長さ・作業できる場所の制限は、使う人が決めて確かめます。
    道具の結果には、外から来た文章（Web ページ・メール・ファイル）が入ります。その中の「指示」に従わせない作りにします（`A01-AIDEV-004`）。

## AIの仕事を確かめよう

```text
このお店のテストを直してください。
```

Claude Code にこう頼んだあと、次を確かめます。

| 確かめること | どう確かめるか |
|---|---|
| 使った道具 | 画面に出た道具の呼び出し（読む・直す・コマンド）を、順に説明できるか |
| 失敗からの立て直し | エラーになった呼び出しのあと、何を変えたか |
| 直ったかどうか | AI の「直しました」ではなく、自分でテストを動かして確かめたか |
| 触った範囲 | 頼んでいないファイルを直していないか（`git diff` で見る） |

## レビューしよう　`A01-AIDEV-001-R1`

山田さんの案：`15-aidev/01-agent/review/yamada_agent.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `agent.py`・`tools.py` と `run_agent.py` の結果で説明してください。
- 直した方針を書いてください。

## Claudeと答え合わせしよう

```text
A01-AIDEV-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - モデルは何も実行しない。道具の頼みを出すだけで、動かすのはこちらのプログラム
    - 道具の失敗は、止めずに `is_error` と分かりやすい文で返す。回数には上限を付ける
    - 会話は毎回すべて送られる。道具の長い結果は、そのあとのすべての回を重くする
    - 道具の数・作業できる場所・結果の長さを決めるのは、エージェントを作る人

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 2 回目でモデルが「結果がない」と言う | すべての `tool_use` に、同じ `id` の `tool_result` を返したか |
| 結果が 2 つの user のメッセージに分かれる | 1 回の応答の結果は、1 つの user のメッセージにまとめたか |
| `safe_path` をリンクですり抜けられる | `resolve()` してから、`root` の中かを比べたか |
| `edit_file` が違う場所を直す | `old` がちょうど 1 か所かを数えたか |

!!! next "次のレベル"

    次の `A01-AIDEV-002` では、本物の Claude Code が使った道具を Hooks で記録し、AI がしたことを読み解きます。
