---
id: A01-GIT-004
title: Rulesets・署名・リリース（リリースの事故）
level: 上級
area: Git
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  git: "2.54"
  openssh: "10.2"
  python: "3.14"
sources:
  - title: "Git ドキュメント：githooks（pre-receive）"
    url: "https://git-scm.com/docs/githooks"
  - title: "Git ドキュメント：git-receive-pack（Quarantine Environment）"
    url: "https://git-scm.com/docs/git-receive-pack"
  - title: "Git ドキュメント：git-config（gpg.format・gpg.ssh.allowedSignersFile）"
    url: "https://git-scm.com/docs/git-config"
  - title: "GitHub Docs：About rulesets"
    url: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets"
  - title: "GitHub Docs：Available rules for rulesets"
    url: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets"
  - title: "Conventional Commits 1.0.0"
    url: "https://www.conventionalcommits.org/en/v1.0.0/"
  - title: "Semantic Versioning 2.0.0"
    url: "https://semver.org/"
---

# Rulesets・署名・リリース（リリースの事故）

## このページでできるようになること

- 共有のリポジトリで「main を消せない・force push できない・タグを動かせない・署名が要る」を、pre-receive の決まりとして自分で作り、Rulesets の設定と対応づけられる
- コミットの署名が何を確かめ、何を確かめないかを、SSH の鍵で試して説明できる
- 決まった形のコミットメッセージから、次の版の番号とリリースノートを自動で作れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/04-release/tools/setup.py` | 最初からある。練習用の鍵（作りもの）・共有のリポジトリ・アリスとマロリーのクローンを `out/lab/` に作る |
| `05-git/04-release/tools/try_pushes.py` | 最初からある。9通りの push を試して、あなたの rules.py が受け付けるかを見る |
| `05-git/04-release/review/release_yamada.sh` | 最初からある（`A01-GIT-004-R1`で調べる） |
| `05-git/04-release/rules.py` | 自分で作る（`A01-GIT-004-H1`） |
| `05-git/04-release/release.py` | 自分で作る（`A01-GIT-004-H2`） |

## 案件の場面

!!! case "相談　同じ v1.4.0 なのに、中身が違う"

    **店長より：**
    本店と支店で、同じ「v1.4.0」を入れたはずなのに、支店だけポイントの計算が違います。

    **北村CTOより：**
    調べると、リリースのあとにタグを付け直していました。main も一度 force push で上書きされています。人の注意に頼らず、共有のリポジトリの側で止める決まりを入れましょう。リリースノートも手で書くのをやめます。

## まずイメージをつかもう

!!! analogy "例えると"

    店の倉庫の門に、係の人を置きます。

    - 入ってくる箱は、封の印が見本と合うかを確かめる（署名を許した鍵で確かめる）。送り状の名前は誰でも書けるので、名前だけでは信じない
    - 棚に置いた「v1.4.0」のびんは、のりで固定して動かせない（タグを動かせない）
    - 棚の箱を勝手に捨てたり、すり替えたりできない（main を消せない・force push できない）

    **例えが合わないところ：** 門の係は「封が見本と合うか」は確かめますが、箱の中身が正しいか（コードにバグがないか）は確かめません。署名は「誰が書いたか」を確かめるだけです。

![倉庫の門で、係の人が封つきの箱を受け取る。後ろの板には封の見本が貼ってある。棚には封をしたびんが並ぶ。左の人は封のない箱を抱えている](img/release.webp)
<p class="fig-caption">門で封を確かめ、棚のびんは動かせない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| タグ | 特定のコミットに付けた、動かさない名前。リリースの版に使う |
| 署名 | 付けるのは秘密の鍵。確かめるのは公開鍵 |
| SSH の鍵 | 公開鍵と秘密の鍵の組。秘密の鍵は、自分の手元から出さない |
| バージョンの番号 | 1.4.2 なら、左から大きい変更・機能の追加・直しの順 |
| フック | git の決まった時に動くスクリプト。サーバー側は、push を受け取る前に動く |

### 共有のリポジトリの門番

push を受けると、共有のリポジトリは参照を更新する前に pre-receive のフックを動かします。フックは標準入力で「古い ID 新しい ID 参照の名前」を1行ずつ受け取り、0 以外で終わると、どの参照も更新されません。届いたオブジェクトは、フックが終わるまで一時的な場所（quarantine）に置かれ、断られれば本体には入りません。

GitHub などでは、同じことを Rulesets（ブランチやタグの決まりの一覧）で設定します。

| このレッスンの決まり | GitHub の Rulesets の決まり |
|---|---|
| main を消せない | Restrict deletions |
| main に force push できない | Block force pushes |
| main の新しいコミットに署名が要る | Require signed commits |
| v* のタグを動かせない・消せない | タグを対象にした Ruleset で Restrict updates・Restrict deletions |
| （この教材では作らない） | Require a pull request before merging・Require status checks to pass before merging |

![pushが共有のリポジトリのpre-receiveの決まり（mainの削除・force push・署名、タグの固定）を通り、よければ更新され、反すれば全部断られる様子を表した図](img/rel-guard.svg)
<p class="fig-caption">人の注意ではなく、受け取る側で止める。</p>

### 署名が確かめること

コミットの作者（author）は、`git config user.name` に何を書いても、そのまま入ります。署名は、コミットの中身を秘密鍵で署名したものをコミットに入れ（`gpgsig`）、受け取る側が「許した人の公開鍵の一覧」（allowed_signers）で確かめます。

![アリスとマロリーがどちらも作者名をAliceにしたコミットを書き、アリスの鍵の署名は許した鍵の一覧と合って通り、マロリーの鍵の署名は合わずに断られる様子を表した図](img/rel-signature.svg)
<p class="fig-caption">名前は誰でも書ける。鍵は持っている人しか使えない。</p>

!!! question "考えてみよう　`A01-GIT-004-Q1`"

    - force push を止める決まりは、「古い ID が新しい ID の祖先か」で判定します。なぜこれで「上書き」が分かるのでしょうか。新しくブランチを作る push（古い ID が 0 の並び）は、どう扱えばよいでしょうか。
    - 署名つきのコミットだけを main に入れる決まりがあっても、防げないことは何でしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Rulesets | ブランチやタグへの決まり（消せない・force push できない・署名が要るなど）を、名前を付けてまとめたもの（GitHub） |
| <span class="term-star">★</span>コミットの署名 | コミットを秘密鍵で署名し、誰が書いたかを公開鍵で確かめられるようにすること。Git は GPG のほか SSH の鍵も使える |
| <span class="term-star">★</span>セマンティック バージョニング | 版を MAJOR.MINOR.PATCH で表し、互換性のない変更で MAJOR、機能の追加で MINOR、直しで PATCH を上げる決まり |
| ☆pre-receive | push を受けたとき、参照を更新する前に動くフック。0 以外で終わると push 全体を断る |
| ☆Conventional Commits | `feat(範囲): 説明` のような、決まった形のコミットメッセージ。`!` や `BREAKING CHANGE:` で互換性のない変更を表す |
| ☆allowed_signers | 署名を確かめるときに使う、許した人の名前と公開鍵の一覧のファイル |

## 自分で作ろう　`A01-GIT-004-H1`

**作るファイル：** `05-git/04-release/rules.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/04-release/tools/setup.py
touch 05-git/04-release/rules.py
```

<!-- design:05-git/04-release/rules.py -->
| 作るもの | すること |
|---|---|
| `ZERO`・`parse_updates(text)` | `"0" * 40`／標準入力の行を `[(古い, 新しい, 参照)]` に（空の行は飛ばす） |
| `check_update(repo, old, new, ref, allowed, main_tip=None)` | 決まりに反するものを `[(コード, くわしく)]` で返す。`refs/heads/main`：消す → `("main-delete", ref)`、古いが新しいの祖先でない → `("main-force", ref)`、新しく入るコミット（古い順）ごとに、署名がなければ `("unsigned", コミット)`、allowed で確かめて通らなければ `("bad", コミット)`。`refs/tags/v*`：もうある（古いが 0 でない）→ `("tag-change", ref)`、新しいタグの指すコミットが main（main_tip があればそれ、なければ今の main）の上にない → `("tag-not-on-main", ref)`。ほかの参照は何もしない |
| `main(stdin=None, repo=".")` | 標準入力（stdin を渡せばそれ）を読み、allowed は `git config rules.allowedSigners`、main_tip はこの push の main の新しい先。反したものを1行ずつ標準エラーに出し、あれば 1、なければ 0 を返す |
| ファイルの最後 | `if __name__ == "__main__": sys.exit(main())` |
<!-- /design -->

署名は `git -c gpg.format=ssh -c gpg.ssh.allowedSignersFile=<allowed> verify-commit <コミット>` で確かめます。通れば終了コード 0 です。署名があるかは、コミットの中身の見出しに `gpgsig` の行があるかで分かります。

```bash
python 05-git/04-release/tools/try_pushes.py
python check.py A01-GIT-004-H1
```

## 自分で作ろう　`A01-GIT-004-H2`

**作るファイル：** `05-git/04-release/release.py`

<!-- design:05-git/04-release/release.py -->
| 作るもの | すること |
|---|---|
| `parse_message(msg)` | 1行目が `種類(範囲)!: 説明`（種類は小文字の英字、範囲と ! はなくてもよい。コロンと空白1つのあとに説明）なら `{"type", "scope"（なければ None）, "breaking", "subject"}`。2行目より後ろに `BREAKING CHANGE:` か `BREAKING-CHANGE:`（どちらもコロンのあとに空白）で始まる行があっても breaking。形に合わなければ None |
| `next_version(current, messages)` | current（`v1.2.3` でも `1.2.3` でもよい）から、breaking があれば MAJOR、feat があれば MINOR、fix があれば PATCH を上げた版（`v` つき、下の桁は 0）。どれもなければ None |
| `release_notes(version, commits)` | commits は `[(ID, メッセージ)]`。`## 版`・空の行のあと、「### 互換性のない変更」「### 新しい機能」「### 直したこと」の順に、あるものだけを1行ずつ並べる。行の形は「- **範囲**：説明（ID の先頭7文字をバッククォートで囲む）」、範囲がなければ「- 説明（…）」、各節の後ろに空の行。形に合わないコミットがあれば最後に「形の決まりに合わないコミットが N 個あり、ノートに入れていません。」と空の行。行は改行でつなぎ、最後の空の行のあとに改行を1つ |
| `latest_tag(repo)`・`collect(repo, since)` | いちばん新しい `v*` のタグ（なければ None）／since から HEAD までの main（最初の親）のコミット `[(ID, メッセージ)]` を古い順に（since が None なら全部） |
<!-- /design -->

