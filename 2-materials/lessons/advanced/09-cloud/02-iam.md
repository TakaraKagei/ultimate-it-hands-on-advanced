---
id: A01-CLOUD-002
title: IAMの判定を作る（Condition・リソースポリシー・SCP）
level: 上級
area: クラウド
required: true
time_min: 180
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  aws-cli: "2（任意。シミュレーターを自分で実行するとき）"
sources:
  - title: "IAM ユーザーガイド：ポリシーの評価の論理"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html"
  - title: "IAM ユーザーガイド：アカウント内の許可と拒否の決め方"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic_policy-eval-denyallow.html"
  - title: "IAM ユーザーガイド：アカウントをまたぐ評価"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic-cross-account.html"
  - title: "IAM ユーザーガイド：条件の演算子"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html"
  - title: "IAM ユーザーガイド：複数のキーや値がある条件"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-logic-multiple-context-keys-or-values.html"
  - title: "IAM ユーザーガイド：方針の変数"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_variables.html"
  - title: "Organizations ユーザーガイド：SCP の評価"
    url: "https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html"
  - title: "AWS CLI：simulate-custom-policy"
    url: "https://docs.aws.amazon.com/cli/latest/reference/iam/simulate-custom-policy.html"
---

# IAMの判定を作る（Condition・リソースポリシー・SCP）

## このページでできるようになること

- 条件（Condition）の演算子を、キーが「ない」ときの結果まで含めて判定できる
- ID ベースの方針・リソースポリシー・権限の境界・SCP を合わせた判定を自分で作り、「なぜ拒否された？」に答えられる
- 自分の判定器を、AWS の公式のポリシーシミュレーターの結果（49通り）と比べて確かめられる
- 権限の広さ（何を許してしまうか）と、外のアカウントへの許可を、数えて見つけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `09-cloud/02-iam/fixtures/cases.json` | 最初からある。要求とポリシーの組み合わせ 49 通り |
| `09-cloud/02-iam/fixtures/aws_sim.json` | 最初からある。49 通りを AWS のシミュレーターで判定した記録 |
| `09-cloud/02-iam/fixtures/actions.txt`・`yamada_policies.json` | 最初からある。操作の見本と、山田さんの案 |
| `09-cloud/02-iam/tools/iam_lab.py` | 最初からある。自分の判定器を記録と比べ、権限の広さを数える |
| `09-cloud/02-iam/tools/aws_sim.py` | 最初からある（任意）。AWS CLI があれば、シミュレーターを自分で実行する |
| `09-cloud/02-iam/review/yamada_iam.md` | 最初からある（`A01-CLOUD-002-R1`で調べる） |
| `09-cloud/02-iam/iam_match.py` | 自分で作る（`A01-CLOUD-002-H1`） |
| `09-cloud/02-iam/iam_eval.py` | 自分で作る（`A01-CLOUD-002-H2`） |

## 案件の場面

!!! case "相談　消せないはずのファイルが消えた"

    **山田さんより：**
    MFA なしでは注文の控えを消せないように、Deny を書きました。でも、MFA なしで消せてしまいました。AWS のバグですか？

    **北村CTOより：**
    AWS は、書いたとおりに判定しています。判定の順番と、条件のキーが「ない」ときの決まりを、自分で判定器を作って確かめましょう。答え合わせには、AWS の公式のシミュレーターを使います。

## まずイメージをつかもう

!!! analogy "例えると"

    倉庫までの廊下に、門がいくつも並んでいます。

    - 最初の門の係は、赤い札を持っています。どこかの規則に「通すな」と書いてあれば、ほかの門で何を見せても止められる（明示的な拒否）
    - ほかの門は、ふだん閉まっています。それぞれの門で、正しいカードを見せたときだけ開く（どこにも許可がなければ、暗黙の拒否）
    - 会社全体の門（SCP）は、通ってよい範囲を決めるだけで、カードそのものにはならない

    **例えが合わないところ：** 本物の判定では、門の順番が結果を変えることはありません。拒否が1つでもあれば拒否、という決まりがあるだけです。この例えの順番は、確かめる順番です。

