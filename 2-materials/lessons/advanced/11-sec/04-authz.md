---
id: A01-SEC-004
title: 認可の設計
level: 上級
area: セキュリティ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
sources:
  - title: "OWASP Cheat Sheet Series：Authorization"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html"
  - title: "OWASP API Security Top 10 2023：API1 Broken Object Level Authorization"
    url: "https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/"
  - title: "OWASP API Security Top 10 2023：API5 Broken Function Level Authorization"
    url: "https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/"
  - title: "NIST SP 800-162：Guide to Attribute Based Access Control (ABAC)"
    url: "https://csrc.nist.gov/pubs/sp/800/162/upd2/final"
  - title: "Google Research：Zanzibar, Google's Consistent, Global Authorization System"
    url: "https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/"
---

# 認可の設計

## このページでできるようになること

- 役割（RBAC）・属性（ABAC）・関係（ReBAC）を重ねた認可の決まりを、プログラムで判定できる
- 「だれが・何に・何をできるか」を全部の組み合わせで試し、決まりと比べて、漏れと壊れを数で示せる
- 使った記録から、使っていない権限を見つけ、最小の権限に近づけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/04-authz/app/store_api.py` | 最初からある。店舗管理の API の今の版（わざと穴を残してある） |
| `11-sec/04-authz/app/store_api_fixed.py` | 最初からある。認可を決まり1か所にまとめた版 |
| `11-sec/04-authz/app/data.py` | 最初からある。店・利用者・注文・従業員（すべて架空） |
| `11-sec/04-authz/policy/policy.yaml` | 最初からある。北村CTO・黒田さんと決めた認可の決まり |
| `11-sec/04-authz/tools/authz_probe.py` | 最初からある。2つの版を手元で動かし、全部の組み合わせを試す |
| `11-sec/04-authz/fixtures/` | 最初からある。試した結果（`matrix.json`）と、30 日の操作の記録（`access_log.jsonl`） |
| `11-sec/04-authz/review/yamada_authz_plan.md` | 最初からある。山田さんの直し方（`A01-SEC-004-R1`で調べる） |
| `11-sec/04-authz/policy.py` | 自分で作る（`A01-SEC-004-H1`） |
| `11-sec/04-authz/audit_matrix.py` | 自分で作る（`A01-SEC-004-H2`） |

## 案件の場面

!!! case "相談　空港店の店長が、本店の注文を見られます"

    **空港店の田中店長より：**
    管理の画面の URL の `o3` を `o1` に変えたら、本店の注文が見えました。返金のボタンも押せそうです。

    **山田さんより：**
    店長の役割には、注文を見る権限があるので、仕様どおりだと思っていました。画面では他店のボタンを出していないので、普通は気づきません。

    **黒田さん（セキュリティ）より：**
    「何をしてよいか」だけでなく、「どれに対して」まで決めないといけません。全員・全部の操作を試して、決まりと比べましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    3つの店が入ったビルで、棚の鍵を渡します。

    - 受付は、名札の役割（店員・店長）を見る（RBAC）
    - さらに、「この人はどの店の人か」「金額はいくらか」を見る（ABAC）
    - 地域の担当のように、「東の地域の店ならどれでも」という人は、だれがどの店を担当しているかの関係をたどる（ReBAC）
    - 決まりの本に書いていない人には、何も渡さない（書いていなければ断る）

    **例えが合わないところ：** ビルの受付は入口で1回見るだけですが、API は要求ごとに毎回確かめます。一度入れた人でも、次の棚では改めて見ます。

![3つの店の部屋。受付が名札と決まりの本を見て1つの棚の鍵だけを渡す。地域の担当は点線で2つの店とだけつながる](img/authz.webp)
<p class="fig-caption">役割だけでは足りない。どの店の、どの棚かまで、毎回確かめる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 認証と認可 | 認証は「だれか」を確かめること、認可は「何をしてよいか」を決めること（11-01） |
| 403 と 404 | 403 は「分かったが、許さない」、404 は「見つからない」 |
| トークン | ログインのあとに渡す印。サーバーは、そこから利用者を決める（ヘッダーの自己申告は信じない） |
| 最小の権限 | 仕事に要る、いちばん少ない権限だけを渡す |
| IDOR | URL などの id を変えるだけで、ほかの人のデータに届いてしまう穴 |

### 2種類の「認可の穴」

OWASP の API Security Top 10（2023）は、認可の穴を2つに分けています。

| 名前 | 何が起きるか | この API の例 |
|---|---|---|
| オブジェクトのレベル（BOLA。API1） | 要求の中の id を変えると、権限のないデータに届く | 空港店の店長が `o1`（本店の注文）を見る |
| 機能のレベル（BFLA。API5） | してはいけない操作（管理の機能など）を呼べる | 監査役がメニューを変える。店員が給料を見る |

OWASP の Authorization Cheat Sheet は、次のことを勧めています。

- 最小の権限にし、書いていないことは断る（deny by default）
- 要求ごとに毎回、権限を確かめる
- 画面（クライアント）での確認に頼らない
- 認可のテストを作る（断るべきものを断るかも確かめる）

### 役割・属性・関係

![RBACは役割ごとの操作、ABACは店や金額の条件、ReBACは店長と地域の担当の関係をたどってcan_manageを決める](img/authz-models.svg)
<p class="fig-caption">役割で大まかに絞り、条件と関係で「どれに対して」を決める。</p>

| 考え方 | 何で決めるか | 得意なこと・苦手なこと |
|---|---|---|
| RBAC | 役割 | 分かりやすい。「どの店の注文か」のような、データごとの判断は苦手 |
| ABAC | 主体・対象・操作・環境の属性（NIST SP 800-162） | 店・金額・時間などの条件を書ける |
| ReBAC | 主体と対象の関係（担当・所属・共有など） | 「地域の店ならどれでも」のように、たどる関係を書ける。Google の Zanzibar がこの形の大きな仕組み |

OWASP の Cheat Sheet は、アプリの開発では、RBAC より ABAC と ReBAC を選ぶのがふつうはよい、としています。RBAC は、データごとの判断（横の分離）が苦手だからです。

このレッスンの `policy.yaml` は、3つを重ねています。役割で操作を許し、当てはまる条件（ABAC）をすべて満たし、店長と地域の担当は、店を管理できる関係（`can_manage`）がある店だけです。

!!! question "考えてみよう　`A01-SEC-004-Q1`"

    - 山田さんは「画面で他店のボタンを出していないので、普通は気づかない」と言いました。測定の結果を使って、この考えのどこが危ないかを説明してください。
    - 他店の注文に、403（許さない）と 404（ない）のどちらを返しますか。それぞれ、攻撃者に何が分かりますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>BOLA | オブジェクトのレベルの認可の穴。id を変えると、権限のないデータに届く |
| <span class="term-star">★</span>RBAC | 役割で、してよい操作を決める認可 |
| <span class="term-star">★</span>ABAC | 主体・対象・操作・環境の属性の条件で決める認可 |
| <span class="term-star">★</span>deny by default | 決まりに書いていないことは、すべて断ること |
| ☆ReBAC | 主体と対象の関係をたどって決める認可 |
| ☆BFLA | 機能のレベルの認可の穴。してはいけない操作を呼べる |
| ☆最小の権限 | 仕事に要る、いちばん少ない権限だけを渡すこと |

## 自分で作ろう　`A01-SEC-004-H1`

**作るファイル：** `11-sec/04-authz/policy.py`（作業フォルダ`1-workspace`の中。PyYAML を使う。`eval` は使わない）

主体は `{"id", "role", "store"}`、対象は `{"type", "id", "store", ...}`（注文なら `amount` もある）です。

<!-- design:11-sec/04-authz/policy.py -->
| 作るもの | すること |
|---|---|
| `load(path)` | `{"roles", "rules", "relations", "derived"}`。relations はタプルのリスト。ないキーは空 |
| `related(policy, subj, rel, obj)` | 関係があるか。derived にあれば、その書き方のどれかで成り立てばよい。`名前@たどる` は、`(obj, たどる, X)` と `(subj, 名前, X)` がどちらも事実にあること |
| `holds(policy, expr, subject, resource)` | 条件の式。`relation(subject, '関係', resource.属性)` か `左 演算子 右`（演算子は `==`・`!=`・`<`・`<=`・`>`・`>=`。値は `subject.x`・`resource.x`・数・`'文字'`）。関係では、主体は `user:<id>`、対象は `store:<値>`。値がない・型が比べられないときは False。読めない式は `ValueError` |
| `evaluate(policy, subject, action, resource)` | `(許すか, 理由)`。役割がない → `no_role`、役割の操作にない（`*` は全部）→ `no_permission`、当てはまる条件を満たさない → `condition:<式>`（最初のもの）、それ以外 → `ok` |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-SEC-004-H1
```

