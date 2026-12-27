---
id: A01-OS-004
title: systemdを使いこなす（毎晩の集計を確実に動かす）
level: 上級
area: OSとLinux
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  docker: "29"
  systemd: "257"
sources:
  - title: "systemd.timer（Persistent=・RandomizedDelaySec=）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html"
  - title: "systemd.time（OnCalendar= の書き方）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html"
  - title: "systemd.service（Type=oneshot・Restart=・TimeoutStartSec=）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html"
  - title: "systemd.exec（Environment=・LoadCredential=・ProtectSystem=）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html"
  - title: "systemd.resource-control（MemoryMax=）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html"
  - title: "systemd-analyze（calendar・verify・security）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html"
  - title: "systemd.syntax（ユニットファイルの書き方）"
    url: "https://www.freedesktop.org/software/systemd/man/latest/systemd.syntax.html"
  - title: "systemd.io：Credentials"
    url: "https://systemd.io/CREDENTIALS/"
---

# systemdを使いこなす（毎晩の集計を確実に動かす）

## このページでできるようになること

- タイマーとサービスで、毎晩の仕事を動かし、`OnCalendar=` が次にいつ動くかを自分で計算して、systemd の答えと比べられる
- 使ってよい量（メモリ・CPU・時間）と、触ってよい場所（ファイル・権限）を、ユニットファイルに書いて守れる
- 失敗したら知らせる・止まっていた夜を取り戻す・秘密を環境変数に置かない、を実験で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/04-systemd/lab/Dockerfile` | 最初からある。systemd が動く実験室（`uitho-systemd`） |
| `02-os/04-systemd/jobs/nightly.py` | 最初からある。毎晩の集計（作り物）。`UITHO_MODE` で失敗・メモリの使いすぎ・終わらない、をまねる |
| `02-os/04-systemd/tools/compare_calendar.py` | 最初からある。自分の `oncalendar.py` と `systemd-analyze calendar` を比べる |
| `02-os/04-systemd/tools/make_units.py` | 最初からある。自分の `unitfile.py` でユニットを作り、`out/units/` に書く |
| `02-os/04-systemd/tools/lab.py` | 最初からある。山田さんの案と自分のユニットを、同じ実験にかける |
| `02-os/04-systemd/review/yamada_units/` | 最初からある。山田さんのユニット（`A01-OS-004-R1`で調べる） |
| `02-os/04-systemd/oncalendar.py` | 自分で作る（`A01-OS-004-H1`） |
| `02-os/04-systemd/unitfile.py` | 自分で作る（`A01-OS-004-H2`） |

前のレッスン（`A01-OS-003`）で、書いたデータが消えない保存の仕方を作りました。このレッスンでは、その仕事を毎晩、確実に、安全に動かします。

## 案件の場面

!!! case "相談　毎晩の集計を確実に動かしたい"

    **鈴木さん（データ）より：**
    毎晩 2 時半に、40 店の売上を集計しています。今は誰かが手で動かしていて、忘れる日があります。

    **山田さんより：**
    systemd のユニットを書きました（`review/yamada_units/`）。動きます。

    **黒田さん（DB）より：**
    「動く」だけでは足りません。root で動いていないか、DB のパスワードが見えないか、メモリを使いすぎたら店のレジまで止まらないか。失敗したら誰が気づくのか。確かめましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    夜の事務室の、世話係のロボットです。

    - 時計を見て、決まった時刻に働き手を起こす（タイマー）
    - 働き手は、柵とガラスの箱の中で働く。触ってよい棚だけが開いている（サンドボックス）
    - 箱にはメーターが付いていて、使いすぎたら止める（cgroup の上限）
    - 働き手が倒れたら、ベルを鳴らして人を呼ぶ（`OnFailure=`）
    - ロボットが止まっていた夜があれば、起きたあと 1 回だけ取り戻す（`Persistent=`）

    **例えが合わないところ：** ロボットは気を利かせません。ユニットファイルに書いたことだけをします。書かなければ、root で、上限なしで、黙って失敗します。

![夜の事務室で、懐中時計を持つ世話係のロボットが、月の時計の横に立つ。ひもの先の働き手は、柵とメーターとベルの付いたガラスの箱の中で書類を運ぶ](img/systemd.webp)
<p class="fig-caption">起こす・見張る・閉じこめる・知らせる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| systemd | 多くの Linux で、最初に動くプロセス（1 番）。ほかのプログラムを起こし、見張る |
| ユニット | systemd が扱うものの単位。`.service`（動かすもの）・`.timer`（いつ動かすか）など |
| `systemctl` | ユニットを動かす・止める・状態を見る道具。`journalctl` は記録（journal）を読む |
| cgroup | プロセスの集まりごとに、使ってよい量を決める Linux の仕組み（`A01-OS-002` のメモリの上限） |
| cron | 決まった時刻にコマンドを動かす、昔からの道具 |

### タイマーとサービス

| 書くこと | 意味（公式の説明より） |
|---|---|
| `OnCalendar=*-*-* 02:30:00` | 毎日 2 時半。書き方は `systemd.time` にある。`systemd-analyze calendar` で次の時刻を確かめられる |
| `Persistent=true` | 前に動いた時刻をディスクに残す。止まっていたあいだに 1 回でも動くはずだったなら、タイマーを入れたときにすぐ動かす |
| `RandomizedDelaySec=10min` | 0〜10 分のあいだで、ランダムにずらす。取り戻す 1 回も、このずらしを受ける |
| `Type=oneshot` | 動いて終わる仕事。この型では、始まるまでの時間の上限が、決めなければ無い |
| `Restart=` | 終わったら立ち上げ直す。立ち上げの回数の上限（決めなければ 10 秒に 5 回）にかかると止まる |
| `OnFailure=` | このユニットが失敗の状態になったときに動かすユニット |

### 守りの設定

| 書くこと | 意味 |
|---|---|
| `User=batch` | root ではない利用者で動かす |
| `MemoryMax=200M` | 上限を超えそうになると、ユニットの中で OOM killer が動く。公式は「最後の守り」として使うよう勧めている |
| `TimeoutStartSec=30min` | これより長くかかったら止める |
| `ProtectSystem=strict` | ファイルの木全体を読むだけにする（`/dev`・`/proc`・`/sys` を除く）。書く場所は `StateDirectory=` などで決める |
| `LoadCredential=db:/etc/uitho/db.secret` | 秘密をファイルで渡す。中身は、そのユニットの利用者（と root）だけが読める |
| `Environment=DB_PASSWORD=…` | 公式の説明では、環境変数は秘密を渡すのに向かない。D-Bus を通して、特権のない利用者にも見える |

!!! question "考えてみよう　`A01-OS-004-Q1`"

    - 山田さんのサービスは `Type=simple` で `Restart=always` です。仕事が 1 秒で正しく終わったら、systemd は次に何をすると思いますか。
    - 毎晩 2 時半に動く仕事で、パソコンが 3 晩止まっていました。起きたあと、何回動くのがよいですか。3 回ですか、1 回ですか、0 回ですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ユニットとタイマー | systemd が扱う単位。タイマーが、決まった時刻にサービスを起こす |
| <span class="term-star">★</span>リソースの上限 | `MemoryMax=`・`CPUQuota=`・`TimeoutStartSec=`。cgroup で、使ってよい量を決める |
| <span class="term-star">★</span>サンドボックス | `ProtectSystem=`・`PrivateTmp=` など。触ってよい場所と権限を絞る |
| ☆`Persistent=` | 止まっていたあいだに逃した回を、起きたあと 1 回だけ取り戻す |
| ☆資格情報（credential） | 秘密を、環境変数ではなくファイルで、そのユニットにだけ渡す仕組み |
| ☆exposure level | `systemd-analyze security` が示す 0〜10 の数。高いほど、守りが少ない |

## 実験室を用意しよう

systemd は、1 番のプロセスとして動く必要があります。そのため、この実験室のコンテナは `--privileged`（コンテナの守りをほとんど外す）で動かします。自分のパソコンの中だけで使い、終わったら消します。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
docker build -t uitho-systemd 02-os/04-systemd/lab
docker run -d --name uitho-systemd --privileged --cgroupns=private \
  --tmpfs /run --tmpfs /run/lock -v "$PWD/02-os/04-systemd:/work" uitho-systemd
docker exec uitho-systemd systemctl is-system-running      # running と出れば準備できた
```

