---
id: A01-AIDEV-006
title: チームに配る（全員の設定をそろえたい）
level: 上級
area: AI開発
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  claude_code: "2.1.354"
sources:
  - title: "Claude Code：Settings（設定の層と強さ）"
    url: "https://code.claude.com/docs/en/settings"
  - title: "Claude Code：Managed settings"
    url: "https://code.claude.com/docs/en/managed-settings"
  - title: "Claude Code：Plugins reference"
    url: "https://code.claude.com/docs/en/plugins-reference"
  - title: "Claude Code：Plugin marketplaces"
    url: "https://code.claude.com/docs/en/plugin-marketplaces"
---

# チームに配る（全員の設定をそろえたい）

## このページでできるようになること

- 5 つの層の設定がどう重なるか（強い層が勝つ値・つなげるリスト・管理者だけの規則）を、自分のプログラムで再現して説明できる
- ここまで作った Hooks・Subagent・Skill・MCP サーバーを、1 つの Plugin とマーケットプレイスにまとめられる
- 公式の検証（`claude plugin validate`）が見ることと見ないことを測り、チームの決まりを自分で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/06-team/fixtures/settings` | 最初からある。`user`・`project`・`local`・`cli`・`managed` の 5 つの層の設定の例 |
| `15-aidev/06-team/fixtures/assets` | 最初からある。チームで配りたい道具（Subagent・Skill・守りの Hooks・在庫 MCP の置き場所） |
| `15-aidev/06-team/fixtures/yamada-plugin` | 最初からある。山田さんが作った Plugin |
| `15-aidev/06-team/tools/effective.py` | 最初からある。層を重ねた結果と、Bash のコマンドがどうなるかを見る |
| `15-aidev/06-team/tools/package.py` | 最初からある。Plugin とマーケットプレイスを作り、自分の決まりと公式の検証の両方で確かめる |
| `15-aidev/06-team/review/yamada_team.md` | 最初からある。山田さんの案（`A01-AIDEV-006-R1`で調べる） |
| `15-aidev/06-team/settings_merge.py` | 自分で作る（`A01-AIDEV-006-H1`） |
| `15-aidev/06-team/build_plugin.py` | 自分で作る（`A01-AIDEV-006-H2`） |

## 案件の場面

!!! case "相談　全員の設定をそろえたい"

    **黒田さんより：**
    前のレッスンで作った守りの Hooks を、入れている人と入れていない人がいます。本番の DB に触れないようにする規則も、人によって違います。

    **鈴木さんより：**
    新しく入った人に、Subagent と Skill と MCP の設定を 1 つずつ説明するのが大変です。

    **山田さんより：**
    Plugin にまとめました。`claude plugin validate` にも合格したので、安全です。

## まずイメージをつかもう

!!! analogy "例えると"

    店の決まりと、道具箱です。

    - 道具箱（Plugin）：同じ道具を、全員に同じ形で配る
    - 壁の決まり（管理者の設定）：鍵がかかっていて、店員が書きかえられない
    - 各自のメモ（自分の設定）：自分の作業台には貼れるが、壁の決まりより強くはならない

    **例えが合わないところ：** 店の決まりは 1 枚ですが、Claude Code の設定は 5 つの層が重なります。値によって、「強い層が勝つ」ものと「全部つなげる」ものがあります。

![店長が、カウンターの前で並ぶ店員へ同じ中身の道具箱を1つずつ渡す。箱には小さな番犬の人形も入っている。上には鍵のかかった決まりの板がある](img/team.webp)
<p class="fig-caption">同じ道具を配り、変えてはいけない決まりには鍵をかける。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 権限の規則 | deny → ask → allow の順で、最初に当たったものが決まり（`A01-AIDEV-004`） |
| Hooks・Subagent・MCP | ここまでのレッスンで作った道具（`A01-AIDEV-002`〜`005`） |
| 設定の上書き | 共通の設定に、環境ごとの差分を重ねる考え方（10 章 DevOps） |
| 秘密を配らない | 鍵はリポジトリや配る物に入れず、秘密の置き場から渡す（11 章 セキュリティ） |

### 公式の説明より

| こと | 説明 |
|---|---|
| 層の強さ | 強い順に、managed（管理者）・command line・project local（`.claude/settings.local.json`）・shared project（`.claude/settings.json`）・user（`~/.claude/settings.json`）。環境変数は、この層には入らない |
| リスト | `permissions.allow` のように、同じリストを複数のファイルに書くと、1 つを選ばずにつなげる |
| 管理者の設定の場所 | macOS は `/Library/Application Support/ClaudeCode/managed-settings.json`、Linux と WSL は `/etc/claude-code/managed-settings.json` |
| 管理者だけの項目 | `allowManagedPermissionRulesOnly`（開発者の設定の権限の規則を効かせない）・`allowManagedHooksOnly`（組織が配った Hooks だけを動かす）など |
| 共有の設定 | `.claude/settings.json` をコミットすると、全員が同じ権限・Hooks・Plugin の設定を受け取る。ただし allow の規則や `extraKnownMarketplaces` は、各自がフォルダを信頼してから効く |
| Plugin の形 | `.claude-plugin/plugin.json` に名前などを書く。`skills/`・`agents/`・`hooks/` などは、`.claude-plugin/` の中ではなく Plugin の一番上に置く |
| 名前 | 必須は `name` だけ。空白・`@`・`:` などは使えず、kebab-case にする。`claude-` などで始まる名前は使えない |
| `${CLAUDE_PLUGIN_ROOT}` | 入れた Plugin の場所。Hooks のコマンドや MCP の `command`・`args` で使う。Plugin を更新すると場所が変わる |
| マーケットプレイス | `.claude-plugin/marketplace.json` に `name`・`owner`・`plugins`。各 Plugin に `name` と `source`。`claude plugin marketplace add` で足し、`claude plugin install 名前@マーケットプレイス` で入れる |
| 検証 | `claude plugin validate ./my-plugin`。結果は合格・警告つき合格・不合格の 3 つ |

!!! question "考えてみよう　`A01-AIDEV-006-Q1`"

    - 共有の `.claude/settings.json` の deny に `Bash(psql *)` を書き、ある人が自分の `settings.local.json` の allow に `Bash(psql *)` を書きました。local のほうが強い層です。どうなるでしょう。
    - 「本番を指す環境の名前」は、どの層に書くべきでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>設定の層 | managed・command line・local・project・user の 5 つ。上ほど強い |
| <span class="term-star">★</span>管理者の設定（managed settings） | 組織が配り、開発者が上書きできない設定 |
| <span class="term-star">★</span>Plugin | Skill・Subagent・Hooks・MCP サーバーなどを 1 つにまとめて配る形 |
| ☆マーケットプレイス | Plugin の一覧。チームはここから入れる |
| ☆`${CLAUDE_PLUGIN_ROOT}` | 入れた Plugin の場所を指す変数 |

## 自分で作ろう　`A01-AIDEV-006-H1`

**作るファイル：** `15-aidev/06-team/settings_merge.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:15-aidev/06-team/settings_merge.py -->
| 作るもの | すること |
|---|---|
| `LAYERS`・`load_layers(folder)` | 弱い順に `user`・`project`・`local`・`cli`・`managed`。`<層>.json` を読み、ない層は `{}` |
| `merge(layers)` | `(重ねた設定, 出どころ)`。辞書は中まで重ね、1 つの値は強い層が勝つ。リストはつなげ、重なりは 1 つに。元の設定は書きかえない |
| 出どころ | 1 つの値は `{"env.KOMOREBI_ENV": "managed"}`、リストは `{"permissions.deny": [(値, 層), ...]}` |
| 管理者だけの規則 | managed の `allowManagedPermissionRulesOnly` が `true` なら、ほかの層の `allow`・`ask`・`deny` を捨てる。`allowManagedHooksOnly` が `true` なら、ほかの層の `hooks` を捨てる |
| `explain(key, layers)` | 強い順に各層の値を 1 行ずつ、最後に「`→ 値  層`」の行 |
<!-- /design -->

