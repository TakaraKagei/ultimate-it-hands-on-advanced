---
id: A01-DEVOPS-005
title: ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）
level: 上級
area: DevOps
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  openssl: "3.5"
sources:
  - title: "CycloneDX：JSON の仕様（1.6）"
    url: "https://cyclonedx.org/docs/1.6/json/"
  - title: "Package URL：pypi の型"
    url: "https://github.com/package-url/purl-spec/blob/main/types/pypi-definition.json"
  - title: "in-toto：Statement v1"
    url: "https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md"
  - title: "SLSA：Build Provenance（v1.2）"
    url: "https://slsa.dev/spec/v1.2/build-provenance"
  - title: "SLSA：段階（v1.0）"
    url: "https://slsa.dev/spec/v1.0/levels"
  - title: "pip：pip install（--extra-index-url の注意）"
    url: "https://pip.pypa.io/en/stable/cli/pip_install/"
  - title: "pip：Secure installs（ハッシュの確認）"
    url: "https://pip.pypa.io/en/stable/topics/secure-installs/"
  - title: "Sigstore：概要"
    url: "https://docs.sigstore.dev/about/overview/"
  - title: "GitHub：Artifact attestations"
    url: "https://docs.github.com/en/actions/concepts/security/artifact-attestations"
  - title: "RFC 8032：Ed25519"
    url: "https://www.rfc-editor.org/rfc/rfc8032"
---

# ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）

## このページでできるようになること

- 自分の環境に入っている部品の一覧（SBOM）を作り、ライセンスと「誰がその部品を引きこんだか」を調べられる
- 成果物の来歴（どこで・何から作ったか）の署名を自分で確かめ、すりかえを見つけられる
- パッケージの置き場の選び方の危うさ（依存の取り違え・似た名前）を説明し、防げる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/05-supply/app/` | 最初からある。小さなアプリと、ビルドして来歴に署名する `build.py` |
| `10-devops/05-supply/tools/supply_lab.py` | 最初からある。部品を記録し、コンテナの中でビルド・署名して、すりかえの見本を作る |
| `10-devops/05-supply/tools/ed25519.py` | 最初からある。Ed25519 の署名を確かめる（RFC 8032 の手順を Python で書いたもの） |
| `10-devops/05-supply/fixtures/` | 最初からある。部品の記録（`packages.json`）・来歴（`builds.json`）・置き場（`indexes.json`）・ライセンスの決まり |
| `10-devops/05-supply/tools/supply_report.py` | 最初からある。自分の関数で、全部をまとめて調べる |
| `10-devops/05-supply/review/yamada_supply.md` | 最初からある（`A01-DEVOPS-005-R1`で調べる） |
| `10-devops/05-supply/sbom.py` | 自分で作る（`A01-DEVOPS-005-H1`） |
| `10-devops/05-supply/provenance.py` | 自分で作る（`A01-DEVOPS-005-H2`） |

## 案件の場面

!!! case "相談　その部品、どこから来たものですか"

    **北村CTOより：**
    ほかの会社で、ライブラリの置き場から偽物が入り、本番に裏口が仕込まれたと聞きました。こもれびのアプリは、何の部品でできているのか、一覧がありません。リリースの tar.gz も、山田さんの PC で作っています。

    **森社長より：**
    取引先から「使っている部品とライセンスの一覧を出してほしい」と言われました。

## まずイメージをつかもう

!!! analogy "例えると"

    店に届く材料の箱を思い浮かべてください。

    - 材料の一覧（SBOM）：この料理に何が入っているか。アレルギーの問い合わせに答えられる
    - 封と伝票（署名と来歴）：どの工場で、どの材料から作ったか。封が破れていれば受け取らない
    - 届け先の確かめ：似た名前の店からの箱や、頼んでいない店からの箱は、入口で断る

    **例えが合わないところ：** ソフトウェアの部品は、部品がさらに別の部品を使います。一覧は、目に見える材料だけでなく、その中身まで含めます。

![料理人が虫眼鏡で、届いた箱の封と伝票を壁の見本と比べる。材料の図が線でつながり、奥では封の違う箱を持つ人が入口に立つ](img/supply.webp)
<p class="fig-caption">何が入っているか（一覧）と、どこで作ったか（封と伝票）を、受け取る前に確かめる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| ハッシュ（SHA-256） | 中身が 1 バイトでも違えば、まったく違う値になる。中身が同じかを確かめる |
| 公開鍵の署名 | 秘密鍵で署名し、公開鍵で確かめる。署名した後に中身を変えると、確かめに失敗する（10-03） |
| 依存 | 自分のコードが使う部品。部品が使う部品（間接の依存）もある |
| 置き場（インデックス） | PyPI のような、部品を配る場所。社内だけの置き場もある |

### 部品の一覧（SBOM）

SBOM は、ソフトウェアに入っている部品の一覧です。CycloneDX は、その形の 1 つです。

| 項目 | CycloneDX の仕様にあること |
|---|---|
| `bomFormat` | 値は `"CycloneDX"` |
| `specVersion` | 従っている仕様の版 |
| 部品の `bom-ref` | 一覧の中で、その部品をほかの場所から指すための名前 |
| 部品の `purl` | 部品を Package URL で表す |
| 部品の `licenses` | SPDX のライセンスの一覧か、SPDX のライセンスの式 1 つ |

Package URL の pypi の型では、名前は小文字にし、`-`・`_`・`.` の並びを 1 つの `-` にします。例は `pkg:pypi/django@1.11.1` です。

### 来歴（provenance）と署名

| 道具 | 文書にあること |
|---|---|
| in-toto の Statement | `_type` は `https://in-toto.io/Statement/v1`。`subject` に成果物の名前と digest（ハッシュ）。`predicateType` と `predicate` |
| SLSA の来歴 | `predicateType` は `https://slsa.dev/provenance/v1`。`buildDefinition`（buildType・externalParameters など）と `runDetails.builder.id`（信頼するビルドの場所） |
| SLSA の段階（v1.0） | Build L1：来歴がある。L2：ホストされたビルドの場所が、来歴を作って署名する。L3：強く守られたビルドの場所 |
| Sigstore | 鍵を持ち続けず、OIDC の身元に結びついた短い期限の証明書で署名する。署名は、追記だけの記録（Rekor）に残る |
| GitHub の Artifact attestations | 署名された来歴を作る。Sigstore を使う。文書では、それだけで SLSA v1.0 の Build L2 になる |