## 自分で作ろう　`A01-SEC-004-H2`

**作るファイル：** `11-sec/04-authz/audit_matrix.py`（H1 の `policy.py` を使う）

<!-- design:11-sec/04-authz/audit_matrix.py -->
| 作るもの | すること |
|---|---|
| `expected(policy, evaluate, subjects, resources, actions)` | `{(user, action, resource_id): 許すか}`。resources は `{action: [対象の辞書]}` |
| `measured(rows)` | `matrix.json` の rows から `{(user, action, resource): status が 200 か}` |
| `diff(exp, got)` | `{"leak", "broken", "missing"}`。leak は決まりでは断るのに許した、broken は許すべきなのに断った、missing は片方にしかない。どれもキーの順のリスト |
| `by_action(keys)` | `{action: 数}`（操作の名前の順） |
| `unused_permissions(policy, log)` | 役割に書いてあるが、記録でその役割のだれも使っていない操作。`[(役割, 操作)]` を名前の順。`*` の役割は除く |
<!-- /design -->

```bash
python check.py A01-SEC-004-H2
```

## 測ってみよう

```bash
python 11-sec/04-authz/tools/authz_probe.py
```

2つの版の API を、自分のパソコンの中（`127.0.0.1` の空いているポート）で順に動かします。6 人 × 5 つの操作 × 対象（店 3・注文 4・従業員 3）の 102 通りを全部送り、許されたか（200）・断られたか（403）を記録します。

