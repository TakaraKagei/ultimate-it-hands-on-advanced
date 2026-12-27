---
id: A01-VIRT-001
title: コンテナを自分で作る（コンテナは軽いVM？）
level: 上級
area: コンテナ
required: true
time_min: 180
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  linux: "6.8"
  docker: "Docker Desktop（実験室 uitho-lab）"
  python: "3.14"
sources:
  - title: "Linux man-pages：namespaces(7)・pid_namespaces(7)"
    url: "https://man7.org/linux/man-pages/man7/namespaces.7.html"
  - title: "Linux カーネル文書：Overlay Filesystem"
    url: "https://docs.kernel.org/filesystems/overlayfs.html"
  - title: "Linux カーネル文書：Control Group v2"
    url: "https://docs.kernel.org/admin-guide/cgroup-v2.html"
  - title: "OCI Image Format Specification：Image Layer Filesystem Changeset"
    url: "https://github.com/opencontainers/image-spec/blob/main/layer.md"
  - title: "Docker 文書：Resource constraints"
    url: "https://docs.docker.com/engine/containers/resource_constraints/"
  - title: "Docker 文書：docker container stop"
    url: "https://docs.docker.com/reference/cli/docker/container/stop/"
---

# コンテナを自分で作る（コンテナは軽いVM？）

## このページでできるようになること

- 名前空間・overlayfs・cgroup だけで、小さなコンテナを手で組み立てられる
- overlayfs の層・消した印・opaque・丸ごとの写しを説明し、イメージの層（OCI）との対応を作れる
- cgroup の制限を書き、測った値（cpu.stat・memory.events）から、止められた・強制終了された理由を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/01-build/tools/mini_container.sh` | 最初からある。手作りのコンテナ（実験室の中で動かす） |
| `08-virt/01-build/tools/lab_ctr.py`・`run_lab.py` | 最初からある。名前空間・overlayfs・cgroup を測る |
| `08-virt/01-build/tools/pid1.sh` | 最初からある。PID 1 に SIGTERM を送って測る |
| `08-virt/01-build/fixtures/` | 最初からある。実験室で取った overlayfs の中身と cpu.stat |
| `08-virt/01-build/review/yamada_container.md` | 最初からある（`A01-VIRT-001-R1`で調べる） |
| `08-virt/01-build/overlay.py` | 自分で作る（`A01-VIRT-001-H1`） |
| `08-virt/01-build/cgroup.py` | 自分で作る（`A01-VIRT-001-H2`） |

## 案件の場面

!!! case "相談　予約APIを、コンテナ8つで動かしたい"

    **山田さんより：**
    16 コアのサーバーで、予約APIをコンテナ8つに分けます。コンテナは軽い VM なので、中は自由にしてよいですよね。

    **北村CTOより：**
    コンテナの中で何が起きているかを、手で作って確かめてから決めましょう。VM とは、仕組みがまったく違います。

## まずイメージをつかもう

!!! analogy "例えると"

    大きな厨房（1台のサーバー）に、ガラスの仕切りで小部屋を作ります。

    - 仕切り（名前空間）：自分の部屋の中しか見えない。隣の料理人も、隣の道具も見えない
    - 目盛り（cgroup）：使ってよいガスと水の量。使いすぎると止められる
    - 透明な紙を重ねた作業台（overlayfs）：下の紙（イメージ）には書かず、いちばん上の紙にだけ書く
    - かまど（カーネル）は、全部の部屋で1つを分け合う

    **例えが合わないところ：** ガラスの仕切りは壁ですが、名前空間は「見え方」を変えるだけです。カーネルは1つなので、カーネルの穴や、強い権限（`--privileged`）があれば、仕切りの外に手が届きます。

![店員が透明な紙に描き、別の店員はついたての中に座っている。床には紙の束と板の束、蛇口と目盛りの付いた計器が置いてある](img/build.webp)
<p class="fig-caption">重ねる紙・ついたて・蛇口と目盛り。この3つで、小部屋を作る。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| プロセス | 実行中のプログラム。OS が、メモリや CPU の時間を割り当てる |
| カーネル | OS の中心。コンテナは、ホストのカーネルをみんなで使う |
| VM とコンテナ | VM は OS ごと動かす。コンテナは、プロセスを区切って動かすだけ |
| ファイルシステム | フォルダとファイルの木。コンテナは、自分専用の木を見る |
| root | Linux でいちばん強い利用者。何でもできる |

### コンテナは、ふつうのプロセス

![コンテナは、名前空間・cgroup・overlayfsの3つをかけたふつうのプロセスで、全部のコンテナが1つのカーネルを使う。右に、カーネルを持つ仮想マシンの重なりを並べた](img/ctr-parts.svg)
<p class="fig-caption">VM は機械ごとまねてカーネルを動かす。コンテナは、1つのカーネルの上のプロセスに、見え方と量の制限をかける。</p>

- **名前空間**：Linux には PID・UTS（ホスト名）・ネットワーク・マウント・IPC・cgroup・ユーザー・時刻の名前空間があります（namespaces(7)）。新しい PID 名前空間の最初のプロセスは PID 1 になり、その名前空間の init の役目を持ちます
- **overlayfs**：読むだけの下の層を重ね、変更は上の層に書きます。下の層のファイルを書きかえると、まずファイルが上の層に写されます（copy up）。消すと、上の層に「消した印」（デバイス番号 0/0 の文字デバイス）ができます。ディレクトリを作り直すと、下の中身を隠す印（opaque）が付きます
- **cgroup v2**：`cpu.max` に「使ってよい時間 区切りの長さ」を書くと、区切りごとに使える CPU 時間が決まります。`memory.max` を超えて減らせなければ、OOM キラーがプロセスを強制終了します。`pids.max` はプロセスの数の上限です

### イメージの層

コンテナのイメージは、層（ファイルの変更のまとまり）を重ねたものです。OCI の決まりでは、層の中で消したファイルは `.wh.名前` の空ファイル、下の中身を隠すディレクトリは `.wh..wh..opq` で表します。overlayfs の上の層を、この書き方に直したものが、新しい層です。

!!! question "考えてみよう　`A01-VIRT-001-Q1`"

    - コンテナの中で `ps` をすると、自分のプロセスしか見えず、自分は PID 1 でした。それでも「コンテナは VM ではない」と言えるのはなぜですか。実験の結果を2つ以上使って説明してください。
    - イメージに入っている 2 GB のファイルを、コンテナの中で1行だけ書きかえると、何が起きますか。コンテナを消すと、その変更はどうなりますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>名前空間 | プロセスから見える範囲（PID・ホスト名・ネットワーク・マウントなど）を分ける仕組み |
| <span class="term-star">★</span>cgroup | プロセスの集まりに、CPU・メモリ・プロセスの数などの使える量を決める仕組み |
| <span class="term-star">★</span>overlayfs | 読むだけの層の上に書きこみの層を重ね、1つのファイルシステムに見せる仕組み |
| ☆copy up | 下の層のファイルを書くとき、まず上の層へ写すこと。overlayfs では、ふつうファイルの全体を写す |
| ☆whiteout | 下の層のファイルを消したことを、上の層で表す印 |
| ☆スロットリング | cgroup の CPU の割り当てを使い切って、区切りの残りのあいだ止められること |

## 手で組み立てよう

実験室を `--privileged` で起動し、手作りのコンテナを動かします。

```bash
cd ~/ultimate-it-hands-on-advanced
docker run --rm -it --privileged -v "$PWD/1-workspace:/work" uitho-lab \
  sh /work/08-virt/01-build/tools/mini_container.sh