このレッスンの封筒（`provenance.json`）は、in-toto の署名の封筒にならった形です。署名のしかたは簡単にしてあり、本物の道具とは互換性がありません。

### 置き場の選び方の危うさ

pip の文書では、`--extra-index-url` で置き場を足すと、探す場所に優先はありません。版がいちばん合うもの（いちばん新しいもの）が選ばれます。社内の部品と同じ名前の部品を公開の置き場に出されると、そちらを選ぶことがあります。文書では、これを「依存の取り違え（dependency confusion）」と呼んでいます。

`--require-hashes` を付けるか、要件に `--hash=sha256:…` を書くと、ハッシュの確認が必須になります。

!!! question "考えてみよう　`A01-DEVOPS-005-Q1`"

    - 来歴の署名が正しくても、成果物のハッシュを確かめないと何が起きますか。`swapped_artifact` の結果を使って説明してください。
    - 来歴を書きかえて、ハッシュを偽の成果物に合わせた `edited_statement` は、なぜ見つかりますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>SBOM | ソフトウェアに入っている部品の一覧 |
| <span class="term-star">★</span>来歴（provenance） | 成果物を、どこで・何から・どう作ったかの記録 |
| <span class="term-star">★</span>依存の取り違え | 社内の部品と同じ名前の部品を公開の置き場に出し、入れさせる攻撃 |
| ☆purl | 部品を表す URL の形（例：`pkg:pypi/django@1.11.1`） |
| ☆SLSA | ビルドの守りの段階を決めた枠組み |

## 自分で作ろう　`A01-DEVOPS-005-H1`

**作るファイル：** `10-devops/05-supply/sbom.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/05-supply/sbom.py -->
| 作るもの | すること |
|---|---|
| `norm(name)`・`purl(name, version)` | 名前を正規化し、`pkg:pypi/名前@版` にする |
| `license_of(pkg, policy)` | License-Expression → License の欄が知っている ID → 分類（`classifier_map`）→ `"UNKNOWN"` の順で、SPDX の ID か式 |
| `requires(pkg, installed)` | 依存の名前。extra の条件付きと、入っていないものは除く |
| `sbom(packages, policy)` | CycloneDX にならった dict。components（bom-ref は purl）と dependencies |
| `verdict(expr, policy)` | allow・review・deny。AND は全部、OR はどれか |
| `who_pulls(bom, target)` | その部品を、直接か間接に使っている部品 |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-005-H1
```

## 自分で作ろう　`A01-DEVOPS-005-H2`

**作るファイル：** `10-devops/05-supply/provenance.py`

<!-- design:10-devops/05-supply/provenance.py -->
| 作るもの | すること |
|---|---|
| `check(artifact, envelope, trusted_keys, expected)` | 問題の一覧。署名 → 形 → ハッシュ → ビルドした側 → リポジトリの順。署名が合わなければ、そこで止める。署名は `tools/ed25519.py` の `verify` で確かめる |
| `vkey(v)`・`resolve(indexes, name, mode, pins)` | 置き場を選ぶ。`best` はすべての置き場で、いちばん新しい版。`pinned` は決めた置き場だけ |
| `distance(a, b)` | 編集距離（追加・削除・置きかえ・隣どうしの入れかえ） |
| `lookalikes(names, popular, max_d)` | 有名な名前に似ている名前 |
<!-- /design -->