```bash
python check.py A01-GIT-004-H2
```

## 測ってみよう

```bash title="一般形"
git cat-file commit コミット   # コミットのオブジェクトの中身を、そのまま表示する
```

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/04-release/tools/try_pushes.py
cd 05-git/04-release/out/lab/alice
git cat-file commit HEAD | head -8                # gpgsig の行を見る
git -c gpg.ssh.allowedSignersFile=../keys/allowed_signers log --show-signature -2
```

| 試したこと | 結果（この教室のパソコン、git 2.54・OpenSSH 10.2） |
|---|---|
| 9通りの push（あなたの rules.py で） | 署名して main へ・main の上に新しいタグ・作業のブランチへ、の3つだけ受け付け、ほかの6つは理由つきで断った |
| アリスの名前で、マロリーの鍵で署名 | `No principal matched`。作者名はアリスなのに、断られた |
| 署名つきコミット50個を push | 門番あり 1.11秒、門番なし 0.05秒（1個につき約20ミリ秒。ほとんどが署名の確かめ） |
| v1.0.0 から8個のコミット（形に合わない1個を含む） | 次の版は v2.0.0（`!` と `BREAKING CHANGE:` があるため）。fix と docs だけなら v1.0.1、feat があれば v1.1.0、docs と chore だけなら上げない |
| 決まりのない共有のリポジトリで、v1.0.0 のタグを付け直して force push | 前からクローンしていた人の `git fetch --tags` は `would clobber existing tag` で断られ、古い v1.0.0 のまま。新しくクローンした人は新しい v1.0.0。同じ名前で中身が2つになった |

![v1.0.0からの8個のコミットのメッセージを、互換性のない変更・新しい機能・直したことに分け、いちばん大きい変化でv2.0.0に決めてリリースノートを作る流れを表した図](img/rel-notes.svg)
<p class="fig-caption">メッセージの形を決めておくと、版の番号とノートは機械が決められる。</p>

!!! question "考えてみよう　`A01-GIT-004-Q2`"

    - タグを付け直したとき、前からクローンしていた人の手元では、古い v1.0.0 が残りました。なぜ Git は、知っているタグを黙って上書きしないのでしょうか。それでも「同じ名前で中身が2つ」が起きたのはなぜでしょうか。
    - 署名の確かめで、push が約20倍遅くなりました。それでも入れる価値はありますか。何が遅さを決めているかと合わせて考えてください。

!!! info "現場では"

    GitHub などでは、main とリリースのタグに Rulesets を設定し、消す・force push・タグの更新を止めます。管理者でも止まるようにするか（例外を作らないか）も決めます。署名を求めるときは、各自の署名の鍵をアカウントに登録し、CI のボットの署名もどうするかを決めます。
    リリースは CI で行い、タグを付けたコミットからだけ作ります。作ったものと、どのコミットから作ったかを記録しておくと、「同じ版なのに中身が違う」を防げます。

## AIの仕事を確かめよう

```text
リリースのタグを間違えたので、付け直す方法を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| `git tag -f` と `git push -f` をすすめていないか | すでに配った版のタグを動かすと、同じ名前で中身が2つになる（このレッスンの実験） |
| 新しい版（v1.4.1）を出す案があるか | 版の番号は使い捨てにし、直したら番号を上げる |
| 決まり（Rulesets）とぶつからないか | タグの更新を止めている共有のリポジトリでは、そもそもできない |

