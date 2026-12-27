---
id: A01-SEC-005
title: SSHの証明書と踏み台
level: 上級
area: セキュリティ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  openssh: "10.2"
  docker: "29"
sources:
  - title: "OpenBSD manual：ssh-keygen(1)（CERTIFICATES・KEY REVOCATION LISTS・FIDO AUTHENTICATOR）"
    url: "https://man.openbsd.org/ssh-keygen.1"
  - title: "OpenBSD manual：sshd_config(5)"
    url: "https://man.openbsd.org/sshd_config.5"
  - title: "OpenBSD manual：ssh(1)（-J と -A）"
    url: "https://man.openbsd.org/ssh.1"
  - title: "OpenBSD manual：ssh_config(5)（ForwardAgent・ProxyJump）"
    url: "https://man.openbsd.org/ssh_config.5"
  - title: "OpenBSD manual：sshd(8)（cert-authority・@cert-authority・@revoked）"
    url: "https://man.openbsd.org/sshd.8"
---

# SSHの証明書と踏み台

## このページでできるようになること

- SSH の利用者の証明書（期限・principals・serial）と、ホストの証明書を作り、踏み台を通して社内のサーバーに入れる
- 期限切れ・principals 違い・失効（KRL）・偽のサーバーで、本当に断られることを試して確かめられる
- 名簿から証明書の発行と失効の一覧を作り、記録から「だれが入ったか」を数えられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/05-ssh/lab/` | 最初からある。練習用の SSH サーバーの `Dockerfile` と `sshd_config` |
| `11-sec/05-ssh/tools/ssh_lab.py` | 最初からある。鍵と証明書を作り、踏み台・社内のサーバー・偽のサーバーを動かして試す |
| `11-sec/05-ssh/fixtures/` | 最初からある。試した結果（`results.json`）・証明書の中身・sshd の記録・名簿・発行した証明書の一覧・各サーバーの `authorized_keys` |
| `11-sec/05-ssh/review/yamada_ssh_plan.md` | 最初からある。山田さんの見直し案（`A01-SEC-005-R1`で調べる） |
| `11-sec/05-ssh/certs.py` | 自分で作る（`A01-SEC-005-H1`） |
| `11-sec/05-ssh/access_plan.py` | 自分で作る（`A01-SEC-005-H2`） |

## 案件の場面

!!! case "相談　辞めた人の鍵で、まだ入れます"

    **鈴木さん（SRE）より：**
    9 月末に辞めた石川さんの公開鍵が、踏み台・アプリ・DB の3台の `authorized_keys` に残っていました。試したら、まだ入れました。

    **山田さんより：**
    辞める人が出たら、全部のサーバーから消す手順書を作ります。

    **黒田さん（セキュリティ）より：**
    消し忘れは必ず起きます。「放っておいても使えなくなる」鍵にしましょう。期限付きの証明書と、入口を1つにする踏み台です。

## まずイメージをつかもう

!!! analogy "例えると"

    会社の扉の鍵の配り方です。

    - 今は、人ごとに合鍵を作って配っている。辞めた人の合鍵を回収し忘れると、ずっと開く（`authorized_keys` の公開鍵）
    - 証明書は、受付が毎朝発行する「今日だけ・この部屋だけ」の通行証。時計が過ぎれば勝手に使えなくなる
    - 受付（CA）を信じる、と扉に書いておけば、人が増えても扉ごとの合鍵の登録は要らない
    - 入口は1つ（踏み台）。そこからは決まった通路（転送）でしか奥へ行けない
    - 社員の側も、本物の受付の印があるビルにだけ入る（ホストの証明書）。そっくりな偽のビルに入らない

    **例えが合わないところ：** 本物の通行証は回収できますが、発行した証明書は取り戻せません。期限前に止めたいときは、「この番号の通行証は無効」という一覧（KRL）を、すべての扉に配ります。

![左は古い扉と、たくさんの合鍵。右は受付で時計の付いた通行証を受け取り、1つの通路を通ってサーバーの部屋へ向かう](img/ssh.webp)
<p class="fig-caption">合鍵を配るのをやめ、期限のある通行証と、1つの入口にする。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 公開鍵の認証 | 秘密鍵を持つ人だけが作れる署名で、本人を確かめる。サーバーには公開鍵を置く |
| `authorized_keys` | 入ってよい公開鍵を、アカウントごとに並べたファイル |
| `known_hosts` | 前につないだサーバーの公開鍵を覚えておくファイル。偽のサーバーを見つけるのに使う |
| 署名と CA | 信頼された相手（CA）が「この鍵はこの人のもの」と署名する。CA の公開鍵を持っていれば確かめられる（PKI） |
| ポートの転送 | SSH の接続の中を通して、別の宛先へ TCP をつなぐこと |

### 利用者の証明書

`ssh-keygen -s CAの鍵` で、公開鍵に署名して証明書を作ります。

| 中身 | ssh-keygen の指定 | 意味 |
|---|---|---|
| Key ID | `-I` | 記録に残る名前。失効にも使える |
| principals | `-n` | 入ってよいアカウント（や役割）の名前の一覧 |
| 期限 | `-V` | 例：`-5m:+8h`（5 分前から 8 時間後まで）。書かないと、ずっと有効になる |
| serial | `-z` | 番号。失効に使う。書かないと 0 |
| 制限 | `-O` | `clear` で全部外してから、`permit-pty` などを足す。`force-command`・`source-address` もある |

サーバー（sshd）が確かめるのは3つです。`TrustedUserCAKeys` の CA の署名か。期限の中か。principals が `AuthorizedPrincipalsFile` に書いた名前と重なるか。`AuthorizedPrincipalsFile` を書かないときは、アカウントの名前が principals にないといけません。

### 失効の一覧（KRL）

`ssh-keygen -k` で、無効にする証明書の一覧（KRL）を作ります。`serial: 1` や `id: tanaka@komorebi` のように書けます。sshd は `RevokedKeys` のファイルを、公開鍵の認証のたびに見ます。ファイルが読めないときは、すべての利用者の公開鍵の認証を断ります。

### 踏み台とホストの証明書

![パソコンから踏み台へsshし、踏み台の転送で社内のサーバーへ入る。踏み台はシェルなしでapp:22だけ転送し、偽のサーバーはホストのCAで見破った](img/ssh-paths.svg)
<p class="fig-caption">踏み台は「通るだけ」の場所。シェルも、決めた宛先以外への転送も許さない。</p>

- `ssh -J 踏み台 社内のサーバー`（ProxyJump）は、まず踏み台に SSH でつなぎ、そこから社内のサーバーへの TCP の転送を作ります。秘密鍵は自分のパソコンから出ません
- `ForwardAgent`（`-A`）は、踏み台の上の人が自分の鍵の代理人を使えてしまうので、注意して使うよう、ssh のマニュアルに書いてあります。代わりに `-J` を使う方が安全、とも書いています
- 踏み台の sshd では、`ForceCommand` でシェルを止め、`PermitOpen` で転送の宛先を絞ります。`ForceCommand` だけでは転送が止まらないので、両方要ります
- ホストの証明書（`ssh-keygen -h`）を使い、`known_hosts` に `@cert-authority * CAの公開鍵` と書くと、初めてのサーバーでも、本物かを確かめられます

### FIDO2 のセキュリティキー（このレッスンでは試さない）

`ssh-keygen -t ed25519-sk` で、USB などのセキュリティキーの中に秘密鍵を作れます。秘密鍵を取り出せず、ふつうは署名のたびにキーへのタッチが要ります（タッチを求めない鍵は、sshd が既定で断ります）。`-O verify-required` を付けると、PIN などでの本人確認も求めます。キーがないと試せないので、ここでは説明だけにします。証明書と組み合わせることもできます。

!!! question "考えてみよう　`A01-SEC-005-Q1`"

    - 証明書にしたあとも、石川さんの古い鍵で入れました（測定）。なぜですか。証明書に移すときに、何を一緒にしないといけませんか。
    - 証明書の期限を 8 時間にすると、毎日発行し直す手間がかかります。1 年にした場合と比べて、何が得で何が損ですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>SSH証明書 | CA が公開鍵に署名したもの。期限・principals・serial を持つ |
| <span class="term-star">★</span>踏み台 | 社内のサーバーへの入口を1つにするサーバー。通るだけで、作業はしない |
| <span class="term-star">★</span>ProxyJump | 踏み台を通して、目的のサーバーへつなぐ ssh の機能（`-J`） |
| ☆principals | 証明書で入ってよいアカウントや役割の名前 |
| ☆KRL | 期限より前に無効にした証明書や鍵の一覧 |
| ☆ホストの証明書 | サーバーの鍵に CA が署名したもの。偽のサーバーを見破る |
| ☆FIDO2 | 秘密鍵をセキュリティキーの中に閉じこめ、タッチや PIN を求めるしくみ |

## 自分で作ろう　`A01-SEC-005-H1`

**作るファイル：** `11-sec/05-ssh/certs.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:11-sec/05-ssh/certs.py -->
| 作るもの | すること |
|---|---|
| `parse_cert(text)` | `ssh-keygen -L` の出力から `{"type": "user" か "host", "key_id", "serial", "valid_from", "valid_to", "principals", "critical", "extensions"}`。期限は datetime（`forever` なら None）、`(none)` は空 |
| `decide(cert, user, now, allowed, revoked_serials=(), revoked_ids=())` | `(入れるか, 理由)`。失効 → `revoked`、始まる前 → `not_yet_valid`、`now` が終わり以降 → `expired`、principals と allowed が重ならない → `no_principal`、それ以外 → `ok` |
| `parse_log(lines)` | sshd の記録から `[{"result", "user", "method", "key_id", "serial", "reason"}]`。`Accepted publickey`（証明書なら `ID … (serial N)`）は accepted、`Refusing certificate` は refused（reason は CA の指紋の後ろの文）、`revoked by file` は revoked |
| `who(events)` | accepted を Key ID で数えた Counter。ただの鍵は `"（だれか分からない）"` |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-SEC-005-H1
```

## 自分で作ろう　`A01-SEC-005-H2`

**作るファイル：** `11-sec/05-ssh/access_plan.py`（PyYAML を使う）

<!-- design:11-sec/05-ssh/access_plan.py -->
| 作るもの | すること |
|---|---|
| `load(path)` | 名簿の YAML を読む |
| `principals_for(person, roster)` | チームの principals を名前の順に。辞めた人・名簿にない人は `[]` |
| `sign_args(person, env, roster, now, serial, ca="user_ca")` | ssh-keygen の引数のリスト：`-s`・`-I <person>@komorebi`・`-n a,b`・`-V <5分前>:<上限の時間後>`（`YYYYMMDDHHMMSS`）・`-z`。prod は `-O clear`・`-O permit-pty`・`-O permit-port-forwarding` を足す。発行できない人・知らない環境は `ValueError` |
| `krl_spec(issued, roster, now)` | 辞めた人（名簿で active でない・名簿にない）の、まだ期限が来ていない証明書を `serial: N` の行で（serial の順。最後に改行） |
| `stale_keys(files, roster)` | `{サーバー: authorized_keys の中身}` から、持ち主（コメントの `@` の前）が active でない鍵を `[(サーバー, コメント)]` で |
<!-- /design -->

```bash
python check.py A01-SEC-005-H2
```

## 測ってみよう

Docker を使います。

```bash
python 11-sec/05-ssh/tools/ssh_lab.py up     # 鍵・証明書を作り、3 つのサーバーを動かす
python 11-sec/05-ssh/tools/ssh_lab.py run    # 13 通りを試す
python 11-sec/05-ssh/tools/ssh_lab.py down   # 全部消す
```

外から届くのは踏み台（`127.0.0.1:2222`）と偽のサーバー（`127.0.0.1:2223`）だけです。社内のサーバーは、外にポートを出していません。鍵はすべて練習用で、`out/`（Git に入れない）に作ります。

![辞めた石川さんの古い鍵と、accept-newの偽のサーバーだけが、入れてはいけないのに入れた。期限切れ・principals違い・失効は断られた](img/ssh-results.svg)
<p class="fig-caption">証明書の断り方は、全部ねらいどおり。入ってしまったのは、古い鍵と、確かめずに信じた偽のサーバー。</p>

- 石川さんの古い鍵（`authorized_keys` に残っていたもの）では、証明書を入れたあとも入れた。消すまで、ずっと入れる
- 鈴木さんの 8 時間の証明書では入れた。期限切れの証明書は `Certificate invalid: expired` で断られた
- 田中さんの証明書（principals は `jump,readonly`）で、踏み台は通れた。社内のサーバーの deploy には `does not contain an authorized principal` で断られた
- 踏み台でシェルを開くと `This account is not available`。`app:80` への転送は断られた
- 偽のサーバーは、ホストの CA を信じる設定なら `Host key verification failed` で止まった。`accept-new`（初めてなら自動で信じる）で、覚えている鍵がないと、そのまま入ってしまった
- KRL を作って2台に配るのに 0.13 秒。次のログインから、鈴木さんの証明書（serial 1）と、田中さんの証明書（id で指定）が断られた。新しい serial の証明書では入れた

自分の `certs.py` で記録を数えると、入った 12 回のうち、証明書の 8 回は Key ID で人が分かり、古い鍵の 4 回は「だれか分からない」でした。

![記録で入った回数を数えると、suzuki@komorebiが6回、tanaka@komorebiが2回、だれか分からない鍵が4回だった](img/ssh-audit.svg)
<p class="fig-caption">証明書の記録には、Key ID と serial が残る。</p>

`access_plan.py` で名簿と比べると、石川さんの古い鍵は3台すべてに残っていました。石川さんに出した証明書のうち、まだ期限の来ていない serial 102 が、失効の一覧に入りました。

!!! question "考えてみよう　`A01-SEC-005-Q2`"

    - CA の秘密鍵が漏れたら、何が起きますか。どこに置き、だれが署名できるようにしますか。
    - 偽のサーバーに `accept-new` で入ってしまったとき、攻撃者は何を手に入れられますか。秘密鍵は漏れますか。

!!! info "現場では"

    証明書の発行は、会社のログイン（SSO）とつないだ仕組みに任せ、本人確認のあとに短い期限の証明書を自動で出します。CA の秘密鍵は、鍵の管理の仕組みや専用の機器に置き、人が直接触れないようにします。
    クラウドでは、踏み台の代わりに、IAM で認可してつなぐ仕組み（AWS Systems Manager Session Manager・Google Cloud IAP など）も使えます。どの形でも、入口を1つにし、期限のある権限と、だれが入ったかの記録を残す、という考え方は同じです。

## AIの仕事を確かめよう

```text
SSH の踏み台を作って、社内のサーバーに入れるようにしてください。
社員の鍵の管理も楽にしたいです。
```

| 確かめること | どう確かめるか |
|---|---|
| 鍵を配る形のままか | `authorized_keys` に公開鍵を並べるだけになっていないか。証明書・期限・失効の話があるか |
| 期限と principals | `-V` と `-n` を付けているか。付けないと、ずっと・広く使えてしまう |
| 踏み台の制限 | シェルを止め（`ForceCommand`）、転送の宛先を絞っているか（`PermitOpen`）。`ForwardAgent yes` を勧めていないか |
| ホストの確かめ方 | `StrictHostKeyChecking no` や `accept-new` で済ませていないか。ホストの証明書か、指紋の確認があるか |
| 試したか | `ssh_lab.py` の 13 通りのように、断られるべき場面で本当に断られるかを試す |

## レビューしよう　`A01-SEC-005-R1`

山田さんの見直し案：`11-sec/05-ssh/review/yamada_ssh_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `certs.py`・`access_plan.py` と試した結果を使って説明してください。
- 正しい直し方の一覧を書いてください。

