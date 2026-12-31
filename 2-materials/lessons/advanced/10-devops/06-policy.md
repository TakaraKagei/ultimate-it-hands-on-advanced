---
id: A01-DEVOPS-006
title: ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）
level: 上級
area: DevOps
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
sources:
  - title: "Open Policy Agent：概要"
    url: "https://www.openpolicyagent.org/docs"
  - title: "Open Policy Agent：ポリシーのテスト"
    url: "https://www.openpolicyagent.org/docs/policy-testing"
  - title: "Conftest"
    url: "https://www.conftest.dev/"
  - title: "Conftest：オプション（--fail-on-warn）"
    url: "https://www.conftest.dev/options/"
  - title: "HashiCorp Sentinel：強さの段階"
    url: "https://developer.hashicorp.com/sentinel/docs/concepts/enforcement-levels"
  - title: "GitHub Actions：安全な使い方"
    url: "https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions"
  - title: "GitHub Actions：ワークフローを動かすイベント（pull_request_target）"
    url: "https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows"
  - title: "GitHub Actions：ワークフローの書き方（permissions）"
    url: "https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions"
---

# ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）

## このページでできるようになること

- 「本番では資源を消さない」「action は SHA に固定する」のような決まりを、データのルールとして書き、自分のエンジンで調べられる
- 強さ（警告・届けがあれば通す・必ず止める）と、期限つきの例外を、仕組みで扱える
- ルールをテストし、過去の PR に「止めずに」当てはめて、外れと見逃しを数えてから強められる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/06-policy/inputs/` | 最初からある。7 つのワークフローと、10-04 の実験の計画 |
| `10-devops/06-policy/policies/` | 最初からある。こもれびのルール・例外の届け・ルールのテスト |
| `10-devops/06-policy/tools/inputs.py` | 最初からある。調べる対象を、同じ形の dict にする |
| `10-devops/06-policy/fixtures/history.json` | 最初からある。過去 150 件の PR のワークフローと、本当に問題だった種類（練習用の記録。`make_history.py` で作った） |
| `10-devops/06-policy/tools/policy_report.py` | 最初からある。自分の関数で、全部をまとめて調べる |
| `10-devops/06-policy/review/` | 最初からある。山田さんの案とルール（`A01-DEVOPS-006-R1`で調べる） |
| `10-devops/06-policy/engine.py` | 自分で作る（`A01-DEVOPS-006-H1`） |
| `10-devops/06-policy/rollout.py` | 自分で作る（`A01-DEVOPS-006-H2`） |

## 案件の場面

!!! case "相談　決まりはあるのに、守られない"

    **北村CTOより：**
    「本番の資源は消さない」「権限は必要なだけ」と決めて、文書にもしました。でも、レビューで見落とされます。前のレッスンで作った判定を、ワークフローにも、計画にも、同じやり方で当てはめたいです。

    **山田さんより：**
    ルールを全部「必ず止める」にして、明日から全部のリポジトリで有効にしましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    厨房から出る皿を、門で確かめる仕組みを思い浮かべてください。

    - 確かめる項目は、紙に書いた一覧（ルール）。門そのもの（エンジン）は変えずに、項目を足せる
    - 灯りは 3 色。灰色は「気をつけて」、黄色は「店長の札があれば通す」、赤は「必ず止める」
    - 新しい項目は、いきなり赤にしない。まず横の試しの門で、止めずに数える。間違って止める皿が多ければ、項目を直す

    **例えが合わないところ：** ソフトウェアでは、過去の PR を何度でも試しの門に通せます。

![皿が流れる台の上に3色の灯りの門があり、店長が札に判を押して通す。横では、止めずに試しの門を見ながら記録をとる人がいる](img/policy.webp)
<p class="fig-caption">決まりは一覧に、強さは灯りの色に。新しい決まりは、まず止めずに数える。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| YAML と JSON | ワークフローは YAML、計画は JSON。どちらも、入れ子の dict と list として読める |
| 正規表現 | `^[^@]+@[0-9a-f]{40}$` は「@ の後ろが 16 進数 40 文字」 |
| CI の終了コード | 0 は成功、0 以外は失敗。失敗すると PR は赤くなる（10-02） |
| PyYAML の `on` | キーの `on` は True に変わる。ワークフローを読むときは戻す（10-02） |

### 決める所と、止める所を分ける

Open Policy Agent（OPA）の文書では、OPA は「何を許すかを決めること」と「それを実行すること」を切り離します。入力は JSON のような構造のあるデータで、ポリシーは Rego という言葉で書きます。Conftest は、設定のデータにテストを書くための道具で、Rego の `deny`・`warn` などのルールを探します。

このレッスンでは、Rego の代わりに、ルールを YAML のデータとして書き、自分でエンジンを作ります。

```yaml title="一般形"
- id: ルールの名前
  kind: 調べるものの種類          # workflow など
  level: 強さ                     # soft・hard など
  select: 調べる場所              # 点でつないだ道筋（* は「どれでも」）
  where: [{条件の名前: 値}]       # その中で、調べるもの（なくてもよい）
  assert: [{条件の名前: 値}]      # 成り立つべきこと