![4つの門が並び、それぞれの門で係が色の違うカードを確かめている。最初の門の係は、誰でも止められる赤い札を持つ。最後の門の奥には、瓶の並ぶ棚がある](img/iam.webp)
<p class="fig-caption">赤い札（明示的な拒否）は、どの門の許可よりも強い。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 主体・操作・対象 | 誰が（ユーザー・ロール）、何を（`s3:GetObject`）、どれに（ARN）。ポリシーの文（Statement）は、この3つと条件（Condition）に当てはまるかで決まる |
| 暗黙の拒否と明示的な拒否 | 何も許していなければ拒否（暗黙）。Deny に当てはまれば、どこに Allow があっても拒否（明示的） |
| ID ベースとリソースベース | ID ベースはユーザーやロールに付ける。リソースベース（バケットのポリシーなど）は対象に付け、Principal で相手を書く |
| ロールと一時的な認証情報 | ロールを引き受けると、期限つきの認証情報がもらえる。アプリには長く使うキーではなく、ロールを使う |
| ワイルドカード | `*` は何文字でも、`?` は1文字。操作の名前は大文字小文字を区別しない |

### 判定の順番

![IAMの判定の順番。明示的な拒否、SCPの全部の段、名指しのリソースポリシー、IDベースの方針、権限の境界、別のアカウントのリソースポリシーの順に確かめる](img/iam-flow.svg)
<p class="fig-caption">拒否は1つで決まる。許可は、関係する全部の関所で要る。</p>

AWS の文書では、次の決まりを説明しています。

- 何も書かれていなければ拒否。明示的な Deny は Allow より強い
- SCP は、組織のルートからアカウントまでの全部の段に Allow が要る。SCP は範囲を限るだけで、権限を与えない
- 同じアカウントでは、ID ベースの方針とリソースポリシーの許可は合わせて数える（和）。リソースポリシーがユーザーの ARN を名指しで許していれば、ID の方針も境界もなくて許可になる
- 権限の境界があれば、ID の方針と境界の重なりだけが残る
- 別のアカウントからの要求は、相手のアカウントの ID の方針と、こちらのリソースポリシーの両方が許可しなければならない

リソースポリシーでロールの ARN を名指ししたときは、そのロールのセッションを名指ししたときとは境界の効き方が変わる、という細かい違いもあります。このレッスンの判定器は、ユーザーの ARN を名指しする場合だけを扱います。リソースコントロールポリシー（RCP）やセッションポリシーも、同じ「全部の関所で Allow が要る」の考え方です。

### 条件のキーが「ない」とき

![条件のキーがないときの結果の表。肯定の演算子・ForAnyValueは偽、否定の演算子・IfExists・ForAllValues・Nullは真](img/iam-missing.svg)
<p class="fig-caption">山田さんの Deny が効かなかったのは、MFA のキーがない要求で、Bool の条件が偽になったから。</p>

- 1つの条件に演算子やキーが複数あれば AND。1つのキーに値が複数あれば OR（否定の演算子では NOR：どれにも当たらないときだけ真）
- 方針の変数（`${aws:username}`・`${aws:PrincipalTag/team}`）は、Resource と文字列の条件で使える。値がなければ一致しない

!!! question "考えてみよう　`A01-CLOUD-002-Q1`"

    - 山田さんの「MFA なしでは消せない」Deny が効かなかった理由を、`c07`〜`c10` の判定を使って説明してください。どう書きかえれば効きますか。
    - `"Effect": "Allow", "NotAction": "iam:*"` を「IAM 以外は全部」と読むのは正しいですか。これを付けたロールが乗っ取られたら、何をされますか（`c14`・`c15` と、自分の `allowed_actions` の結果を使って）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>明示的な拒否 | 当てはまる Deny があること。どこに Allow があっても拒否になる |
| <span class="term-star">★</span>リソースベースのポリシー | 対象（バケットなど）に付けるポリシー。Principal で、許す相手を書く |
| <span class="term-star">★</span>SCP（サービスコントロールポリシー） | 組織のアカウントで使える範囲の上限。権限を与えるものではない |
| ☆権限の境界 | ユーザーやロールの権限の上限。ID の方針との重なりだけが残る |
| ☆条件キー | 要求についての情報（接続元の IP・MFA・タグ・時刻など）。Condition で比べる |
| ☆ポリシーシミュレーター | ポリシーを、本当には操作せずに判定する AWS の道具 |

## 自分で作ろう　`A01-CLOUD-002-H1`

**作るファイル：** `09-cloud/02-iam/iam_match.py`（作業フォルダ`1-workspace`の中）

1つの文が、要求に当てはまるかを判定します。要求は `{"action", "resource", "context"}` で、context は条件キーの辞書です。

