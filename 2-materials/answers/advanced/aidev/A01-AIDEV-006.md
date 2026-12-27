---
lesson: A01-AIDEV-006
checked: 2026-12-27
---

# A01-AIDEV-006 模範解答・答え合わせ観点

実験の値は `experiment/effective.json`（層を重ねた結果）・`package.json`（自分の決まりと公式の検証）・`official-after-rename.txt`（山田さんの Plugin の名前だけを直して、Claude Code 2.1.354 の `claude plugin validate` に通した結果）。

## A01-AIDEV-006-Q1

### 模範解答

- `psql` は止まる
  - リストは層をまたいでつながるので、allow にも deny にも `Bash(psql *)` が入る
  - 判定は deny → ask → allow の順で、最初に当たったものが決まり。層の強さで deny を消すことはできない（実験でも、local に `Bash(psql *)` の allow があっても止まった）
  - ただし、包む形（`docker exec … psql`）は deny の規則をすり抜ける（`A01-AIDEV-004`）。Hooks やサンドボックスと重ねる
- 本番を指す環境の名前：
  - 各自が変えてはいけないなら、管理者の設定（managed）に書く。実験では、local の `prod` は managed の `dev` に負けた
  - 共有の `.claude/settings.json` に書くと、各自の local で上書きできてしまう
  - そもそも本番の鍵や接続先を、開発者の手元に置かない

### 必ず押さえる観点

- リストはつながり、deny は判定の順で効くことを述べている
- 譲れない値は、上書きされない層（managed）に置くことを述べている

### よくある誤解

- 「強い層の allow が、弱い層の deny に勝つ」→ リストはつながったうえで、deny が先に見られる

### 理解を深める追加質問

- `model` のような 1 つの値を、managed で固定すると、各自の作業に何が起きますか。

## A01-AIDEV-006-Q2

### 模範解答

- 公式の検証に合格しても確かめること：
  - 読みこまれない置き方がないか（`.claude-plugin/agents/` は何も言われず、一覧に出なかった）。`claude plugin validate` の一覧に、配りたい道具がすべて出ているか
  - 秘密が入っていないか（`DB_PASSWORD` の値は一覧に名前が出るだけだった）
  - 自分の環境だけの絶対パスがないか（Hooks の `/home/yamada/…` もエラーにならなかった）
  - ほかに：Hooks や MCP サーバーが何をし、どこに通信するか（公式の検証も、何を動かすか・どこに通信するかを一覧にする）
- `allowManagedPermissionRulesOnly: true`：
  - よくなる：各自の `Bash(*)` のような広い allow が効かなくなり、組織の規則だけで判定できる
  - 困る：プロジェクトで要る allow（テストのコマンドなど）も効かず、聞かれる回数が増える（実験では `git status` もテストも「聞く」になった）。聞かれすぎると、読まずに押すようになる
  - だから、管理者の設定に、チームで要る allow も一緒に入れて配る

### 必ず押さえる観点

- 公式の検証は「Plugin として読めるか」を見るもので、チームの決まりは別に確かめると述べている
- 管理者だけの規則の利点と、聞かれすぎる問題の両方を述べている

### よくある誤解

- 「validate に合格したから安全」→ 形の検証であって、中身の安全の確認ではない

### 理解を深める追加質問

- チームの検証（自分の `validate`）を CI で動かすとき、何を不合格にし、何を警告にしますか。

## A01-AIDEV-006-H1

### 模範解答

`2-materials/answers/advanced/aidev/A01-AIDEV-006/settings_merge.py`

- 弱い順に重ね、辞書は中まで、1 つの値は上書き、リストはつなげて重なりを除く
- 管理者だけの規則は、重ねる前に、ほかの層から該当する部分を取り除く
- 結果：`model = haiku`（cli）・`KOMOREBI_ENV = dev`（managed）・allow 6 件

### 必ず押さえる観点