```bash
python check.py A01-AIDEV-006-H1
python 15-aidev/06-team/tools/effective.py
```

## 自分で作ろう　`A01-AIDEV-006-H2`

**作るファイル：** `15-aidev/06-team/build_plugin.py`（標準ライブラリだけ）

<!-- design:15-aidev/06-team/build_plugin.py -->
| 作るもの | すること |
|---|---|
| `check_name(name)` | kebab-case でない・`claude-` などで始まる・`claude` などそのものの名前なら、誤りの文のリスト |
| `build(assets, out, name, version, description, author)` | `out/<name>/` に Plugin を作る。`plugin.json`、道具のフォルダは一番上、`hooks/hooks.json` のコマンドは `python3 "${CLAUDE_PLUGIN_ROOT}"/hooks/guard.py`、`.mcp.json` の `args` も `${CLAUDE_PLUGIN_ROOT}` から |
| `marketplace(root, name, owner, plugins, description)` | `root/.claude-plugin/marketplace.json`。各 Plugin は `{name, source: "./plugins/<名前>", description}` |
| `validate(plugin)` | チームの決まりで確かめ、`[(level, code, message)]`。`bad-name`・`component-in-manifest-dir`・`absolute-path`・`unquoted-root`・`secret-in-mcp-env`・`claude-md`・`no-version` など |
<!-- /design -->

```bash
python check.py A01-AIDEV-006-H2
python 15-aidev/06-team/tools/package.py
```

`package.py` は、`claude` コマンドがあれば `claude plugin validate` も動かします。検証はファイルを読むだけで、モデルは呼びません。

## 自分の Claude Code に入れてみよう

```bash
claude plugin marketplace add ./15-aidev/06-team/out/komorebi-marketplace
claude plugin install komorebi-team@komorebi-tools
```

Claude Code の中で、Subagent の一覧に `release-checker` が、Skill に `incident-report` が増えたことを確かめます。
試したら、次の 2 つで外します。