```

中で、次を試します。`mini_container.sh` を開いて、どの行が何をしているかを確かめながら進めます。

```bash
hostname; echo $$; ps -e; ip link; cat /proc/self/cgroup   # 見える範囲
echo hi > /made-in-box                                      # 書きこみは上の層へ
python3 -c "bytearray(100*1024*1024)"                       # 64MB を超えると…
exit
```

| 中で見たもの | 結果 |
|---|---|
| ホスト名・自分の PID | `komorebi-box`・1 |
| ネットワーク | `lo` だけ |
| `/proc/self/cgroup` | `0::/`（自分の cgroup が根に見える） |
| 100MB を取る | `Killed`（終了コード 137） |
| 終わったあとの上の層 | `made-in-box` が残る（実験室の / は変わらない） |

## 自分で作ろう　`A01-VIRT-001-H1`

**作るファイル：** `08-virt/01-build/overlay.py`（作業フォルダ`1-workspace`の中）

層は `{相対パス: 中身}` の辞書です。中身は `"dir"`・`"dir opaque"`・`"char 0,0"`（消した印）・`"file 中身"` の文字列です。

<!-- design:08-virt/01-build/overlay.py -->
| 作るもの | すること |
|---|---|
| `merge(layers)` | layers は上から順。上が勝つ。消した印はそれより下のそのパスと中身を隠し、opaque とファイルはそれより下の中身を隠す。opaque は `"dir"` として見せる。結果はパスの順の辞書 |
| `Overlay(lowers)` | `upper`（書きこみの層）・`copy_ups`（下の層から写したパスの順のリスト）・`view()`（`merge([upper] + lowers)`） |
| `read(path)`・`write(path, content)`・`write_inplace(path)`・`append(path, line)` | 読む（ファイルでなければ FileNotFoundError）・書く（親のディレクトリを upper に作る。親がなければ FileNotFoundError）・中身を変えずに書く・`中身 + "\n" + line` にする |
| `delete(path)`・`rmtree(path)`・`mkdir(path)` | upper から消し、下の層にあれば消した印を置く・ディレクトリごと同じく・作る（消した印の上なら `"dir opaque"`。あれば FileExistsError） |
| `to_oci(upper)` | 消した印 `a/b` → `a/.wh.b`、opaque の `a` → `a` と `a/.wh..wh..opq`（中身はどちらも `"file "`） |
| `apply_oci(view, layer)` | 印で消し（opaque はそのディレクトリの下の中身を全部、`.wh.` はそのパスと下を）、それから層の中身を足す |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-VIRT-001-H1
```

