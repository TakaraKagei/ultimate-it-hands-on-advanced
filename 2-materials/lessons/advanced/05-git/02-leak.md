---
id: A01-GIT-002
title: 事故への対応（秘密の鍵をpushした）
level: 上級
area: Git
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  git: "2.54"
  python: "3.14"
sources:
  - title: "GitHub Docs：Removing sensitive data from a repository"
    url: "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository"
  - title: "GitHub Docs：About push protection"
    url: "https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection"
  - title: "Git ドキュメント：git-filter-branch"
    url: "https://git-scm.com/docs/git-filter-branch"
  - title: "Git ドキュメント：git-push（--force-with-lease）"
    url: "https://git-scm.com/docs/git-push"
  - title: "Git ドキュメント：git-clone（--local）"
    url: "https://git-scm.com/docs/git-clone"
  - title: "Git ドキュメント：git-gc"
    url: "https://git-scm.com/docs/git-gc"
---

# 事故への対応（秘密の鍵をpushした）

## このページでできるようになること

- 秘密を push したとき、「止める → 調べる → 消す → 知らせる」の順番と、その理由を説明できる
- リポジトリのすべてのオブジェクト（どこからも届かないものも）から秘密を探し、どの参照から届くかを示せる
- 履歴を書きかえる道具を自分で作り、何が残るか（ほかの参照・索引・共有のリポジトリ・同僚のクローン）を測って確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/02-leak/tools/make_incident.py` | 最初からある。事故の場面（共有のリポジトリ・山田さんとボブさんのクローン）を `out/incident/` に作る |
| `05-git/02-leak/tools/keyservice.py` | 最初からある。決済の鍵のサービス（作りもの）。使われた記録を見る・鍵を無効にする |
| `05-git/02-leak/review/yamada_report.md` | 最初からある（`A01-GIT-002-R1`で調べる） |
| `05-git/02-leak/leakscan.py` | 自分で作る（`A01-GIT-002-H1`） |
| `05-git/02-leak/rewrite.py` | 自分で作る（`A01-GIT-002-H2`） |

鍵やパスワードは、この教材のための作りものです。どこにも使えません。

## 案件の場面

!!! case "相談　決済の鍵を push してしまいました"

    **山田さんより：**
    決済の鍵が入った `.env` を、共有のリポジトリの main に push してしまいました。もう履歴から消して force push したので、解決しました。

    **北村CTOより：**
    鍵の記録を見ると、push の6分後に、知らない場所から鍵が使われています。何が終わっていて、何が終わっていないのか、確かめましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    店の合鍵を、外の掲示板に貼ってしまいました。

    - 掲示板からはがしても、通りがかりの人がもう写真に撮っているかもしれない（clone・フォーク・CI のログ）
    - だから、まず錠前を取りかえる（鍵を無効にして、新しい鍵にする）。これで、写しは役に立たなくなる
    - そのあと、掲示板や写しを集めて片づける（履歴を書きかえる）。誰に見られたかを調べて、関係する人に知らせる

    **例えが合わないところ：** 掲示板の紙は1枚ですが、Git の秘密は、ブランチ・タグ・reflog・同僚のパソコンと、たくさんの場所に同じものが残ります。逆に、Git の中なら、どこに残っているかを道具で全部探せます。

![左では作業の人が扉の鍵を新しいものに取りかえている。真ん中の人は掲示板から鍵の紙をはがす。右の2人の板や壁の絵には、同じ鍵の写しが残っている](img/leak.webp)
<p class="fig-caption">まず錠前を取りかえる。はがすのは、そのあと。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| push | 手元のコミットを、共有のリポジトリへ送る。一度送ると、だれでも取れる |
| 履歴 | 古いコミットも全部残る。最新のファイルから消しても、昔のコミットには残る |
| 秘密 | API キー・パスワード・秘密の鍵。持っている人は、その人として動ける |
| .gitignore | 入れないファイルの名前を書く。すでに入ったファイルには効かない |
| 鍵の取りかえ | 漏れた鍵は使えなくし、新しい鍵に替える |

### 消しても残る場所

前のレッスンで見たとおり、オブジェクトは「どこかから指されている」あいだは消えません。履歴を書きかえると新しいコミットができますが、古いコミットを指すものが1つでも残れば、秘密も残ります。

![push した秘密が、自分の手元のほかのブランチ・控え・reflog・索引、共有のリポジトリの届かないオブジェクト、同僚のクローン・フォーク・CIのログに残ることを、3つの場所に分けて表した図](img/leak-where.svg)
<p class="fig-caption">書きかえで消せるのは、自分が触れる場所だけ。</p>

### 対応の順番

GitHub の説明でも、秘密（パスワード・トークンなど）なら、まず無効にするか取りかえるように書かれています。無効にしたあとなら、履歴の書きかえはふつう要らない、とも書かれています。書きかえには副作用があるからです（同僚の作業を壊す・古い履歴を呼び戻す）。

![push の6分後に知らない場所から鍵が使われ、6時間後に気づいた時間の流れと、止める・調べる・消す・知らせるの4つの順番を表した図](img/leak-order.svg)
<p class="fig-caption">この場面の記録では、push の6分後に使われた。気づいたときには、もう読まれていると考えて動く。</p>

!!! question "考えてみよう　`A01-GIT-002-Q1`"

    - 鍵を無効にする前に、まず履歴を書きかえて force push すると、何が問題でしょうか。逆に、鍵を無効にしたあとでも履歴を書きかえたほうがよいのは、どんな場合でしょうか。
    - 「止める」のあとの「調べる」で、鍵のサービスの記録（`keyservice.py usage`）から何を読み取り、誰に何を知らせますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>鍵の無効化・取りかえ | 漏れた鍵を使えなくし、新しい鍵を出すこと（ローテーション） |
| <span class="term-star">★</span>履歴の書きかえ | 過去のコミットを作り直すこと。ID が変わるので、ほかの人のクローンと合わなくなる |
| <span class="term-star">★</span>force push | 共有のリポジトリのブランチを、つながっていない履歴で上書きすること。`--force-with-lease` は、相手のブランチが自分の知っている位置のときだけ上書きする |
| ☆プッシュ保護 | push の中に秘密があると、受け取る前に止めるしくみ（GitHub などにある） |
| ☆git filter-repo | 履歴を書きかえる道具。git の説明でも filter-branch の代わりにすすめられている（この教材では入れずに、自分で作る） |
| ☆エントロピー | 文字列のでたらめさ。秘密らしい文字列を見分ける手がかり |

## 自分で作ろう　`A01-GIT-002-H1`

**作るファイル：** `05-git/02-leak/leakscan.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/02-leak/tools/make_incident.py
touch 05-git/02-leak/leakscan.py
```

<!-- design:05-git/02-leak/leakscan.py -->
| 作るもの | すること |
|---|---|
| `entropy(s)` | 1文字あたりのシャノンのエントロピー（ビット）。空の文字列は 0 |
| `find_secrets(text)` | `[(行番号, 種類, 見つけた文字列)]` を行の順に。種類は `kmr_key`（`kmr_live_` か `kmr_test_` と16進32文字）・`private_key`（`-----BEGIN … PRIVATE KEY-----` の行）・`assignment`（名前に password・passwd・secret・api_key・token を含む変数へ、引用符つきで12文字以上を入れていて、エントロピーが 3.0 以上。ほかの種類と重なるものは除く） |
| `objects(repo)` | `{ID: 種類}`。どこからも指されていないものも含めて全部（`git cat-file --batch-all-objects --batch-check` を使ってよい） |
| `where(repo, blob)` | `(場所のリスト, コミットの集合)`。場所は、すべての参照（`git for-each-ref`）について、その履歴でそのブロブがあるパスを `(参照の名前, パス)` で、名前順に。参照からは届かず reflog（`git rev-list --reflog`）からだけ届くものは、参照の名前を `"reflog"` にする |
| `Finding`・`scan_repo(repo)` | `Finding(blob, line, kind, value, places, commits)` のリスト（ブロブの ID・行の順）。どこからも届かないものは places が空 |
<!-- /design -->

```bash
python check.py A01-GIT-002-H1
```

## 自分で作ろう　`A01-GIT-002-H2`

**作るファイル：** `05-git/02-leak/rewrite.py`。前のレッスンのオブジェクトの知識で、履歴を書きかえます（git の `cat-file`・`ls-tree`・`mktree`・`hash-object`・`update-ref` を使ってよい）。

<!-- design:05-git/02-leak/rewrite.py -->
| 作るもの | すること |
|---|---|
| `rewrite(repo, drop_paths=(), replace=None, refs=None)` | refs（省略すると `refs/heads` と `refs/tags` の全部）の履歴を、古い順に作り直す。drop_paths のファイルを消し（空になったフォルダも消す）、すべてのブロブで replace（`{古い bytes: 新しい bytes}`）を置きかえる。コミットの作者・時刻・メッセージはそのまま、親は作り直したものに。中身が変わらないコミットは同じ ID のまま。参照を新しい先に動かし、注釈付きタグは指す先を書きかえたタグを作る。`{古いコミット: 新しいコミット}` を返す |
| `forget(repo)` | 手元から古いものを今すぐ消す：`refs/original` を消し、索引を今の HEAD にそろえ（作業フォルダのファイルは消さない）、reflog を今すぐ期限切れにして `git gc --prune=now` |
<!-- /design -->

同じファイルを消すだけなら、`git filter-branch --index-filter 'git rm --cached --ignore-unmatch …'` と同じ ID になるはずです。チェックではそれを比べます。

```bash
python check.py A01-GIT-002-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/02-leak/tools/make_incident.py
python 05-git/02-leak/tools/keyservice.py usage
python -c "import sys; sys.path.insert(0, '05-git/02-leak'); import leakscan as l; [print(f.kind, f.places) for f in l.scan_repo('05-git/02-leak/out/incident/yamada')]"
```

場面を作り直しながら、書きかえ・push・gc・クローンの順に、どこに残るかを確かめます（`make_incident.py` は何度でも作り直せます）。

| 試したこと | 結果（この教室のパソコン、git 2.54） |
|---|---|
| 山田さんのクローンを調べる | 秘密は3つ：`.env` の決済の鍵・`deploy/id_deploy` の秘密鍵・`config.py` の古いパスワード（v1.0 のタグからも届く）。オブジェクト19個を0.19秒で調べた |
| 自作の rewrite で `.env` と `deploy/id_deploy` を消す | main・feature/menu・v1.0 の ID が `git filter-branch --index-filter` と同じ。filter-branch は `refs/original/` に古い履歴の控えを残す |
| 全部の参照を書きかえたあと（push の前） | 手元では、リモートの追跡ブランチ（`origin/main` など）から、まだ3つとも届く |
| push して forget したあと | 手元からは消えた。共有のリポジトリでは、どこからも届かないオブジェクトとして残り、古いコミットを ID で読めた |
| 共有のリポジトリで `git gc --prune=now` | 消えた（共有のリポジトリには reflog がない）。新しいクローンにも来ない |
| gc の前に、同じパソコンでパスを指定してクローン | 届かないオブジェクトも来た（パスを指定すると objects フォルダごと写す）。`file://` で取ると来ない |
| 書きかえる前からある同僚のクローンで `git pull --no-rebase` して push | 古い履歴がマージで戻り、共有のリポジトリの main に `.env` が戻った |
| 同じことを `git pull --rebase` で | `.env` は戻らず、同僚の自分のコミットだけが新しい履歴の上に乗った |