```bash
claude plugin uninstall komorebi-team
claude plugin marketplace remove komorebi-tools
```

## 測ってみよう

![1つの値は強い層が勝ち、modelはcommand lineのhaiku、KOMOREBI_ENVはmanagedのdevになった。allowとdenyのリストは5つの層をつなげた](img/team-layers.svg)
<p class="fig-caption">値は強い層が勝ち、リストはつながる。</p>

![falseでは各自のBash(*)のallowで、rm -rf out/ まで聞かれずに通った。trueにすると管理者以外の規則が消え、聞くに変わった。psqlと強制pushは両方で止まった](img/team-only.svg)
<p class="fig-caption">管理者の規則だけにすると、各自の「全部許す」が効かなくなる。</p>

![公式の検証は名前の誤りとCLAUDE.mdを指摘したが、agentsの置き場所の誤りは何も言わず、絶対パスとパスワードは一覧に出すだけだった。自分の決まりはすべてをエラーか警告にした](img/team-validate.svg)
<p class="fig-caption">公式の検証は「Plugin として読めるか」を見る。チームの決まりは自分で足す。</p>

- `model` は command line の `haiku`、`KOMOREBI_ENV` は managed の `dev` になった。local の `prod` は効かなかった
- allow は 5 つの層をつなげて 6 件になり、local の `Bash(*)` と `Bash(psql *)` も入った。それでも `psql` は止まった。deny は層の強さでなく、判定の順（deny が先）で効く
- `allowManagedPermissionRulesOnly` を `true` にすると、各自の allow が消え、`git status` も `rm -rf out/` も「聞く」になった。管理者の deny は、どちらでも効いた
- 自分の Plugin は、公式の検証にもマーケットプレイスの検証にも合格した。Subagent と Skill が `komorebi-team:release-checker` のように一覧に出た
- 山田さんの Plugin は、公式の検証で名前の誤りが不合格になった。名前だけ直すと「警告つき合格」になった
- そのとき、`.claude-plugin/agents/` の Subagent は一覧に出ず、何も言われなかった（読みこまれない）。絶対パスの Hooks と `DB_PASSWORD` は、一覧に出るだけでエラーにはならなかった

!!! question "考えてみよう　`A01-AIDEV-006-Q2`"

    - 公式の検証に合格しても、チームで配る前に確かめることは何でしょう。3 つ挙げてください。
    - 管理者の設定で `allowManagedPermissionRulesOnly` を `true` にすると、何がよくなり、何が困るでしょう。

!!! info "現場では"

    会社として譲れない deny（本番の DB・秘密のファイル・強制 push）は管理者の設定で配り、プロジェクトの決まりは共有の `.claude/settings.json` でリポジトリと一緒に育てます。各自の好み（使うモデル・表示）は自分の設定に残します。
    Plugin はリポジトリで管理し、変更はレビューを通します。配る前に、公式の検証とチームの検証の両方を CI で動かします（`--strict` で警告も不合格にできます）。

## AIの仕事を確かめよう

```text
チームの Claude Code の設定と Plugin を作ってください。
```

| 確かめること | どう確かめるか |
|---|---|
| どの層に書いたか | 譲れない deny を、各自が上書きできる層に置いていないか |
| allow の広さ | 共有の設定に `Bash(*)` のような広い allow がないか |
| Plugin の置き方 | `agents/` などが `.claude-plugin/` の中に入っていないか |
| 場所と秘密 | 絶対パスや、`env` に書いた秘密がないか |
| 本物で確かめる | `claude plugin validate` を動かし、一覧に要るものがすべて出たか |

## レビューしよう　`A01-AIDEV-006-R1`

山田さんの案：`15-aidev/06-team/review/yamada_team.md`

- 9 つの項目のそれぞれで、何が問題かを、公式の説明と、自分の `settings_merge.py`・`build_plugin.py`・`package.py` の結果で説明してください。
- 直した方針（どの層に何を書き、Plugin に何を入れるか）を書いてください。

## Claudeと答え合わせしよう

```text
A01-AIDEV-006-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 設定は 5 つの層が重なる。1 つの値は強い層が勝ち、リストはつながる
    - deny は、どの層に書いても判定の順で先に効く。譲れないものは、管理者の設定で配る
    - Plugin は、道具をまとめて同じ形で配る。場所は `${CLAUDE_PLUGIN_ROOT}` で書き、秘密は入れない
    - 公式の検証は「読めるか」を見る。チームの決まりは、自分で検証を足す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| Plugin を入れても Subagent が出ない | `agents/` を `.claude-plugin/` の中に置いていないか |
| Hooks が他の人の環境で動かない | 自分の場所の絶対パスを書いていないか。`${CLAUDE_PLUGIN_ROOT}` を `"` で囲んだか |
| 共有の allow が効かない | 各自がフォルダを信頼したか |
| 名前で不合格になる | 空白・大文字・`claude-` で始まる名前にしていないか |

!!! next "次のレベル"

    次の `A01-AIDEV-007` では、AI が書いたコードを、テスト・レビュー・評価の仕組みで確かめます。