![今の版は漏れが40、壊れが5あった。店長は他店の注文や給料が見え、監査役はメニューを変えられた。直した版は漏れも壊れも0だった](img/authz-matrix.svg)
<p class="fig-caption">決まりで許すのは 102 通りのうち 42 通り。今の版は 77 通りを許していた。</p>

自分の `audit_matrix.py` で、決まりから作った表と比べると、こうなりました。

| | 今の版 | 直した版 |
|---|---|---|
| 許した数 | 77 / 102 | 42 / 102 |
| 漏れ（決まりでは断るのに許した） | 40 | 0 |
| 壊れ（許すべきなのに断った） | 5 | 0 |

- 漏れを操作ごとに数えると、給料を見る 13・返金 10・メニューを変える 7・注文を見る 5・売上を見る 5
- 人ごとでは、田中店長 12・木村店長 11・監査役 10・店員の佐藤さん 4・地域の担当 3
- 壊れの 5 つは、すべて地域の担当。今の版には地域の担当の役割がなく、東の地域の店の売上と注文を見られなかった
- 店員の佐藤さんが `X-Store: s2` を付けると、駅前店の注文 `o2` が見えた。直した版は、ヘッダーではなくトークンの店で判断し、断った
- 木村店長の、本店の 9,000 円の注文（`o4`）の返金は、直した版では「条件を満たさない：resource.amount <= 5000」で断った