```

```yaml
- id: wf-pin-sha
  kind: workflow
  level: soft
  select: jobs.*.steps.*.uses     # 調べる場所
  where: [{not_match: '^\./'}]    # その中で、調べるもの（自分のリポジトリの action は除く）
  assert: [{match: '^[^@]+@[0-9a-f]{40}$'}]   # 成り立つべきこと
```

### 強さの段階

| 段階 | HashiCorp Sentinel の文書 | このレッスン |
|---|---|---|
| advisory | 失敗してもよい。警告を出す。既定の段階 | warn |
| soft-mandatory | 上書き（override）がなければ、通らなければならない | 期限内の届けがあれば waived |
| hard-mandatory | 何があっても通らなければならない。上書きするには、ポリシーを外すしかない | fail |

Conftest の文書では、ふつうは失敗（deny）のときだけ終了コード 1 になり、警告では変わりません。`--fail-on-warn` を付けると、0 は何もなし、1 は警告だけ、2 は失敗が 1 つ以上です。

### ワークフローで確かめること（GitHub の文書から）

- `GITHUB_TOKEN` の権限は、必要なだけにする。`permissions` を書くと、書かなかった権限は `none` になる
- タグは動かしたり消したりできる。ロックファイルを使えない場合の方法として、action を完全なコミット SHA に固定する方法がある
- `pull_request_target` は、PR を受ける側のリポジトリの既定のブランチで動き、フォークからでも書きこみのできるトークンを持つ。PR のコードをビルドしたり動かしたりするなら、このイベントは避ける

!!! question "考えてみよう　`A01-DEVOPS-006-Q1`"

    - ルールを CI のスクリプトの if 文に直接書くと、何が困りますか。「決める所と止める所を分ける」の利点を 3 つ挙げてください。
    - 例外の届けに、期限と承認した人を書くのはなぜですか。`stale` の結果を使って説明してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ポリシーをコードで（Policy as Code） | 決まりを、機械が読めるルールとして書き、テストし、自動で確かめること |
| <span class="term-star">★</span>強さの段階 | 警告だけ・上書きできる・必ず止める、の違い |
| <span class="term-star">★</span>影の運用 | 新しいルールを、止めずに動かして、出た数と当たり外れを記録すること |
| ☆precision と recall | 出たもののうち当たりの割合と、本当の問題のうち見つけた割合 |
| ☆例外の届け | ルールに合わないものを、理由・承認・期限つきで通す記録 |

## 自分で作ろう　`A01-DEVOPS-006-H1`

**作るファイル：** `10-devops/06-policy/engine.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/06-policy/engine.py -->
| 作るもの | すること |
|---|---|
| `walk(obj, path)` | `jobs.*.steps.*.uses` の値を `[(実際の道, 値)]` に。`*` は全部。ない道は飛ばす |
| `value(obj, path, meta)`・`holds(cond, obj, meta)` | 条件 1 つ。`exists`・`eq`・`ne`・`in`・`not_in`・`match`・`not_match`・`contains`・`not_contains`・`has`・`not_has`・`gte`・`lte`。`$meta.env` は meta から |
| `evaluate(rules, item)` | kind が同じルールで、when（全体の条件）→ select → where → assert。`required` は、select が空なら 1 つ |
| `decide(findings, exceptions, today)` | 状態（warn・waived・fail）と、全体の結果（pass・warn・fail） |
| `exit_code(result, fail_on_warn)` | Conftest にならった終了コード |
| `stale(exceptions, today, rules)` | 期限切れの届けと、hard のルールに出した（効かない）届け |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-006-H1
```

## 自分で作ろう　`A01-DEVOPS-006-H2`

**作るファイル：** `10-devops/06-policy/rollout.py`（H1 の `engine.py` を使う）

<!-- design:10-devops/06-policy/rollout.py -->
| 作るもの | すること |
|---|---|
| `fired(rules, case)`・`run_tests(rules, cases)` | テストの入力で出たルールと、期待と合わないテスト |
| `coverage(rules, cases)` | どのテストでも出ないルール（悪い例のテストがない） |
| `shadow(rules, history)` | 過去の PR で、出た数・当たり・外れ・見逃し・precision・recall |
| `promote(stats, min_hits, hard_at, soft_at)` | 強さの案。数が少なければ keep-shadow |
| `blocked_prs(rules, history)` | hard で止まる PR の数と、そのうち問題のない PR の数 |
<!-- /design -->

```bash
python check.py A01-DEVOPS-006-H2
```

## 測ってみよう

```bash
python 10-devops/06-policy/tools/policy_report.py
```

![入力とルールをエンジンで調べ、例外の届けを見て決め、強さに合わせてCIで止める流れの図](img/policy-flow.svg)
<p class="fig-caption">ルールと例外はデータ。エンジンは「合わないもの」を出すだけ。止めるかは強さで決まる。</p>

![7つのワークフローと4つの計画を8つのルールで調べた結果の表。山田さんの3つのワークフローと、movedなしの計画が止まる](img/policy-matrix.svg)
<p class="fig-caption">同じエンジンで、ワークフローも計画も調べられる。stg の DB の作り直しは、届けがあるので通る。</p>

| 調べたこと | 結果（2026-12-26） |
|---|---|
| ワークフロー | 直した 4 つ（ci・deploy・label・release）は pass。山田さんの 3 つは fail |
| release_yamada.yml | SHA の固定は届けで通るが、write-all と run の中の secrets で止まる（hard に届けは効かない） |
| 計画 | moved なしは止まる（prod は 7 個を消す計画と DB）。moved ありは pass |
| 見直す届け | write-all の届け（hard なので効かない）と、11 月 30 日で切れた届け |
| ルールのテスト | 全部合う。ただし `wf-prod-environment` は、悪い例のテストがない |

![過去150件のPRでの影の運用。こもれびのルールは止まる21件で問題なし0件。山田さんのルールは止まる124件で問題なし29件](img/policy-shadow.svg)
<p class="fig-caption">止めずに数えると、外れ（問題のない PR を止める）と見逃しが分かる。</p>

| ルール | 影の運用の結果 |
|---|---|
| 山田さん `y-no-prt` | 25 件で出て、14 件は外れ（ラベルを付けるだけのワークフローなど） |
| 山田さん `y-pin-all` | 114 件で出て、33 件は外れ（自分のリポジトリの action） |
| こもれび `wf-permissions-set` | 33 件で出て、9 件は外れ（job の中にだけ permissions を書いている） |
| こもれび `wf-pin-sha` | 外れなし。見逃し 6 件（job ごと別のワークフローを呼ぶ `uses`） |
| こもれび `wf-prt-no-head-checkout` | 外れなし。見逃し 3 件（`refs/pull/…/merge` を取り出す） |

!!! question "考えてみよう　`A01-DEVOPS-006-Q2`"

    - `wf-permissions-set` の外れ 9 件と、`wf-pin-sha` の見逃し 6 件を、それぞれルールをどう直せばなくせますか。
    - `tf-prod-no-destroy` は、影の運用では一度も出ず、keep-shadow になりました。それでも hard にしてよいと考える理由と、そうしない理由を書いてください。

!!! info "現場では"

    新しいルールは、まず警告（または記録だけ）で入れ、外れが少ないことを確かめてから強めます。例外は、理由・承認・期限を記録し、期限が来たら見直します。
    ルールにもテストを書きます（OPA の文書では、`test_` で始まるルールを `opa test` で動かし、`--coverage` で、通っていない所を出せます）。

## AIの仕事を確かめよう

```text
GitHub Actions のワークフローで、危ない書き方を見つけるルールを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 外れが多くないか | 過去の PR に当てはめて、`shadow` で数える |
| 見逃しはないか | job の `uses` や、`refs/pull/…/merge` のような、別の書き方も試す |
| 強さは合っているか | いきなり全部 hard にしていないか。`promote` の結果と比べる |
| テストがあるか | 良い例と悪い例を `cases.yaml` に足し、`run_tests` と `coverage` で確かめる |