## 自分で作ろう　`A01-OS-004-H1`

**作るファイル：** `02-os/04-systemd/oncalendar.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

標準の `calendar` と名前がぶつからないよう、この名前にします。

<!-- design:02-os/04-systemd/oncalendar.py -->
| 作るもの | すること |
|---|---|
| `parse_field(text, lo, hi)` | `*`・`5`・`1,15`・`1..5`・`0/15`・`8..18/5` を数の集合にする |
| `parse(spec)` | 曜日（`Mon..Fri`・`Sat,Sun`）・日付・時刻に分ける。`daily`・`weekly` などの短い書き方も |
| `next_elapse(spec, after)` | after より後で、最初に合う時刻。5 年先まで無ければ None |
| `iterations(spec, after, n)` | 次の n 回 |
| `missed(spec, last, now)`・`runs_at_boot(spec, last, now, persistent)` | 止まっていたあいだに逃した回数。起きたあとすぐ動く回数（Persistent なら 1、なければ 0） |
| `parse_line(line)` | `systemd-analyze calendar` の `Next elapse:` の行から時刻を取り出す |
<!-- /design -->

```bash
python check.py A01-OS-004-H1
docker exec uitho-systemd python3 /work/tools/compare_calendar.py   # systemd の答えと比べる
```

## 自分で作ろう　`A01-OS-004-H2`

**作るファイル：** `02-os/04-systemd/unitfile.py`（標準ライブラリだけ）

<!-- design:02-os/04-systemd/unitfile.py -->
| 作るもの | すること |
|---|---|
| `parse(text)`・`values`・`value` | セクションごとの (キー, 値) のリスト。`#`・`;` のコメント、行の終わりの `\` のつなぎ、空の代入（`Key=`）で消す |
| `to_bytes(text)`・`to_seconds(text)` | `200M` を 1024 倍ずつでバイトに、`5min 30s` を秒に。`infinity` は None |
| `audit(service_text, timer_text=None)` | 危ない書き方のコードを、決まった順に返す（`runs-as-root`・`restart-loop`・`secret-in-environment`・`no-memory-limit`・`not-persistent` など 13 個） |
| `render(spec)` | spec の辞書から、守りを固めた service と timer を作る。`audit` で問題が 0 個になること |
<!-- /design -->

