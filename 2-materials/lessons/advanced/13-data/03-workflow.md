---
id: A01-DATA-003
title: ワークフローの道具
level: 上級
area: データ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
sources:
  - title: "Apache Airflow：Dags"
    url: "https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html"
  - title: "Apache Airflow：Tasks"
    url: "https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html"
  - title: "Apache Airflow：Best Practices"
    url: "https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html"
  - title: "Apache Airflow：Dag Runs"
    url: "https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html"
  - title: "Dagster：Assets"
    url: "https://docs.dagster.io/guides/build/assets"
---

# ワークフローの道具

## このページでできるようになること

- 仕事のつながり（DAG）から、動かす順・同時に動かせる組・失敗の影響・いちばん長い道を求められる
- 仕事ごとのやり直し・データの誤りではやり直さない・前の失敗を伝える・続きから動かす、を持つ小さな実行の仕組みを作れる
- 何回動かしても同じ結果になる書き方（上書き）で、重複を防げる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `13-data/03-workflow/pipeline.py` | 最初からある。夜の処理の 9 つの仕事と、そのつながり（作り物） |
| `13-data/03-workflow/fixtures/daily.json` | 最初からある。12 月 1〜4 日の、届いたデータと、一時的な失敗の予定 |
| `13-data/03-workflow/tools/naive_cron.py` | 最初からある。cron で 1 本のスクリプトを動かす、昔ながらのやり方 |
| `13-data/03-workflow/tools/run_workflow.py` | 最初からある。自分の 2 つのファイルで、4 日分を動かす |
| `13-data/03-workflow/review/yamada_workflow_plan.md` | 最初からある。山田さんの案（`A01-DATA-003-R1`で調べる） |
| `13-data/03-workflow/dag.py` | 自分で作る（`A01-DATA-003-H1`） |
| `13-data/03-workflow/runner.py` | 自分で作る（`A01-DATA-003-H2`） |

## 案件の場面

!!! case "相談　夜のバッチが、連鎖して失敗します"

    **鈴木さん（データ）より：**
    毎晩、売上・店舗・天気を取りこみ、検品して、集計と予測と報告を作っています。1 本のスクリプトで上から順に動かしているので、天気の取りこみが回線で失敗しただけで、全部止まります。朝、やり直すと、売上が 2 回足されていたこともありました。

    **山田さんより：**
    失敗したら、最初から全部やり直せばいいですよね。

    **黒田さん（DB）より：**
    やり直すのは、失敗した仕事と、その後ろだけで十分です。何回動かしても、同じ結果になるように書きましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    夜の厨房の段取りです。

    - 「ソースができてから盛りつけ」のように、どの持ち場がどの持ち場を待つかを、板に書いておく（DAG）
    - 待ち合わせのない持ち場は、同時に始める。いちばん長くかかる流れが、閉店の時間を決める
    - コンロの火がつかなければ、その場で何回かつけ直す（やり直し）。材料が腐っていたら、つけ直しても無駄なので止める
    - ソースが失敗したら、盛りつけの係は待つ（前の失敗を伝える）。でも、終わりの鐘は必ず鳴らす（いつも動く仕事）
    - 作り直すときは、できている料理はそのまま使い、失敗したところから続ける

    **例えが合わないところ：** 料理は 2 回作ると 2 皿になりますが、データの仕事は、2 回動かしても 1 回分の結果になるように作れます（上書き）。

![夜の厨房で、持ち場どうしが色のひもでつながり、指揮役が丸と矢印の板を動かす。鍋がふきこぼれた先のひもは灰色でゆるみ、別の人は火をつけ直し、端では鐘が鳴る](img/workflow.webp)
<p class="fig-caption">つながりを書いておけば、失敗したところと、その先だけを扱える。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| cron | 決めた時刻にコマンドを動かす仕組み。つながりや、やり直しは知らない |
| グラフ | 点と矢印でつながりを表す。矢印に向きがあり、輪がないものを DAG と呼ぶ |
| トポロジカルソート | DAG の点を、矢印の向きに逆らわない順に並べること |
| 冪等（べきとう） | 何回行っても、1 回行ったのと同じ結果になること |
| 一時的な失敗 | 回線が切れた、など。やり直せば通るかもしれない（`A01-OPS-005` のやり直し） |

### ワークフローの道具がしてくれること

Airflow は、DAG を「ワークフローを動かすのに要るものをまとめたモデル」と説明しています。道具が持つ、主な考え方は次のとおりです。