- 値ごとに出どころを記録し、「なぜこの値か」を説明できる
- 元の設定を書きかえない（`deepcopy`）

### よくある誤解

- 「リストも強い層が勝つ」→ `permissions.allow` などはつながる。ただし公式の説明では、`fallbackModel` など一部はそうならない

### 理解を深める追加質問

- 公式の説明にある「つなげない」例外を 1 つ調べ、自分のプログラムでどう扱うかを考えてください。

## A01-AIDEV-006-H2

### 模範解答

`2-materials/answers/advanced/aidev/A01-AIDEV-006/build_plugin.py`

- 道具のフォルダを Plugin の一番上に写し、Hooks と MCP の場所は `${CLAUDE_PLUGIN_ROOT}` で書く
- マーケットプレイスの説明と、README の入れ方の 1 行を書くと、公式の検証の警告もなくなった
- 山田さんの Plugin には、`bad-name`・`component-in-manifest-dir`・`absolute-path`・`secret-in-mcp-env`・`claude-md` が出た

### 必ず押さえる観点

- 公式の決まり（名前・置き場所）と、チームの決まり（秘密・絶対パス）の両方を確かめている
- 秘密は、環境変数の参照（`${…}`）なら通している

### よくある誤解

- 「`${CLAUDE_PLUGIN_ROOT}` は Bash の中でも使える」→ 公式の説明では、Claude が Bash の道具で動かすコマンドには渡らない。使えるのは Hooks や MCP の設定など

### 理解を深める追加質問

- Plugin を更新したとき、前の版のデータを残したいなら、どこに置きますか（公式の説明の `${CLAUDE_PLUGIN_DATA}`）。

## A01-AIDEV-006-R1

### 模範解答

| 項目 | 問題 | 直し方 |
|---|---|---|
| 1 `claude-komorebi tools` | 空白で不合格、直しても `claude-` で始まる名前は使えない | `komorebi-team` のように、何をするかの kebab-case |
| 2 `.claude-plugin/agents/` | 読みこまれず、一覧にも出ない。公式の検証も何も言わなかった | `agents/` を Plugin の一番上に置く |
| 3 自分の絶対パス | ほかの人の環境では動かない。公式の検証もエラーにしない | `python3 "${CLAUDE_PLUGIN_ROOT}"/hooks/guard.py` |
| 4 `env` に `DB_PASSWORD` | 配る全員に秘密が渡り、リポジトリにも残る | Plugin に秘密を入れず、環境変数の参照や秘密の置き場を使う |
| 5 Plugin の `CLAUDE.md` | 読みこまれない（公式の検証の警告） | Skill（`skills/<名前>/SKILL.md`）にする |
| 6 deny は各自で消してもらう | リストはつながり、deny が先に効くので、local の allow では消えない。逆に「各自で消す」運用は守りにならない | 譲れない deny は管理者の設定で配る |
| 7 `KOMOREBI_ENV` を各自で | 実験では local の `prod` も書けた。本番を指す人が出る | 管理者の設定に置く。本番の接続先は手元に置かない |
| 8 validate に合格したから安全 | 形の検証で、2・3・4 は見つからなかった | チームの検証を足し、CI で両方を動かす |
| 9 managed で `Bash(*)` を allow | 全員の全コマンドが聞かれずに通り、各自が狭めることもできない（リストはつながる） | managed には譲れない deny と、本当に要る allow だけを書く |

### 必ず押さえる観点

- 9 つすべてに、公式の説明か実験の結果を根拠として付けている
- Plugin の形（1・2・3・5）と、設定の層（6・7・9）、検証の限界（8）を扱っている

### よくある誤解

- 「管理者の設定は、緩める方向にも使ってよい」→ 全員に効き、各自が狭められない。広げる設定ほど慎重に

### 理解を深める追加質問

- 新しく入った人が、Plugin を入れるだけで正しい設定になるようにするには、リポジトリに何を置きますか。