```bash
python check.py A01-OS-004-H2
python 02-os/04-systemd/tools/make_units.py
docker exec uitho-systemd python3 /work/tools/lab.py      # 1 分ほどかかる
```

## 測ってみよう

`compare_calendar.py` では、12 個の書き方のすべてで、自分の計算と systemd 257 の答え（次の 3 回）が一致しました。

![タイマーがサービスを起こす。サービスは使ってよい量と触ってよい場所の中で動き、出力はjournalへ、失敗はnotifyへ知らせる](img/systemd-parts.svg)
<p class="fig-caption">cron は起こすだけ。systemd は、起こしたあとも見張る。</p>

![山田さんの案はrootで動き、再起動をくり返し、パスワードが見え、メモリも/etcも制限がない。守りを固めたユニットは、それぞれを止め、失敗を知らせ、逃した回を1回取り戻す](img/systemd-lab.svg)
<p class="fig-caption">同じ仕事でも、ユニットファイルの書き方で、こわれ方が変わる。</p>

山田さんの案で起きたこと：

- 正しく 1 秒で終わったのに、`Restart=always` で立ち上げ直しをくり返し、5 回目のあとに立ち上げの回数の上限にかかって「失敗」になった
- root でない利用者（`nobody`）が `systemctl show` で、DB のパスワードを読めた
- メモリを 306 MB まで使い続けた。終わらない仕事は、動き続けた。動いているあいだにもう一度 start しても、新しくは始まらなかった（次の晩の分が抜ける）
- root で動いているので、`/etc` にファイルを書けてしまった。失敗しても、誰にも知らせなかった
- `systemd-analyze security` は 9.6 UNSAFE