| 考え方 | Airflow での名前 | 中身 |
|---|---|---|
| つながり | Dag・タスク | どの仕事が、どの仕事を待つか |
| 動く条件 | trigger rule | 初期は `all_success`（前が全部成功）。`all_done`（前が全部終わった）なら、失敗しても動く |
| 状態 | task instance の状態 | success・failed・`upstream_failed`（前が失敗して、条件を満たさない）・`up_for_retry`（やり直し待ち）など |
| やり直し | retries | 失敗したら、決めた回数までやり直す |
| 過去の日 | backfill・catchup | 決めた期間の、過去の日の分を動かす |

Airflow のベストプラクティスは、タスクは失敗するとやり直されるので、何回動かしても同じ結果になるべきだとしています。そのため、やり直しで INSERT を使わず、UPSERT に置きかえるよう勧めています。Dagster は、仕事よりも、できあがるもの（テーブルやファイル。asset と呼ぶ）を中心に考える道具です。

![取りこみ3つは同時に動かせ、天気→集計→予測→報告→知らせの道が最も長く69分。順に全部なら96分](img/workflow-dag.svg)
<p class="fig-caption">いちばん長い道（クリティカルパス）が、1 晩の時間を決める。</p>

!!! question "考えてみよう　`A01-DATA-003-Q1`"

    - 「失敗したら、最初から全部やり直す」は、どんなときに困りますか。仕事ごとにやり直すと、何がよくなりますか。
    - 回線の失敗と、検品の stop を、同じようにやり直してよいですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>DAG | 向きがあり、輪がないグラフ。仕事のつながりを表す |
| <span class="term-star">★</span>冪等 | 何回動かしても、1 回と同じ結果になること。上書きや UPSERT で作る |
| <span class="term-star">★</span>upstream_failed | 前の仕事が失敗したので、動かさなかった状態 |
| ☆クリティカルパス | 全体の時間を決める、いちばん長い道すじ |
| ☆trigger rule | 前の仕事の状態から、動かすかを決める条件 |
| ☆バックフィル | 過去の日の分を、まとめて動かすこと |

## 自分で作ろう　`A01-DATA-003-H1`

**作るファイル：** `13-data/03-workflow/dag.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

deps は `{仕事: [先に終わっている仕事]}`（`pipeline.DEPS` と同じ形）。

<!-- design:13-data/03-workflow/dag.py -->
| 作るもの | すること |
|---|---|
| `toposort(deps)` | 先に終わる仕事が前に来る順。同時に選べるときは名前の順。輪があれば `ValueError` |
| `find_cycle(deps)` | 輪を 1 つ `[a, b, …, a]` で。なければ None |
| `levels(deps)` | 同時に動かせる組を、順に `[[…], […], …]` |
| `downstream(deps, task)` | task の後ろの仕事すべて（名前の順） |
| `critical_path(deps, minutes)` | (全部終わるまでの最短の分, いちばん長い道すじ) |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DATA-003-H1
```

## 自分で作ろう　`A01-DATA-003-H2`

**作るファイル：** `13-data/03-workflow/runner.py`（標準ライブラリだけ。`dag.py` を使う）

<!-- design:13-data/03-workflow/runner.py -->
| 作るもの | すること |
|---|---|
| `run_day(day, deps, run_task, trigger, state=None, retries=2, retry_on=…, no_retry=…, clear=())` | `toposort` の順に動かし、`{仕事: {"status", "attempts", "result" か "error"}}` を返す。retry_on の例外は retries 回までやり直し、no_retry の例外はすぐ failed。前が成功でなければ `upstream_failed`（all_done の仕事は動かす） |
| 続きから | state が渡されたら、success でない仕事と clear の仕事、その後ろを動かし直す。ほかの success はそのまま使う |
| `minutes_spent(state, minutes, before=None)` | この回に動いた分（増えた attempts × 仕事の分） |
| `save_json`・`load_json` | 一時ファイルに書いてから `os.replace` で置きかえる |
| `write_partition(root, day, record)`・`summary(state)` | `date=<日付>.json` に上書き。`{status: 件数}` |
<!-- /design -->

```bash
python check.py A01-DATA-003-H2
```

## 測ってみよう

```bash
python 13-data/03-workflow/tools/naive_cron.py all                  # 昔ながらのやり方
python 13-data/03-workflow/tools/run_workflow.py --reset            # ワークフロー
python 13-data/03-workflow/tools/run_workflow.py --fix 2026-12-03   # 12/3 が送り直された
python 13-data/03-workflow/tools/run_workflow.py                    # もう一度（何も動かないはず）
```

