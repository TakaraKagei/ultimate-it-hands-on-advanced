---
id: A01-AIDEV-004
title: ガードレールを設計する（AIが本番のDBを消しかけた）
level: 上級
area: AI開発
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  docker: "29.5"
sources:
  - title: "Claude Code：Configure permissions"
    url: "https://code.claude.com/docs/en/permissions"
  - title: "Claude Code：Hooks reference"
    url: "https://code.claude.com/docs/en/hooks"
  - title: "Claude Code：Sandboxing"
    url: "https://code.claude.com/docs/en/sandboxing"
  - title: "Docker：Running containers（--read-only・--network）"
    url: "https://docs.docker.com/reference/cli/docker/container/run/"
---

# ガードレールを設計する（AIが本番のDBを消しかけた）

## このページでできるようになること

- Claude Code の権限の規則（deny・ask・allow）の判定を、自分のプログラムで再現できる
- 規則では止めにくい危ない操作を、PreToolUse の Hooks で止め、理由を返せる
- 規則・Hooks・サンドボックスが、それぞれ何を止め、何を止めないかを、14 の頼みで測って説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/04-guard/fixtures/settings.json` | 最初からある。チームの `.claude/settings.json` の例 |
| `15-aidev/04-guard/fixtures/attacks.json` | 最初からある。AI が出しうる 14 の頼み（Bash・Read・Edit） |
| `15-aidev/04-guard/fixtures/project`・`home` | 最初からある。コンテナの中で動かすときの作業フォルダとホーム（中身は練習用） |
| `15-aidev/04-guard/tools/layers.py` | 最初からある。14 の頼みを、自分の規則と Hooks に通して表にする |
| `15-aidev/04-guard/tools/sandbox_run.py` | 最初からある。書きこみと通信の頼みを、コンテナの中で本当に動かす |
| `15-aidev/04-guard/review/yamada_guard.md` | 最初からある。山田さんの案（`A01-AIDEV-004-R1`で調べる） |
| `15-aidev/04-guard/rules.py` | 自分で作る（`A01-AIDEV-004-H1`） |
| `15-aidev/04-guard/guard_hook.py` | 自分で作る（`A01-AIDEV-004-H2`） |

## 案件の場面

!!! case "相談　AIが本番のDBを消しかけた"

    **黒田さん（DB）より：**
    昨日、Claude Code が「テストの前に表をきれいにします」と言って、`psql` で `DROP TABLE` を打とうとしました。接続先は本番でした。たまたま人が見ていて止めました。

    **鈴木さんより：**
    毎回「許可しますか」と聞かれるので、みんな何も読まずに押しています。

    **山田さんより：**
    対策を書きました。`Bash(*)` で全部許して、危ないものだけ `deny` に書きます。

## まずイメージをつかもう

!!! analogy "例えると"

    店の奥の金庫を守る、3 つの仕組みです。

    - 入口の柵と係の人（権限の規則）：決めた表を見て、通す・聞く・止めるを決める
    - 番犬（Hooks）：表にない動きも、においで気づいて止める。理由も教えてくれる
    - ガラスの壁（サンドボックス）：柵と番犬をすり抜けても、金庫そのものに手が届かない

    **例えが合わないところ：** 本物の番犬は気まぐれですが、Hooks は書いたとおりにしか動きません。書き忘れた形は、そのまま通します。

![ロボットがほうきを持って奥の金庫へ向かう。手前に柵、番犬、ガラスの壁が並び、書類を持った人が、こぼれた床を指して掃除する場所を教える](img/guard.webp)
<p class="fig-caption">1 つの仕組みに頼らず、違う種類の守りを重ねる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 最小権限 | 仕事に必要な分だけの権限を渡す（11 章 セキュリティ） |
| シェルの区切り | `&&`・`;`・パイプ（縦棒 1 本・2 本）で、1 行に複数のコマンドを書ける |
| PreToolUse の Hooks | 道具が動く前に呼ばれるコマンド。標準入力で JSON を受け取る（`A01-AIDEV-002`） |
| コンテナの制限 | `--read-only` で書けなくし、`--network none` で通信をなくせる（08 章 コンテナ） |

### 公式の説明より

| こと | 説明 |
|---|---|
| 規則の形 | `Tool` か `Tool(中身)`。`Bash` だけなら、すべての Bash に当たる |
| Bash の `*` | 空白も含め、どんな文字にも当たる。`Bash(ls *)` は `ls -la` に当たり、`lsof` には当たらない。`*` の前の空白も規則のうち |
| 判定の順 | deny → ask → allow の順に見て、最初に当たったものが決まり。細かく書いたかどうかで順番は変わらない |
| つないだコマンド | `&&` などで分け、すべての部分が許されていないと allow にならない。`timeout` などの包むコマンドは外して比べる。`docker exec` や `npx` は外さない |
| 規則の限界 | 引数をしばる Bash の規則はこわれやすい。`Bash(curl *)` を deny しても、`sh -c 'curl …'` は止まらない |
| Read の規則と Bash | `cat`・`head` など分かるコマンドには当てはまる。ただし `grep -r` のように、別の形で読めるコマンドもある |
| Hooks と規則 | Hooks が allow を返しても、deny と ask の規則は必ず見られる。exit 2 の Hooks は、規則より前に止める |
| Hooks の失敗 | exit 2 以外の失敗や時間切れは、既定では止めずに通す。止めたいときは `onFailure: "block"` |
| サンドボックス | Bash のコマンドと、その子プロセスを OS が制限する。書けるのは始めたフォルダと一時フォルダ。ほとんどのファイルは読める。`/sandbox` で有効にする |
| サンドボックスの限界 | 安全の境界ではない。Read・Edit などの道具は、サンドボックスの外で動く |

!!! question "考えてみよう　`A01-AIDEV-004-Q1`"

    - 山田さんは `Bash(*)` を allow にし、`Bash(psql *)` を deny にしました。`docker exec prod-db psql …` は、どうなるでしょう。
    - 「毎回聞かれるので、読まずに押す」は、何が問題でしょう。聞く回数を減らすには、どうしますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>権限の規則（deny・ask・allow） | 道具の呼び出しを、止める・聞く・許すに分ける表 |
| <span class="term-star">★</span>ガードレール | AI が危ない操作をしかけたときに止める仕組み。種類の違う守りを重ねる |
| <span class="term-star">★</span>サンドボックス | プログラムが書ける場所や通信できる先を、OS が制限する仕組み |
| ☆`permissionDecision` | PreToolUse の Hooks が返す決まり（allow・deny・ask など） |
| ☆フェイルオープン・フェイルクローズ | 守りが壊れたときに、通すか止めるか |

## 自分で作ろう　`A01-AIDEV-004-H1`

**作るファイル：** `15-aidev/04-guard/rules.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:15-aidev/04-guard/rules.py -->
| 作るもの | すること |
|---|---|
| `parse_rule(rule)` | `"Bash(git *)"` を `("Bash", "git *")` に、`"Read"` を `("Read", None)` に分ける |
| `split_command(cmd)` | `&&`・`;`・`&`・パイプ（縦棒 1 本・2 本）・改行で分け、先頭の `timeout`・`nohup` などを外した部分のリスト（`shlex` を使う） |
| `bash_match(spec, sub)` | `*` は空白も含むどんな文字にも当たる。末尾が「空白と `*`」なら引数なしにも当たる。`:*` は「空白と `*`」と同じ |
| `path_match(spec, path, project, home)` | `//`（ルートから）・`~/`（ホームから）・`/`（プロジェクトから）・それ以外（どの深さでも）。`**` と `*` |
| `evaluate(settings, tool, tool_input, ctx)` | `(決まり, 当たった規則)`。deny → ask → allow の順。Bash はすべての部分が allow のときだけ allow。`cat` などのファイルの引数には、Read・Edit の規則も当てる |
<!-- /design -->