## レビューしよう　`A01-DEVOPS-006-R1`

山田さんの案とルール：`10-devops/06-policy/review/yamada_policy.md`・`yamada_rules.yaml`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、テストと影の運用の結果を使います。
- 直した進め方（ルールの置き場・テスト・入れ方・例外・警告の扱い・強さ）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-006-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 決まりは、機械が読めるルール（データ）にし、決める所と止める所を分ける
    - 強さを分ける（警告・届けがあれば通す・必ず止める）。届けには理由・承認・期限を付ける
    - ルールにもテストを書く。悪い例のテストがないルールは、動くか分からない
    - 新しいルールは、止めずに数えてから強める。外れが多いルールは、信頼を失って無視される
    - AI が書いたルールも、過去のデータで外れと見逃しを数えて確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `on` のルールが動かない | YAML で `"on"` と引用符を付けたか。付けないと True になる |
| `required` のルールが出ない | select が空のときに 1 つ出しているか |
| 期限の比べ方がおかしい | `"2026-12-26"` の形の文字列は、そのまま比べられる。YAML で引用符がないと date になる |
| 同じ PR で同じルールが何度も出る | `fired` では、ルールの id を重ならないようにする |

!!! next "次のレベル"

    次のレッスンでは、CI の中で Claude Code を動かし、PR のレビューや修正を任せるときに、何を任せ、何を確かめるかを考えます。