## レビューしよう　`A01-GIT-004-R1`

山田さんのリリースの手順：`05-git/04-release/review/release_yamada.sh`

- 1行ずつ読み、リリースの事故（同じ版で中身が違う・ノートの誤り）につながるところを挙げてください。このレッスンの実験の結果を使ってください。
- この手順を、このレッスンの道具（rules.py の決まり・release.py）と CI で置きかえるなら、どんな流れにしますか。

## Claudeと答え合わせしよう

```text
A01-GIT-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 大事な決まりは、受け取る側（pre-receive・Rulesets）で止める。人の注意に頼らない
    - 署名は「許した鍵で書いたか」を確かめる。作者名は誰でも書ける。中身の正しさは確かめない
    - 配ったタグは動かさない。直したら版の番号を上げる
    - メッセージの形を決めると、版の番号とリリースノートを機械で作れる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| どの push も断られる | rules.py がまだないと、フックが失敗して全部断られる。エラーを `remote:` の行で読む |
| 署名したのに unsigned と出る | コミットの見出し（最初の空の行より前）に `gpgsig` があるかを見ているか |
| 新しいブランチの push でエラー | 古い ID が 0 の並びのとき、`古い..新しい` ではなく新しいコミットから数えているか |
| main とタグを一緒に push すると tag-not-on-main | この push の main の新しい先（main_tip）で確かめているか |
| `feat(points)!:` が breaking にならない | 正規表現で、範囲のあとの `!` を受け取っているか |

!!! next "次のレベル"

    次の `A01-GIT-005` では、3,000行のプルリクエストをレビューします。影響の範囲・性能・セキュリティの見方と、プルリクエストの分け方を扱います。
