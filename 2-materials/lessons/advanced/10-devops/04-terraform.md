---
id: A01-DEVOPS-004
title: Terraformを育てる（モジュール・引っ越し・CI での計画）
level: 上級
area: DevOps
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  terraform: "1.17"
  python: "3.14"
sources:
  - title: "Terraform：リファクタリング（moved ブロック）"
    url: "https://developer.hashicorp.com/terraform/language/modules/develop/refactoring"
  - title: "Terraform：import"
    url: "https://developer.hashicorp.com/terraform/language/import"
  - title: "Terraform：JSON の出力の形"
    url: "https://developer.hashicorp.com/terraform/internals/json-format"
  - title: "Terraform：terraform plan"
    url: "https://developer.hashicorp.com/terraform/cli/commands/plan"
  - title: "Terraform：S3 バックエンド"
    url: "https://developer.hashicorp.com/terraform/language/backend/s3"
  - title: "Terraform：lifecycle"
    url: "https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle"
  - title: "Terraform：terraform_data"
    url: "https://developer.hashicorp.com/terraform/language/resources/terraform-data"
---

# Terraformを育てる（モジュール・引っ越し・CI での計画）

## このページでできるようになること

- 環境ごとにコピーした設定を比べ、何を変数にし、どの値が決まりに合わないかを見つけられる
- `moved` ブロックで、資源を消さずにモジュールへ引っ越せる
- `terraform plan` の JSON を読み、CI で「そのまま・人が見る・止める」を自動で決められる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/04-terraform/before/envs/` | 最初からある。山田さんがコピーで作った dev・stg・prod の設定 |
| `10-devops/04-terraform/after/` | 最初からある。モジュール（`modules/service`）と、呼ぶだけの環境（`moved` ブロック付き） |
| `10-devops/04-terraform/tools/tf_lab.py` | 最初からある。本物の terraform で apply・plan して、計画を記録する |
| `10-devops/04-terraform/fixtures/plans.json`・`rules.json`・`fixes.json` | 最初からある。記録した計画・こもれびの決まり・直したい値 |
| `10-devops/04-terraform/tools/tf_report.py` | 最初からある。自分の比べ方と判定で、計画を調べる |
| `10-devops/04-terraform/review/yamada_tf.md` | 最初からある（`A01-DEVOPS-004-R1`で調べる） |
| `10-devops/04-terraform/drift.py` | 自分で作る（`A01-DEVOPS-004-H1`） |
| `10-devops/04-terraform/review.py` | 自分で作る（`A01-DEVOPS-004-H2`） |

## 案件の場面

!!! case "相談　環境ごとにコピーした設定"

    **北村CTOより：**
    Terraform のフォルダが dev・stg・prod の 3 つあり、どれも dev をコピーして作ったものです。本番のバックアップが 1 日しかないことに、昨日気づきました。どこが違って、どこがコピーのままなのか、誰も分かりません。

    **森社長より：**
    整理するときに、本番の DB が消えたりしないようにしてください。

## まずイメージをつかもう

!!! analogy "例えると"

    同じ形の店を 3 つ建てるのに、設計図を手で写すと、写すたびに少しずつずれます。

    - 設計図は 1 枚（モジュール）にして、店ごとの違い（色・広さ）は札（tfvars）に書く
    - 家具を新しい箱に移すときは「この家具は、あの箱に引っ越した」と伝える（`moved`）。伝えないと、古い家具を捨てて新しく買う計画になる
    - 工事の前に、何をするかの一覧（plan）を読み、壊す作業があれば止める

    **例えが合わないところ：** Terraform は、名前（住所）で資源を覚えています。名前が変わっただけでも、伝えなければ「別の物」と考えます。

![壁の3枚の少しずつ違う設計図を見比べて困る作業員。右には1つの設計図と色の札があり、色だけ違う同じ形の店が3つ並ぶ。台車が家具を運ぶ](img/terraform.webp)
<p class="fig-caption">設計図は 1 枚、違いは札に。引っ越しは伝えてから。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 宣言と状態 | 設定（あるべき姿）と、状態ファイル（今あるもの）を比べて、差を計画にする（中級・クラウド特化） |
| plan と apply | plan で計画を作り、読んでから apply で実行する |
| 住所（アドレス） | `terraform_data.web[1]` や `module.service.terraform_data.db` のような、資源の名前 |
| このレッスンの資源 | `terraform_data` は、プロバイダーを入れなくても使える組みこみの資源。本物の資源のかわりに、値だけを持たせる |

### 引っ越し（moved）と取りこみ（import）

Terraform の文書では、資源の住所を変えると、ふつうは今ある資源を消して、新しい住所に作り直します。`moved` ブロックを書くと、消さずに住所だけを変えられます。

```hcl
moved {
  from = terraform_data.db
  to   = module.service.terraform_data.db
}
```

`import` ブロックは、Terraform の外で作った資源を、ID を指定して管理に取りこみます。`terraform plan` の `-generate-config-out` で、取りこむ資源の設定を書き出せます（文書では「試験的」の印つき）。

### 計画を機械で読む

| 道具 | Terraform の文書にあること |
|---|---|
| `terraform show -json <ファイル>` | 計画や状態を JSON にする |
| `resource_changes[].change.actions` | `["no-op"]`・`["create"]`・`["read"]`・`["update"]`・`["delete", "create"]`・`["create", "delete"]`・`["delete"]` のどれか。作り直しは 2 つの順番がある |
| `previous_address` | 住所が変わったとき（`moved` など）だけ入る |
| `action_reason` | なぜその動きになったかの補足。`replace_because_cannot_update` など |
| `plan -detailed-exitcode` | 0 は差なし、1 はエラー、2 は差あり |

### 状態と守り

- 状態ファイルには、資源の ID や値が入る。Git に入れず、共有の置き場（バックエンド）に置く。S3 のバックエンドでは `use_lockfile = true` で、S3 だけでロックできる。DynamoDB でのロックは「非推奨」で、将来の版で外される
- `lifecycle` の `prevent_destroy` を付けると、その資源を消す計画は拒否される。ただし、設定からその資源のブロックを消すと守れない

!!! question "考えてみよう　`A01-DEVOPS-004-Q1`"

    - `compare` の結果で、`db.backup_days` と `logs.retention_days` は「全部同じ」でした。値が同じなのに、なぜ問題なのですか。
    - モジュールにする PR と、値を直す PR を分けるのはなぜですか。`moved` だけの計画と、値も直した計画を比べて説明してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>モジュール | 何度も使う資源のまとまり。値を変数で受け取る |
| <span class="term-star">★</span>moved ブロック | 資源の住所が変わったことを Terraform に伝え、作り直しを避ける書き方 |
| <span class="term-star">★</span>状態ファイル（tfstate） | Terraform が管理している資源の記録 |
| ☆import ブロック | 外で作った資源を、Terraform の管理に取りこむ書き方 |
| ☆ドリフト | 設定と実際（または環境どうし）が、知らないうちにずれること |

## 自分で作ろう　`A01-DEVOPS-004-H1`

**作るファイル：** `10-devops/04-terraform/drift.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/04-terraform/drift.py -->
| 作るもの | すること |
|---|---|
| `flatten(obj, prefix)` | 入れ子の dict を `{"a.b.c": 値}` に |
| `short(address)` | 住所から、モジュールの部分と `terraform_data.` を除く |
| `env_values(plan, env, field="before")` | 計画の before（か after）の値を `{"web[1].size": 値}` に。文字列の中の環境の名前は `{env}` に |
| `compare(envs)` | 全部同じ（same）・違う（differ）・一部の環境だけ（missing） |
| `violations(envs, rules)` | 決まりに合わないもの `[(環境, キー, 理由)]`。`min` は「より小さい」、`required` は「ない資源がある」。資源の名前 `*` は全部 |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-004-H1
```

## 自分で作ろう　`A01-DEVOPS-004-H2`

**作るファイル：** `10-devops/04-terraform/review.py`

<!-- design:10-devops/04-terraform/review.py -->
| 作るもの | すること |
|---|---|
| `kind(rc)` | 1つの変更の種類。`delete` と `create` の組は replace。`no-op` で `previous_address` があれば move |
| `summary(plan)` | 種類ごとの数（create・update・replace・delete・move・no-op・read。0 も含む） |
| `flatten(obj)`・`changed_fields(rc)` | update・replace で値が変わったキー |
| `risky(plan, env, protected)` | 守るべき資源（db）の delete・replace と、prod での delete・replace |
| `gate(plan, env)` | block（危ない）・review（作る・変える）・auto（引っ越しと変えないだけ） |
| `exit_meaning(code)` | `-detailed-exitcode` の意味 |
<!-- /design -->

```bash
python check.py A01-DEVOPS-004-H2
```

## 測ってみよう

```bash
python 10-devops/04-terraform/tools/tf_lab.py      # 測り直したいとき（terraform が要る。計画は fixtures にある）
python 10-devops/04-terraform/tools/tf_report.py
```

`tf_lab.py` は、コピーした設定を 3 つの環境で apply し、その状態のまま、モジュールの設定に切りかえて plan します。

![コピーした3つのフォルダを、1つのモジュールと環境ごとの値に分ける図](img/tf-structure.svg)
<p class="fig-caption">直す場所を 1 つにし、環境の違いを tfvars に並べる。</p>

![3つの環境の値の比較。cidrとサイズは違い、バックアップ1日とログ7日は全部同じでprodの決まりに合わない。ownerのタグはprodだけ](img/tf-values.svg)
<p class="fig-caption">「全部同じ」の中に、コピーのまま残った dev の値が隠れている。</p>

| 計画 | 結果（terraform 1.17） |
|---|---|
| moved なし | prod で 7 個を消して、7 個を作る（DB も作り直し） |
| moved あり | 全部「引っ越し」だけ。終了コードは 2（差あり）。apply したあとの plan は 0（差なし） |
| moved あり＋値を直す | prod は 2 個を変える（バックアップ・ログの日数）。stg は DB の大きさを変えるので作り直し（`replace_because_cannot_update`） |

![計画の中身の比較。movedなしは全部消して作る。movedありは引っ越しだけ。値を直すとstgのDBが作り直しになる](img/tf-plans.svg)
<p class="fig-caption">同じ「整理」でも、moved の有無で、DB が消える計画にも、何も壊さない計画にもなる。</p>

!!! question "考えてみよう　`A01-DEVOPS-004-Q2`"

    - 山田さんの CI は「`plan` の終了コードが 0 でなければ失敗」です。`-detailed-exitcode` を付けると、moved だけの計画は何になりますか。CI はどう判定すべきですか。
    - stg の DB の作り直しは、`gate` で block になりました。本当に大きさを変えたいとき、どんな手順で進めますか。

!!! info "現場では"

    同じ形の環境はモジュールにまとめ、違いは変数の値として並べます。整理（住所の変更）と、値の変更は、別の PR にします。
    CI では、PR ごとに plan を作って JSON で読み、消す・作り直す資源があれば止めて、人が理由を確かめます。状態ファイルは共有の置き場に置き、ロックを使います。

## AIの仕事を確かめよう

```text
環境ごとにコピーした Terraform の設定を、モジュールにまとめてください。
（before/envs の 3 つのファイルを貼る）
```

| 確かめること | どう確かめるか |
|---|---|
| `moved` ブロックがあるか | ないと、すべての資源が作り直しの計画になる |
| 値の変更を混ぜていないか | 「ついでに」バックアップや大きさを変えていないか |
| 計画を見たか | plan の JSON を自分の `summary` と `gate` で読み、move だけかを確かめる |
| コピーの値を、そのまま変数の既定にしていないか | prod のバックアップ 1 日のような値を、既定にしていないか（`violations`） |

## レビューしよう　`A01-DEVOPS-004-R1`

山田さんの案：`10-devops/04-terraform/review/yamada_tf.md`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、実験の計画と自分の関数の結果を使います。
- 直した進め方（モジュールの作り方・PR の分け方・CI の判定・状態の置き場・守り）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - コピーした設定は、違う値と、違うべきなのに同じ値（コピーのまま）の両方を探す
    - 住所を変えるときは `moved` で伝える。伝えないと、消して作り直す計画になる
    - 整理と値の変更は分ける。計画が「引っ越しだけ」かを確かめられる
    - CI は plan の JSON を読み、消す・作り直すがあれば止める。終了コード 2 は「差あり」で、失敗ではない
    - AI の設定も、plan で何が起きるかを見て確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `compare` で、名前が全部「違う」になる | 文字列の中の環境の名前を `{env}` に置きかえているか |
| replace を数えられない | `["delete","create"]` と `["create","delete"]` の両方がある |
| move が no-op として数えられる | `previous_address` があるかで分ける |
| `tf_lab.py` で terraform が見つからない | terraform を入れていない場合は、fixtures の記録だけで進められる |

!!! next "次のレベル"

    次のレッスンでは、使っているライブラリやイメージが乗っ取られたときに備え、ソフトウェアのサプライチェーン（SBOM・署名・来歴）を守ります。