![正しい手順の各段階で、自分の手元・共有のリポジトリ・新しいクローン・前からある同僚のクローンに秘密が残っているかを表にした図](img/leak-steps.svg)
<p class="fig-caption">共有のリポジトリの gc と、同僚の取り直しまでして、やっと消える（自分が触れる場所の中では）。</p>

!!! question "考えてみよう　`A01-GIT-002-Q2`"

    - 書きかえて push したあとも、共有のリポジトリで古いコミットを ID で読めました。なぜでしょうか。GitHub のようなホスティングで、同じことを自分では消せないのはなぜでしょうか。
    - 前からある同僚のクローンで `git pull`（マージ）すると、消したはずの `.env` が戻りました。なぜでしょうか。同僚には何を頼めばよいでしょうか。

!!! info "現場では"

    秘密が漏れたら、まず鍵を無効にして取りかえ、鍵の使われた記録を調べます。決済のように被害が出うるものは、セキュリティの担当や関係する会社に、すぐ知らせます。履歴の書きかえは、そのあとに、ほかの人の作業を止めてもらってから行います。
    防ぐしくみも入れます：コミットの前に秘密を探す道具（pre-commit）・ホスティングのプッシュ保護・秘密を環境変数やシークレットの置き場に入れて、リポジトリには入れない決まり。