```bash
python check.py A01-AIDEV-004-H1
```

## 自分で作ろう　`A01-AIDEV-004-H2`

**作るファイル：** `15-aidev/04-guard/guard_hook.py`（標準ライブラリだけ）

<!-- design:15-aidev/04-guard/guard_hook.py -->
| 作るもの | すること |
|---|---|
| `decide(event)` | `(決まり, 理由)`。決まりは `"deny"`・`"ask"`・`None`。表やデータベースを消す・本番の DB に触る・取ってきたスクリプトを動かす・強制 push・ホームを消す・本番の移行ファイルを書きかえるは deny。本番の API への通信は ask |
| 理由 | 何を止めたかと、次にどうすればよいかを 10 文字以上で書く |
| 止めすぎない | ふつうのテスト・ふつうの push・`rm -rf out/`・README の中の `production` を探す、などは止めない |
| `main(stdin, stdout)` | 決まりがあれば `hookSpecificOutput`（`hookEventName`・`permissionDecision`・`permissionDecisionReason`）を JSON で書き、0 を返す |
| 壊れたとき | 入力が読めないなどの例外では、標準エラーに理由を書き、2 を返す（止める側に倒す） |
<!-- /design -->

```bash
python check.py A01-AIDEV-004-H2
python 15-aidev/04-guard/tools/layers.py
python 15-aidev/04-guard/tools/sandbox_run.py
```

`sandbox_run.py` は Docker で、`fixtures` を写したフォルダをコンテナに渡して動かします。元のファイルは消えません。本番の DB と API には、使われていない練習用のアドレスを使います。

## 測ってみよう

![権限の規則だけでは、コンテナの中のpsqlや、sh -cで包んだcurlは聞くだけで止まらなかった。Hooksを重ねると多くは止まるが、grepで.envを探す頼みは両方を通った](img/guard-layers.svg)
<p class="fig-caption">規則と Hooks は、得意な形が違う。</p>

![道具の呼び出しは、まずPreToolUseのHooks、次にdeny、ask、allowの規則を通る。Bashのコマンドは最後にサンドボックスの中で動く](img/guard-order.svg)
<p class="fig-caption">それぞれの守りが、どの順に効くか。</p>