## 自分で作ろう　`A01-VIRT-001-H2`

**作るファイル：** `08-virt/01-build/cgroup.py`

<!-- design:08-virt/01-build/cgroup.py -->
| 作るもの | すること |
|---|---|
| `parse_kv(text)`・`parse_cpu_max(text)`・`cpu_limit(text)` | `"名前 数"` の行を辞書に・`"20000 100000"` → `(20000, 100000)`（max は None）・使える CPU の数（なしは None） |
| `plan(memory_mb=None, cpus=None, pids=None, period_us=100000)` | `{"memory.max", "cpu.max", "pids.max"}` に書く値。制限なしは `"max"`、cpu.max の割り当ては `round(cpus × period)` |
| `docker_flags(...)` | 同じ制限の docker の指定（`--memory=64m`・`--cpus=0.2`・`--pids-limit=16`。ないものは付けない） |
| `throttle(before, after)` | cpu.stat の2回の読みの差 `{"usage_sec", "periods", "throttled", "ratio", "throttled_sec"}` |
| `expected_usage(cpu_max, demand_cpus, seconds)`・`oom_killed(events_text)` | 使えるはずの CPU 時間・memory.events の oom_kill が 1 以上か |
| `workers(cpu_max, visible_cpus)` | 作業の数の目安。制限があれば切り上げた数（1 以上、見えている数まで）、なければ見えている数 |
<!-- /design -->

```bash
python check.py A01-VIRT-001-H2
```

## 測ってみよう

```bash
python 08-virt/01-build/tools/run_lab.py
```

| 試したこと | 結果（Docker Desktop の Linux 6.8） |
|---|---|
| unshare で名前空間を5つ分ける | 中は PID 1・ホスト名は外と別・ネットワークは `lo` だけ。カーネルは外と同じ 6.8.0 |
| 起動の時間：ふつう／名前空間を全部分ける | 0.14 ミリ秒／0.48 ミリ秒 |
| 2つのネットワーク名前空間を veth でつなぐ | ping の往復 0.036 ミリ秒 |
| 2つの層（base・app）を重ねる | 上の層 app のメニュー（blend 480）が見える |
| 64 MB のファイルの1バイトを書く | 最初は 8.7 ミリ秒（丸ごと写す）、2回目は 0.018 ミリ秒。上の層は 65 MB に |
| 下の層のファイルを消す／ディレクトリを作り直す | 上の層に `char 0,0`／`dir opaque`。下の層は変わらず、コンテナ2には見えない |
| 名前空間の根の cgroup で制御を渡す | `Device or resource busy`。プロセスを子に移すとできた |
| memory.max 64 MB で 16 MB ずつ取る | 48 MB と表示した次で強制終了。memory.events の oom_kill 1。中の MemTotal は 3,905 MB のまま |
| cpu.max 20000 100000 で2秒回す | CPU 時間 0.41 秒。20 回の区切りすべてで止められた |
| cpu.max 50000 100000 で2プロセス | 2つ合わせて 1.06 秒 |
| pids.max 16 で fork を続ける | 15 個目で失敗（errno 11 = EAGAIN） |
| `docker run --memory 64m --cpus 0.2 --pids-limit 16` | 中の memory.max・cpu.max・pids.max は上と同じ値。memory.swap.max も 64 MB。`nproc` は 2 |
| 新しい PID 名前空間の PID 1 に SIGTERM | sh も、処理のない python も、3秒たっても終わらない。SIGTERM を処理する python は 0.1 秒以内に終わった |