直した版を 30 日使ったことにした記録（247 回）から、使っていない権限を探しました。

![30日の記録で、地域の担当と監査役は注文を見る権限を一度も使っていなかった。ほかの権限は使われていた](img/authz-unused.svg)
<p class="fig-caption">使っていない権限は、外す候補。</p>

!!! question "考えてみよう　`A01-SEC-004-Q2`"

    - 監査役の「注文を見る」権限は、30 日で一度も使われていませんでした。すぐに外してよいですか。外す前に、何を確かめますか。
    - 店員が応援で別の店に行く日があります。`X-Store` ヘッダーを使わずに、決まりでどう表しますか（関係・期限）。

!!! info "現場では"

    認可は、API ごとの if 文に散らさず、1か所（認可の仕組み・ミドルウェア）にまとめ、決まりはコードと一緒に管理してレビューします。決まりの言語と判定の仕組みには、Open Policy Agent・Cedar のような道具や、Zanzibar の考え方の仕組み（OpenFGA・SpiceDB など）があります。
    テストでは、このレッスンのように全部の組み合わせの表を作り、断るべきものを断るかも確かめます。変更で表が変わったら、その差をレビューで見ます。権限の棚卸しは、使った記録と持ち主の確認を組み合わせて、定期的に行います。

## AIの仕事を確かめよう

```text
店舗管理の API に認可を付けてください。役割は店員・店長・本部です。
店長は自分の店のデータだけを扱えます。
```

| 確かめること | どう確かめるか |
|---|---|
| オブジェクトのレベルまで見ているか | 役割だけでなく、対象の店と、主体の店を比べているか。`o1`・`o2` のように id を変えて試す |
| 書いていないことを断るか | 役割のない利用者・決まりにない操作で、断られるか |
| 主体の情報をどこから取るか | ヘッダーや本文の自己申告（`X-Store` など）を信じていないか。トークンから決めているか |
| 1か所にまとまっているか | API ごとに if 文が散らばっていないか。新しい API で確かめ忘れないか |
| テストが断るべきものを含むか | 許される組み合わせだけでなく、断られるべき組み合わせも試しているか。`audit_matrix.py` で表を比べる |

## レビューしよう　`A01-SEC-004-R1`

山田さんの直し方：`11-sec/04-authz/review/yamada_authz_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `policy.py`・`audit_matrix.py` と測った結果を使って説明してください。
- 正しい直し方の一覧を書いてください。

## Claudeと答え合わせしよう

```text
A01-SEC-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 認可は「何をしてよいか」だけでなく、「どれに対して」まで、要求ごとに毎回サーバーで確かめる
    - 決まりに書いていないことは断る。役割のない人・新しい操作も、まず断られる
    - 役割で大まかに絞り、属性の条件と関係で、店・金額・担当のようなデータごとの判断をする
    - 全部の組み合わせを試して、決まりと比べる。許すべきものと、断るべきものの両方を確かめる
    - 使った記録と持ち主の確認で、使っていない権限を外していく

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 地域の担当が、どの店も管理できない | `area_manager@parent` を、店から地域へ（`(store:s1, parent, region:east)`）たどっているか |
| 地域の担当の `resource.store == subject.store` が True になる | 値が None のときは False にしているか（None 同士を等しいとしない） |
| `holds` に `__import__` などが通る | `eval` を使っていないか。3 つに分けて、演算子と値の形を確かめているか |
| `expected` の数が 102 にならない | 操作ごとに、正しい種類の対象（店・注文・従業員）を回しているか |
| 監査役の権限が `unused_permissions` に出ない | 記録の役割（`role`）で数えているか。利用者の名前で数えていないか |

!!! next "次のレベル"

    次の `A01-SEC-005` では、SSH の証明書と踏み台を使います。辞めた人の鍵が残る問題を、期限付きの証明書と ProxyJump で直します。