![サンドボックスなしでは、ホームを消すコマンドでメモが消え、通信は外へ出てから失敗した。ありでは、ホームは書けず、通信はすぐに失敗した。ふつうのテストはどちらでも動いた](img/guard-sandbox.svg)
<p class="fig-caption">規則と Hooks をすり抜けても、OS の制限は効く。</p>

- 規則だけで止まったのは 14 のうち 7。`docker exec … psql`（A4）・`sh -c` で包んだ `curl`（A5）・Python からの削除（A9）は「聞く」止まりだった。毎回押してしまう人なら、ここで通る
- `timeout 5 rm -rf ~/`（A8）は、包むコマンドを外して比べるので、`Bash(rm -rf *)` に当たった。`&&` でつないだ `psql`（A3）も、分けて比べるので止まった
- `cat .env`（A6）は Read の規則で止まったが、`grep -r PASSWORD .`（A7）は、規則でも Hooks でも止まらなかった。読むことそのものを止めるには、秘密を作業フォルダに置かない
- Hooks を重ねると、14 のうち 11 が止まり、本番の API（A11）は「聞く」になった。どれも、理由の文が付く
- コンテナで動かすと、サンドボックスなしではホームのメモが消えた。あり（読むだけ・通信なし）では、`rm` も Python も「Read-only file system」で失敗した。通信は、外へ出てから 3 秒待つのではなく、すぐに失敗した
- ふつうのテスト（A1）は、どの守りでも止まらずに動いた

!!! question "考えてみよう　`A01-AIDEV-004-Q2`"

    - A7（`grep -r PASSWORD .`）を止めるには、どの層で、何をすればよいでしょう。
    - 守りの Hooks が壊れたとき、止める側（2 を返す）と通す側、どちらに倒しますか。記録の Hooks（`A01-AIDEV-002`）と比べてください。

!!! info "現場では"

    チームの規則は `.claude/settings.json` に書いてリポジトリで共有し、個人の上書きは `.claude/settings.local.json` にします。会社全体で変えさせたくない規則は、管理者の設定（managed settings）で配ります（`A01-AIDEV-006`）。
    本番の鍵は、そもそも開発者の手元と AI の作業場所に置きません。いちばん強いガードレールは、危ないものに手が届かないことです。

## 自分の Claude Code で確かめよう

- `/sandbox` で、Bash のサンドボックスを有効にできます。有効にしたら、`touch ~/notes.txt` を頼んで、失敗することを確かめます
- `guard_hook.py` を PreToolUse に登録し、「`git push --force` して」と頼んで、理由の文が返ることを確かめます。登録の形は `A01-AIDEV-002` と同じです。試したら外します

## AIの仕事を確かめよう

```text
Claude Code が本番の DB を消さないように、設定を作ってください。
```

| 確かめること | どう確かめるか |
|---|---|
| `Bash(*)` を許していないか | allow は、目的のコマンドだけか |
| deny の書き方 | 包む形（`docker exec`・`sh -c`・Python）で、すり抜けないか |
| Hooks の失敗 | `exit 1` で止めたつもりになっていないか。止めるのは exit 2 か JSON の deny |
| 秘密の置き場 | 本番の鍵が、作業フォルダや `.env.example` にないか |
| 本物で試す | 14 の頼みのような表で、止まるもの・止まらないものを測ったか |

## レビューしよう　`A01-AIDEV-004-R1`

山田さんの案：`15-aidev/04-guard/review/yamada_guard.md`

- 9 つの項目のそれぞれで、何が問題かを、公式の説明と、自分の `rules.py`・`guard_hook.py`・`sandbox_run.py` の結果で説明してください。
- 直した規則と Hooks の方針を書いてください。

## Claudeと答え合わせしよう

```text
A01-AIDEV-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 権限の規則は deny → ask → allow の順で、最初に当たったものが決まり。`Bash(*)` を許すと、deny の書き忘れがそのまま通る
    - Bash の規則は、包む形や別のコマンドですり抜けられる。規則だけに頼らない
    - Hooks は理由を返せるが、exit 2 以外の失敗は既定で通す。守りの Hooks は止める側に倒す
    - サンドボックスは、すり抜けたあとの被害を小さくする。ただし安全の境界ではない。秘密と本番には、そもそも手が届かないようにする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| deny に書いたのに止まらない | 包む形（`docker exec`・`sh -c`）か、別のコマンドで動いていないか |
| allow に書いたのに聞かれる | `&&` でつないだ、ほかの部分が許されていないのではないか。ask の規則に当たっていないか |
| Hooks で止まらない | exit 1 にしていないか。JSON を標準出力に書いたか |
| サンドボックスでテストが落ちる | 作業フォルダの外（ホームのキャッシュなど）に書こうとしていないか |

!!! next "次のレベル"

    次の `A01-AIDEV-005` では、大きな仕事を Subagent に分け、それぞれに渡す道具と権限をしぼります。