<!-- design:09-cloud/02-iam/iam_match.py -->
| 作るもの | すること |
|---|---|
| `like(pattern, value, ignore_case=False)` | `*` は何文字でも、`?` は1文字。ほかの文字はそのまま比べる |
| `substitute(text, ctx)` | `${キー}` を ctx の値に置きかえる。値がないキーがあれば `None` |
| `cond(op, key, values, ctx)` | 1つの演算子・1つのキー。String・Numeric・Date・Bool・IpAddress・Arn の各演算子と Null。後ろの `IfExists`、前の `ForAllValues:`・`ForAnyValue:`。キーがないときの結果は上の図のとおり。値どうしは OR、否定は NOR |
| `conditions(block, ctx)` | Condition の全部を AND で |
| `statement_applies(stmt, req)` | Action（大文字小文字を区別しない）か NotAction、Resource か NotResource（変数を置きかえる）、Condition がすべて当てはまるか。Principal は見ない |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-CLOUD-002-H1
```

チェックの最後では、ID ベースの方針だけの 37 通りを、AWS のシミュレーターの記録と比べます。

## 自分で作ろう　`A01-CLOUD-002-H2`

**作るファイル：** `09-cloud/02-iam/iam_eval.py`

要求には、主体の ARN（`principal`）・主体のアカウント（`principal_account`）・対象のアカウント（`resource_account`）も入ります。

<!-- design:09-cloud/02-iam/iam_eval.py -->
| 作るもの | すること |
|---|---|
| `principal_kind(element, req)` | リソースポリシーの Principal が要求した人に当てはまるか。`"named"`（ARN で名指し・`"*"`）・`"account"`（アカウントの番号か `:root`）・`None` |
| `matches(policy, req, resource_policy=False)` | 当てはまる文の `[(Effect, Sid, Principal の種類)]` |
| `evaluate(req, policies)` | 上の図の順で判定し `{"decision", "by", "sids"}` を返す。decision は `allowed`・`explicitDeny`・`implicitDeny`（シミュレーターと同じ言葉）。by は決め手になった種類（`scp`・`resource`・`identity`・`boundary`）。明示的な拒否が複数の種類にあれば、scp・resource・identity・boundary の順で先のもの |
| `allowed_actions(req, policies, items)` | `[(操作, ARN)]` のうち、許可される操作の名前 |
| `external_access(policy, account)` | リソースポリシーの Allow のうち、ほかのアカウントか `"*"` に許しているもの `[(Sid, 相手, 条件があるか)]` |
<!-- /design -->

```bash
python check.py A01-CLOUD-002-H2
```

## 測ってみよう

```bash
python 09-cloud/02-iam/tools/iam_lab.py
```

49 通りの記録は、AWS CLI の `aws iam simulate-custom-policy` で作りました。シミュレーターは本当の操作をせず、判定だけをします。アカウントの番号は架空のもの（`111122223333` など）です。IAM は追加料金なしで提供されています。AWS CLI と認証情報がある人は、`tools/aws_sim.py` で同じ 49 通りを自分で判定できます（任意）。

| 測ったこと | 結果 |
|---|---|
| 自分の判定器と AWS のシミュレーター | 49 / 49 通りで一致 |
| MFA のキーなしで消す：Allow 側の Bool `true`（`c07`） | 暗黙の拒否 |
| MFA のキーなしで消す：Deny 側の Bool `false`（`c09`） | **許可**（Deny が効かない） |
| MFA のキーなしで消す：Deny 側の BoolIfExists `false`（`c08`） | 明示的な拒否 |
| チームのタグなし・Deny 側の StringNotEquals（`c19`） | 明示的な拒否（否定はキーなしで真） |
| ForAllValues・タグのキーが1つもない（`c22`） | **許可** |
| 1つの文に GetObject・ListBucket とバケット・オブジェクトの ARN を並べた（`c04`） | バケットの ARN への GetObject も許可（全部の組み合わせ） |
| 別のアカウント：こちらのバケットは許可・相手の方針がない（`c41`） | 暗黙の拒否（両方が要る） |
| 境界は読むだけ・リソースポリシーがユーザーを名指しで Put を許可（`c45`） | 許可 |
| SCP の途中の段に Allow がない（`c48`） | 暗黙の拒否 |
| 山田さんのロール（NotAction iam:*）の広さ | 見本の 30 操作のうち 26 操作 |
| 直したロール（使う操作だけ）の広さ | 30 操作のうち 5 操作 |
| 山田さんのバケットの、外への許可 | ForCdn（`*`・条件なし）・Partner（`*`・条件あり）・Backup（別のアカウント・条件なし） |

![見本の30操作のうち、山田さんの案は26操作を許し、直した案は5操作だけを許す。山田さんの案は、記録を止める操作や消す操作も許している](img/iam-radius.svg)
<p class="fig-caption">「IAM 以外は全部」は、記録を止める・鍵を消す・組織から抜けるまで許す。</p>

!!! question "考えてみよう　`A01-CLOUD-002-Q2`"

    - `c41`（別のアカウント・相手の方針がない）は拒否で、`c38`（同じアカウント・リソースポリシーが名指し）は許可です。この違いは、なぜこう決められていると思いますか。取引先にバケットを読ませるとき、こちらと相手は、それぞれ何をしますか。
    - `external_access` は、`Partner`（Principal が `*`・条件あり）も見つけます。これは問題ですか。条件があっても「外への許可」として人が確かめるべき理由は何ですか。

!!! info "現場では"

    「なぜ拒否された？」の調べ方は、この判定の順番そのものです。CloudTrail の記録で、どの操作がどの主体で拒否されたかを見て、Deny がないか → SCP → リソースポリシー → ID の方針 → 境界、の順に当たります。AWS のエラーの文に、どの種類のポリシーで拒否されたかが書かれることもあります。
    権限の見直しでは、IAM Access Analyzer のような道具で、外のアカウントや誰にでも許しているリソースを探します。それぞれの道具が何を見ているかは、このレッスンの `external_access` と同じ考え方です。シミュレーターの結果も、本番の環境と違うことがあると AWS の文書に書かれています。大事な変更は、実際の要求でも確かめます。

## AIの仕事を確かめよう

```text
注文の控えを、MFA なしでは消せないようにする S3 のバケットポリシーを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| Deny の条件が、キーのない要求でも効くか | `BoolIfExists` か、`Null` との組み合わせになっているか。自分の `evaluate` に、MFA のキーがない要求を入れる |
| Allow を広げていないか | `"Action": "s3:*"` や `NotAction` で、必要のない操作まで許していないか（`allowed_actions`） |
| Principal が広すぎないか | `"*"` を条件なしで使っていないか（`external_access`） |
| 本当に動くかを、何で確かめたか | 文書の決まりと、シミュレーターか自分の判定器で確かめたか。AI の「これで大丈夫です」をそのまま信じない |