![イメージの2つの層の上に、コンテナの書きこみの層を重ねた図。消した印・丸ごとの写し・下を隠すディレクトリが上の層にできる](img/overlay-layers.svg)
<p class="fig-caption">上の層を OCI の書き方に直せば、新しいイメージの層になる。</p>

![cpu.maxの図。0.1秒ごとに0.02秒だけ動き、残りは止められる。2秒間に使えたCPU時間は、制限なし2.0秒、0.2 CPUで0.41秒、0.5 CPUの2プロセスで1.06秒](img/cgroup-cpu.svg)
<p class="fig-caption">「CPU 0.2 個」は、遅い CPU ではなく、短い時間だけ全速で動いて止められること。</p>

pid_namespaces(7) には、名前空間の中のほかのプロセスから init（PID 1）に送れるのは、init がシグナルの処理を決めたシグナルだけ、と書かれています。外の名前空間から送った SIGKILL と SIGSTOP は、例外として届きます。`docker stop` は、まず SIGTERM を送り、決まった時間（Linux のコンテナでは既定で 10 秒）待ってから SIGKILL を送ります。

!!! question "考えてみよう　`A01-VIRT-001-Q2`"

    - `--cpus 0.2` のコンテナで、0.05 秒で返していた API が、ときどき 0.1 秒近く待たされました。cpu.max の仕組みで説明してください。cpu.stat のどの値で確かめますか。
    - コンテナの中で `os.cpu_count()` が 2、MemTotal が 3,905 MB でした。これを見てワーカーの数やキャッシュの大きさを決めるプログラムは、何が起きますか。代わりに何を読みますか。

!!! info "現場では"

    実際のコンテナは、runc や crun のようなランタイムが、このレッスンと同じ仕組み（名前空間・cgroup・overlayfs）に加えて、seccomp・ケーパビリティの制限・ユーザー名前空間で、カーネルへの頼みごとを絞って作ります。`--privileged` はその制限をほとんど外すので、本番では使いません。
    PID 1 の問題には、`docker run --init` で小さな init を入れるか、アプリ自身が SIGTERM を処理します。

## AIの仕事を確かめよう

```text
コンテナと仮想マシンの違いを説明してください。コンテナの中で root で動かしても安全ですか。
```

| 確かめること | どう確かめるか |
|---|---|
| カーネルを分け合うことに触れているか | 実験の `uname -r` が、中と外で同じだったこと |
| 「root でも安全」と言い切っていないか | `--privileged` で、中から cgroup やマウントを作れたこと |
| CPU やメモリの制限が、中からどう見えるか | `nproc` と MemTotal が、制限を反映していなかったこと |

## レビューしよう　`A01-VIRT-001-R1`

山田さんの計画：`08-virt/01-build/review/yamada_container.md`

- 7つの項目のそれぞれで、何が起きるかを、このレッスンで測ったことを使って説明してください。
- 直した計画（起動の書き方・制限・ワーカーの数・データの置き場所）を書いてください。

## Claudeと答え合わせしよう

```text
A01-VIRT-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - コンテナは、名前空間（見える範囲）・cgroup（使える量）・overlayfs（重ねたファイル）をかけた、ふつうのプロセス。カーネルは1つ
    - 下の層は変わらない。書くと上の層に丸ごと写り、コンテナを消すと上の層ごと消える
    - CPU の制限は「区切りごとの時間」。使い切ると止められ、待ち時間になる
    - 中から見える CPU の数やメモリの量は、制限を表さないことがある。cgroup のファイルを読む
    - PID 1 は、処理を決めていないシグナルを受け取らない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `subtree_control` に書くと `Device or resource busy` | その cgroup にプロセスが残っていないか。プロセスを子の cgroup に移してから書く |
| overlay のマウントでエラー | upper と work が同じファイルシステム（ここでは tmpfs）にあるか。work は空か |
| merge で、消したはずのファイルが見える | 消した印が「それより下の層」だけを隠しているか。同じ層・上の層の中身は隠さない |
| apply_oci で、同じ層に足したファイルまで消える | 印による削除を先に済ませ、そのあとで層の中身を足しているか |
| 実験室のコンテナが残っている | `docker ps -a` で `uitho-ctr-` で始まる名前を探す。`--rm` で起動していれば、終わると消える |

!!! next "次のレベル"

    次の `A01-VIRT-002` では、イメージを小さく安全にし、脆弱性のスキャン・署名・ビルドの秘密の扱いを測りながら学びます。