![12/3は天気が3回目で成功、検品がfailed、後ろの4つがupstream_failed、知らせはsuccess](img/workflow-states.svg)
<p class="fig-caption">失敗の影響は、後ろの仕事だけ。知らせは必ず届く。</p>

![cronの1本で終わったのは2日だけで、12/2が重複し535分。ワークフローは3日終わり、12/3を止めて知らせ、重複なしで484分](img/workflow-compare.svg)
<p class="fig-caption">仕事ごとにやり直し、上書きで書くと、早く・正しく終わる。</p>

- cron の 1 本は、12/2 の report が回線で失敗したとき最初からやり直したので、売上を 2 回足した。12/4 は、3 回の回線の失敗が 2 つの仕事に散らばり、全体を 3 回やり直しても終わらなかった
- ワークフローは、12/4 で売上の取りこみを 2 回目、天気を 3 回目に通し、9 つとも成功した。仕事ごとにやり直すので、成功した仕事は動かし直さない
- 12/3 は、天気が 3 回目に成功し、検品は stop なのでやり直さずに failed。後ろの 4 つは `upstream_failed` で、notify だけは `all_done` なので動いて知らせた
- 送り直された 12/3 は、取りこみ（clear）と、その後ろだけを動かして 64 分。全部やり直すなら 96 分。天気は動かし直さなかった
- 何回動かしても、`out/warehouse/` には 1 日 1 ファイル。上書きなので重複しない

!!! question "考えてみよう　`A01-DATA-003-Q2`"

    - 1 晩の最短は 69 分で、天気（30 分）の道が長いことがわかりました。全体を早く終わらせるには、どこを速くしますか。売上の取りこみを半分にしたら、どう変わりますか。
    - 11 月の 30 日分を、あとから全部動かし直す（バックフィル）とき、気をつけることは何ですか。

!!! info "現場では"

    Airflow・Dagster・Prefect などの道具は、つながり・やり直し・状態・知らせ・画面を用意しています。どの道具でも、仕事を冪等に作るのは、自分の仕事です。
    日付ごとに分けて上書きできる形（パーティション）にしておくと、やり直しもバックフィルも安全になります（`A01-DATA-001`）。

## AIの仕事を確かめよう

```text
毎晩のバッチを Airflow の DAG にしてください。
```

| 確かめること | どう確かめるか |
|---|---|
| つながり | 仕事のつながりが実際の依存と合っているか。待たなくてよい仕事を、直列にしていないか |
| やり直し | 回数と間隔があるか。データの誤りまでやり直していないか |
| 冪等 | INSERT で足していないか。日付ごとに上書きか UPSERT になっているか |
| 知らせ | 失敗しても知らせる仕事が動くか（trigger rule） |
| 日付 | 動かした時刻ではなく、処理する日付（論理日付）で読み書きしているか |

## レビューしよう　`A01-DATA-003-R1`

山田さんの案：`13-data/03-workflow/review/yamada_workflow_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `dag.py`・`runner.py` と測った結果を使って説明してください。
- 正しい案に直してください。

## Claudeと答え合わせしよう

```text
A01-DATA-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 仕事のつながりを DAG で書く。待たなくてよい仕事は同時に動かし、いちばん長い道を短くする
    - やり直しは仕事ごとに。一時的な失敗だけやり直し、データの誤りは止めて知らせる
    - 前が失敗したら後ろは動かさない。でも、知らせる仕事は必ず動かす
    - 何回動かしても同じ結果になるように、上書きか UPSERT で書く
    - 状態をファイルに残し、失敗したところから続ける

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `toposort` の順が答えと違う | 同時に選べる仕事を、毎回名前の順に並べ直しているか |
| 12/3 で検品が 3 回動く | DataError を no_retry として、やり直さずに failed にしているか |
| 12/3 の notify が `upstream_failed` になる | trigger が `all_done` の仕事は、前の状態を見ずに動かしているか |
| 続きからで notify が動かない | success でない仕事の後ろ（downstream）も、動かし直しているか |
| 一時ファイルが残る | `os.replace` で置きかえているか（コピーではなく） |

!!! next "次のレベル"

    次の `A01-DATA-004` では、A/B テストを統計で確かめます。新しいメニュー画面は、本当に効いたのでしょうか。