```bash
python check.py A01-DEVOPS-005-H2
```

## 測ってみよう

```bash
python 10-devops/05-supply/tools/supply_lab.py      # 測り直したいとき（Docker が要る。結果は fixtures にある）
python 10-devops/05-supply/tools/supply_report.py
```

`supply_lab.py` は、手元の Python の仮想環境に入っている部品を記録します。次に、ネットワークのないコンテナで、アプリをビルドして Ed25519 で来歴に署名します。

![ソースから使う人までの流れと、それぞれの場所ですりかえる方法、それを確かめる手段の図](img/supply-chain.svg)
<p class="fig-caption">すりかえは、ソース・依存・ビルド・置き場のどこでも起きる。それぞれ、確かめる手段が違う。</p>

![教材の仮想環境の31部品の依存のグラフ。matplotlib・mypy・pytest・zensicalは多くの部品を使う。ライセンスを人が確かめる部品は4つ](img/supply-graph.svg)
<p class="fig-caption">自分で入れたのは数個でも、部品は 31 個ある。黄色の部品は、自分が直接入れたものではない。</p>

| 調べたこと | 結果 |
|---|---|
| 部品 | 31 個。依存の記録があるのは 9 個。ライセンスは allow 27・review 4（BSD の条項が分からない 3 つと、MIT-CMU） |
| 同じ中身から 2 回ビルド | 同じ成果物になった（時刻や持ち主をそろえて tar にしたため） |
| 置き場の選び方 | `komorebi-utils` は、公開の置き場の 99.0.0 が選ばれる。置き場を決めれば、社内の 1.4.0 |
| 似た名前 | `fastjson-lyte`（`fastjson-lite` に似ている）と `tinyhtp`（`tinyhttp`） |

![5つの成果物を来歴で確かめた結果。手元のPCの鍵と書きかえた来歴は署名で、フォークはビルドした側とリポジトリで、入れかえた成果物はハッシュで断る](img/supply-check.svg)
<p class="fig-caption">確かめる項目ごとに、防げるすりかえが違う。どれか 1 つでは足りない。</p>

!!! question "考えてみよう　`A01-DEVOPS-005-Q2`"

    - `fork` の来歴は、信頼する鍵で正しく署名されていました。それでも断るのはなぜですか。署名だけを確かめる仕組みの弱点を説明してください。
    - `komorebi-utils` を社内の置き場から確実に入れるには、どうしますか。版の固定とハッシュは、どちらの攻撃に効きますか。

!!! info "現場では"

    SBOM はビルドのたびに CI で作り、成果物と一緒に置きます。脆弱性が見つかったとき、どの製品にその部品が入っているかをすぐに調べられます。
    リリースは CI で作り、来歴に署名します。使う側（デプロイの前など）で、署名・ハッシュ・ビルドした場所・リポジトリを確かめます。

## AIの仕事を確かめよう

```text
requirements.txt に、JSON を速く読むライブラリを足してください。
```

| 確かめること | どう確かめるか |
|---|---|
| その名前の部品は本当にあるか | 存在しない名前や、有名な名前に似た名前を出すことがある（`lookalikes`） |
| 版とハッシュは固定したか | 名前だけだと、いつも最新が入る |
| ライセンスは決まりに合うか | `license_of` と `verdict` で調べる。分類だけでは条項が分からないこともある |
| 何を引きこむか | SBOM を作り直し、`who_pulls` で、増えた部品を確かめる |

## レビューしよう　`A01-DEVOPS-005-R1`

山田さんの案：`10-devops/05-supply/review/yamada_supply.md`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、実験の結果と自分の関数の結果を使います。
- 直した進め方（置き場・版とハッシュ・ライセンス・ビルドの場所・確かめる順番・SBOM）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 自分が入れた部品は数個でも、中身の部品はずっと多い。一覧（SBOM）を機械で作る
    - 署名は「誰が」を確かめ、ハッシュは「同じ中身か」を確かめる。どちらも要る
    - 来歴では、ビルドした場所とリポジトリも確かめる。正しい鍵でも、違う場所から作られることがある
    - 置き場は優先されない。社内の部品の置き場を決め、版とハッシュを固定する
    - AI が提案した部品の名前・版・ライセンスも、自分の関数で確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `purl` の名前が合わない | 小文字にしたか。`_` や `.` の並びを 1 つの `-` にしたか |
| 依存が多すぎる | `extra ==` の条件付きの依存を除いたか |
| `check` で、書きかえた来歴の問題が digest になる | 署名を先に確かめ、合わなければそこで止めているか |
| 版の比べ方がおかしい | 文字列で比べると、`1.10.0` が `1.9.9` より小さくなる |

!!! next "次のレベル"

    次のレッスンでは、「本番は承認が必要」「タグを付ける」のような決まりを、コードで書いて CI で自動的に確かめます（ポリシーをコードで）。