守りを固めたユニットで起きたこと：

- 利用者 batch（番号 996）で 1 回動いて終わった。パスワードは `systemctl show` に出ない
- メモリは 200 MB で OOM killer に止められ（`oom-kill`）、終わらない仕事は 5 秒で止められた（`timeout`）
- `/etc` には「Read-only file system」で書けなかった。失敗するたびに `notify@` が動いて知らせた
- `systemd-analyze security` は 1.5 OK

![パソコンが3晩止まっていたとき、Persistent=trueなら起きたあと1回だけ取り戻す。Persistentがなければ次の2時半まで待ち、3晩分が抜ける](img/systemd-persistent.svg)
<p class="fig-caption">取り戻すのは 1 回だけ。3 晩分をまとめて動かすのではない。</p>

- 前に動いたのが 2 日前だったことにして、タイマーを入れた。`Persistent=true` のユニットは、10 分以内のランダムな時刻に 1 回動く予定が入った
- 山田さんの案は、次の 2 時半まで動かない

!!! question "考えてみよう　`A01-OS-004-Q2`"

    - `Persistent=true` は、逃した 3 晩分を 1 回だけ取り戻します。集計の仕事が「どの日の分か」を正しく扱うには、仕事の側でどうすればよいですか。
    - `systemd-analyze security` が 1.5 になったら、この仕事は安全だと言えますか。

!!! info "現場では"

    毎晩の仕事は、cron から systemd のタイマーに移すことが増えています。上限・サンドボックス・失敗の知らせ・記録が、1 つのユニットファイルにまとまり、レビューできるからです。
    サンドボックスを強くしすぎると、仕事が必要なことまでできなくなります。1 つずつ足して、実験で確かめます。

## AIの仕事を確かめよう

```text
この Python のスクリプトを、毎晩 2 時半に動かす systemd のユニットを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 誰で動くか | `User=` か `DynamicUser=yes` があるか。root で動かしていないか |
| 型と立ち上げ直し | 毎晩の仕事なら `Type=oneshot`。`Restart=always` を付けていないか |
| 秘密 | `Environment=` にパスワードやトークンを書いていないか |
| 上限 | `MemoryMax=`・`TimeoutStartSec=` があるか |
| 確かめた跡 | `systemd-analyze verify`・`calendar`・`security` で確かめたか |

## レビューしよう　`A01-OS-004-R1`

山田さんのユニット：`02-os/04-systemd/review/yamada_units/nightly.service`・`nightly.timer`

- 問題を 9 つ以上挙げ、それぞれを、自分の `audit()` の結果と、`lab.py` の実験の結果で説明してください。
- 直したユニットを書き、`lab.py` で確かめてください。

## Claudeと答え合わせしよう

```text
A01-OS-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 毎晩の仕事は、タイマーと `Type=oneshot` のサービスで動かす。`Persistent=true` で、止まっていた夜を 1 回だけ取り戻す
    - 使ってよい量（`MemoryMax=`・`TimeoutStartSec=`）と、触ってよい場所（`ProtectSystem=strict` など）を書く
    - root で動かさない。秘密は環境変数ではなく `LoadCredential=` で渡す
    - 失敗は `OnFailure=` で知らせる。黙って失敗させない
    - `systemd-analyze` の calendar・verify・security で、書いたことを確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| コンテナがすぐ止まる | `--privileged --cgroupns=private --tmpfs /run` を付けたか |
| `import calendar` で変なエラー | 自分のファイルの名前が `calendar.py` になっていないか（標準のものとぶつかる） |
| `*:0/15` の答えが合わない | 時刻だけの書き方では、日付は毎日、秒は 0 になる |
| 行のつなぎで空白が 2 つになる | `\` を取ったあと、前の空白を削ってから 1 つ足しているか |
| `lab.py` が「ユニットがありません」 | 先にパソコンの側で `make_units.py` を動かしたか |

実験が終わったら、コンテナを消します。

```bash
docker rm -f uitho-systemd
```

!!! next "次のレベル"

    次の `A01-OS-005` では、共有フォルダの事故を防ぐ権限の設計（ACL・setgid・sudoers）を扱います。