## レビューしよう　`A01-CLOUD-002-R1`

山田さんの案：`09-cloud/02-iam/review/yamada_iam.md`（ポリシーは `fixtures/yamada_policies.json`）

- それぞれの文の問題と、それで起きることを、自分の `evaluate`・`allowed_actions`・`external_access` の結果を使って書いてください。
- 直したポリシー（ロールとバケット）を書き、`evaluate` で、必要な操作が通り、危ない操作が通らないことを示してください。

## Claudeと答え合わせしよう

```text
A01-CLOUD-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 拒否は1つで決まり、許可は関係する全部の関所（SCP・ID の方針・境界・別のアカウントならリソースポリシー）で要る
    - 条件のキーがないとき、肯定の演算子は偽、否定の演算子と IfExists は真。Deny の条件は、キーがない要求でも効くように書く
    - NotAction と Allow の組み合わせは、書いていない全部を許す。「何を許してしまうか」を数えて確かめる
    - リソースポリシーの Principal が `*` なら、条件があっても人が確かめる
    - AI の書いたポリシーも、文書の決まりとシミュレーター（か自分の判定器）で確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `c09` が明示的な拒否になる | キーがないとき、肯定の演算子（Bool）は偽。Deny は効かない |
| `c19` が許可になる | 否定の演算子は、キーがないと真 |
| `c22` が拒否になる | ForAllValues は、キーがないと真 |
| `c03` が拒否になる | 操作の名前は、大文字小文字を区別しない（Resource は区別する） |
| `c38`・`c45` が拒否になる | 同じアカウントで、リソースポリシーがユーザーを名指しで許可していれば、ID の方針も境界もなくて許可 |
| `c41` が許可になる | 別のアカウントからは、相手の ID の方針にも Allow が要る |
| `aws_sim.py` がエラーになる | AWS CLI の認証情報と、`iam:SimulateCustomPolicy` の権限があるか。なくても、記録（`fixtures/aws_sim.json`）で学べる |

!!! next "次のレベル"

    次の `A01-CLOUD-003` では、IAM と並ぶ守りの層として、ネットワーク ACL・WAF を重ね、フローログで実際の通信を調べます。