## AIの仕事を確かめよう

```text
間違えて API キーを GitHub に push しました。どうすればいいですか。
```

| 確かめること | どう確かめるか |
|---|---|
| 最初に「キーを無効にする」と言っているか | 書きかえの手順から始めていたら、順番が違う |
| `git rm` や新しいコミットで消せる、と言っていないか | 前のコミットのツリーから、まだ届く（leakscan で確かめる） |
| 同僚・フォーク・キャッシュに触れているか | GitHub の説明（sources）と比べる |
| すすめるコマンドが全部の参照を書きかえるか | main だけでなく、ほかのブランチ・タグも |

## レビューしよう　`A01-GIT-002-R1`

山田さんの報告：`05-git/02-leak/review/yamada_report.md`

- `make_incident.py` の場面を使い、報告の手順をそのとおりに試してください（`git filter-branch` のあと `git push --force origin main`）。そのあと、あなたの leakscan で、山田さんのクローン・共有のリポジトリ・ボブさんのクローンを調べてください。何が、どこに残っていますか。
- 報告の「解決しました」「ほかの人は何もしなくて大丈夫」は正しいでしょうか。正しい対応の手順と、報告に書くべきことを挙げてください。

## Claudeと答え合わせしよう

```text
A01-GIT-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 秘密を push したら、まず無効にして取りかえる。書きかえはそのあとの掃除で、それだけでは解決しない
    - 秘密は、ブランチ・タグ・reflog・索引・共有のリポジトリ・同僚のクローンに残る。全部の場所を道具で探す
    - 書きかえたら、共有の場所の gc と、同僚の取り直し（マージではなく rebase か、クローンし直し）までが必要
    - 報告には、時刻の流れ・使われた記録・したこと・残っていること・頼みたいことを書く

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `DB_PASSWORD = "…"` が見つからない | `\b` で名前の頭を区切っていないか（`DB_PASSWORD` の `_` と `P` のあいだは区切りにならない） |
| 書きかえたのに、ブロブがまだある | reflog・`refs/original`・索引・リモートの追跡ブランチが指していないか |
| filter-branch と ID が違う | 時刻やメッセージを書き直していないか。空になったフォルダを残していないか。親を作り直したものに替えているか |
| 注釈付きタグが古いコミットを指したまま | タグのオブジェクトの `object` の行を書きかえ、新しいタグを作っているか |
| 共有のリポジトリで gc しても残る | ほかのブランチ・タグが古いコミットを指していないか（全部 push したか） |

!!! next "次のレベル"

    次の `A01-GIT-003` では、「いつから遅くなった？」を、履歴を半分ずつ調べる `git bisect` で探します。あわせて、事故を起こしにくいブランチの使い方を考えます。