## Claudeと答え合わせしよう

```text
A01-SEC-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 公開鍵を配る形は、消し忘れで残る。期限の短い証明書なら、放っておいても使えなくなる
    - 証明書には principals と serial と Key ID を付ける。入れるアカウントを絞り、失効と記録に使う
    - 期限前に止めるのは KRL。すべてのサーバーに配り、認証のたびに見られる
    - 入口は踏み台1つ。シェルを止め、転送の宛先を絞る。`ForwardAgent` より `-J`
    - サーバーの側もホストの証明書で確かめる。初めてのサーバーを自動で信じない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ssh_lab.py up` で失敗する | Docker が動いているか。2222・2223 番を、ほかのものが使っていないか |
| 証明書があるのに `Permission denied` | `-n` の principals が、サーバーの `AuthorizedPrincipalsFile` に書いた名前と重なっているか。期限の中か |
| `-J` の踏み台の側で、鍵が使われない | 踏み台の分の設定（IdentityFile など）が、`-F` の設定ファイルに入っているか。コマンドの `-i` は踏み台には渡らないことがある |
| `parse_cert` で principals が空になる | 行の頭の空白（16 文字）で、項目の続きかを判断しているか |
| `decide` で、期限ちょうどの時刻が ok になる | 終わりの時刻と同じなら `expired` にしているか（`now >= valid_to`） |

!!! next "次のレベル"

    次の `A01-SEC-006` では、ゼロトラストを試します。「社内のネットワークなら安全」という考えを、ネットワークの分割と、毎回の確認で置きかえます。
