---
id: A01-START-002
title: 上級の道具をそろえる
level: 上級
area: 学習の始め方
required: true
time_min: 60
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  git: "2.54"
  docker: "29.10"
sources:
  - title: "Development Containers：Specification"
    url: "https://containers.dev/implementors/spec/"
  - title: "devcontainers/features：docker-outside-of-docker"
    url: "https://github.com/devcontainers/features/tree/main/src/docker-outside-of-docker"
  - title: "Python documentation：venv"
    url: "https://docs.python.org/3/library/venv.html"
---

# 上級の道具をそろえる

## このページでできるようになること

- 上級編を自分のパソコンに取ってきて、仮想環境を作れる
- 「Linuxの実験室」（`uitho-lab`）のイメージを作り、中でLinuxの道具を動かせる
- 道具のバージョンを調べるプログラムを自分で書き、足りない道具を見つけられる
- 開発環境を「コード」で決める方法（Dev Container）の良いところと注意点を説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `lab/Dockerfile` | 最初からある（Linuxの実験室の設計図） |
| `../.devcontainer/devcontainer.json` | 最初からある（Dev Containerの設定。リポジトリの一番上にある） |
| `00-start/02-tools/env_check.py` | 自分で作る（`A01-START-002-H1`） |

## 案件の場面

!!! case "Issue #1　「私のパソコンでは動くんですが」"

    **山田さんより：**
    北村さんに頼まれた性能の調査、私のMacでは動くのに、白石さんのLinuxでは `strace` がないと言われて止まりました。Windowsの人もいます。
    チーム全員が同じ道具で、同じ結果を出せるようにできませんか。

    **CTOの北村さんより：**
    テックリードの最初の仕事として、お願いします。「何がそろっていればよいか」を、人の記憶ではなく**コード**に残してください。

## まずイメージをつかもう

!!! analogy "例えると"

    チェーン店の厨房は、どの店でも**同じ設計図**から作ります。包丁やコンロの位置が同じなので、店員がどの店に行っても、同じ手順で同じ味を出せます。
    開発環境も同じです。「Pythonは3.14、Linuxの道具はこれ」と**設計図**（設定ファイル）に書いておけば、だれのパソコンでも同じ環境を作れます。

    **例えが合わないところ：** 厨房は一度作れば何年も同じですが、開発の道具は毎月のように新しい版が出ます。設計図は、ときどき書き直す必要があります。

![1枚の設計図から、まったく同じ作業台がいくつも組み立てられている様子](img/blueprint.webp)
<p class="fig-caption">1枚の設計図から、同じ作業台をいくつでも作れる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 仮想環境（venv） | プロジェクトごとに、Python の部品を分けて入れる箱 |
| Git のクローン | 共有のリポジトリを、手元へ丸ごと写す |
| コンテナ | 1 つのカーネルの上で、プロセスを区切って動かす。中身はイメージから作る |
| ターミナル | 文字で命令を打って、コンピュータを動かす画面 |
| バージョン | 道具の版の番号。版が違うと、結果やエラーが変わることがある |

### 上級で使う道具

上級では、ふだんの作業の道具に加えて、Linuxの中身を観察するための「実験室」を使います。

![上級編の道具の全体。ふだんの作業の環境と、Dockerで動かすLinuxの実験室](img/env-layers.svg)
<p class="fig-caption">あなたのパソコンの上に、2つの環境を用意します。どちらも設定ファイルから作れます。</p>

| 道具 | 何に使うか | 最低のバージョン |
|---|---|---|
| Python | 演習のほとんど | 3.14 |
| Git | 作業の記録、05章の中身の観察 | 2.40 |
| Docker | Linuxの実験室、データベース、コンテナの章 | 24.0 |
| Cコンパイラ（`cc`） | 01章で、CPUとメモリの速さを測る短いプログラム | 種類は問わない |
| Claude Code | 答え合わせと、「AIの仕事を確かめよう」 | 最新 |

### Linuxの実験室（uitho-lab）

02章のシステムコール、03章のパケット、08章のコンテナの中身は、**Linuxにしかない道具**で観察します。macOSやWindowsでも同じ手順にするため、Dockerの中のLinuxで試します。

```mermaid
flowchart TD
  D["lab/Dockerfile<br>設計図"] -- "docker build" --> I["uitho-lab<br>イメージ"]
  I -- "docker run" --> C1["コンテナ<br>strace で観察"]
  I -- "docker run" --> C2["コンテナ<br>tc で遅延を入れる"]
```

!!! info "現場では"

    「私のパソコンでは動く」問題は、どのチームでも起きます。原因は、道具のバージョン・OS・入っているライブラリの違いです。
    現場では、(1) 必要な道具とバージョンを**文書にする**、(2) それを**確かめるスクリプト**を置く、(3) 環境そのものを**コンテナで配る**、の順に強くしていきます。このページで、3つとも体験します。

### Dev Container：環境をコードで決める

**Dev Container**（開発用コンテナ）は、「開発するための環境」をコンテナとして決める仕組みです。リポジトリの`.devcontainer/devcontainer.json`に、使うイメージ・追加の道具・最初に実行するコマンドを書きます。VS Codeの拡張機能「Dev Containers」でフォルダを開くと、その設定どおりのコンテナが作られ、VS Codeがその中で動きます。

```json title="一般形"
{
  "name": "名前",
  "image": "もとにするイメージ",
  "features": { "部品の場所": { 設定 } },
  "postCreateCommand": "作ったあとに1回だけ実行するコマンド"
}
```

```json
{
  "name": "Ultimate IT Hands-on 上級編",
  "image": "mcr.microsoft.com/devcontainers/python:3.14",
  "features": {
    "ghcr.io/devcontainers/features/docker-outside-of-docker:1": { "moby": false }
  },
  "postCreateCommand": "pip install --user -r requirements.txt"
}
```

| 行 | 意味 |
|---|---|
| `image` | もとにするイメージ。Python 3.14とGitが入っている |
| `features` | 追加の部品。ここでは、コンテナの中から**パソコンのDocker**を使えるようにする |
| `postCreateCommand` | コンテナを作ったあとに1回だけ実行するコマンド |

![devcontainer.jsonから開発用のコンテナを作る。中で打ったdockerの命令はパソコンのDockerが受け、実験のコンテナを横に並べて動かす](img/devcontainer.svg)
<p class="fig-caption">「コンテナの中から docker を使う」は、パソコンの Docker を借りること。実験のコンテナは横に並ぶ。</p>

!!! warning "教材を作るときに、実際につまずいたこと"

    最初は `"moby": false` を書かずに試し、部品の取り付けに失敗しました。エラーには「`moby` はDebianのtrixieでは使えない」とありました。もとのイメージの版が上がると、部品の設定も変わることがあります。
    設定ファイルは「書けば必ず動く」ものではありません。**一度作って確かめる**ことが大事です。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Dev Container（開発用コンテナ） | 開発するための環境を、設定ファイルでコンテナとして決める仕組み |
| <span class="term-star">★</span>再現性（さいげんせい） | だれが・いつ・どこでやっても、同じ結果になること |
| ☆docker-outside-of-docker | コンテナの中から、外（パソコン）のDockerを使う方法 |

!!! question "考えてみよう　`A01-START-002-Q1`"

    Dev Containerを使うと、全員が同じ環境で作業できます。

    - 良いところを2つ書いてください。
    - 困ること・注意することを2つ書いてください（ヒント：パソコンの性能、ファイルの読み書きの速さ、慣れた道具）。
    - あなたがテックリードなら、チームにDev Containerを**必須**にしますか、**任意**にしますか。理由も書いてください。

## 動かしてみよう

### 1. Forkしてcloneし、仮想環境を作る

初級・中級と同じ手順です。ブラウザで<https://github.com/TakaraKagei/ultimate-it-hands-on-advanced>を開き、右上の「Fork」→「Create fork」を押します。続けて、自分のForkをcloneします。

```bash
cd ~
git clone https://github.com/<あなたのユーザー名>/ultimate-it-hands-on-advanced.git
cd ultimate-it-hands-on-advanced
git remote add upstream https://github.com/TakaraKagei/ultimate-it-hands-on-advanced.git
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**確認：** `cd 1-workspace && python check.py`で、使い方が表示されれば成功です。

### 2. Linuxの実験室を作る

```bash
cd ~/ultimate-it-hands-on-advanced
docker build -t uitho-lab 1-workspace/lab
```

初めてのときは、イメージを取ってくるので数分かかります。できたら、中でLinuxの道具を動かしてみます。

```bash
docker run --rm uitho-lab strace -c ls /
```

**確認：** 最後に、次のような表が出れば成功です（数は環境で違ってかまいません）。`ls`という1つのコマンドが、OSに160回以上も頼みごと（システムコール）をしていることが分かります。02章で詳しく読みます。

```text
------ ----------- ----------- --------- --------- ----------------
100.00    0.001023           6       165        23 total
```

### 3. （任意）Dev Containerで開く

VS Codeに拡張機能「Dev Containers」を入れ、リポジトリのフォルダを開くと、右下に「Reopen in Container」と出ます。押すと、設定どおりのコンテナが作られます（初回は数分かかります）。

Dev Containerの中では、仮想環境（`.venv`）は使いません。パッケージはコンテナの中のPythonに入っているので、`python check.py`をそのまま実行できます。

## 自分で書いてみよう　`A01-START-002-H1`

山田さんの困りごとを、スクリプトで解決します。必要な道具とバージョンを調べて、足りないものを知らせるプログラムを書きます。

```mermaid
flowchart TD
  A["各道具の --version を実行"] --> B["出力の文から<br>バージョンの数字を読み取る"]
  B --> C{"必要なバージョン<br>以上か？"}
  C -- "はい" --> D["問題なし"]
  C -- "いいえ" --> E["「古い」と知らせる"]
  A -- "道具がない" --> F["「見つかりません」と知らせる"]
```

**作るファイル：** `00-start/02-tools/env_check.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
mkdir -p 00-start/02-tools
touch 00-start/02-tools/env_check.py
```

<!-- design:00-start/02-tools/env_check.py -->
| 作るもの | すること |
|---|---|
| `parse_version(text)` | `"git version 2.54.0"` のような文から、最初の「数.数」または「数.数.数」を探し、`(2, 54, 0)` のような整数のタプルにして返す。見つからなければ `None` |
| `check(found, required)` | `found` は「道具の名前 → `--version`の出力の文（ない道具は `None`）」の辞書。`required` は「道具の名前 → 必要な最低のバージョン（タプル）」の辞書。問題の文（道具の名前を含める）のリストを返す。問題がなければ空のリスト |
| `main()` | `python3`・`git`・`docker`・`cc` の `--version` を実行して `check` に渡し、結果を表示する。問題があれば終了コード1を返す |

ヒント：

- 数字を探すには、正規表現 `re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text)` が使えます。`(?:...)?` の部分は、省略できるという意味です。
- バージョンは**文字ではなく数**として比べます。文字の `"2.9"` と `"2.40"` を比べると、`"2.9"` のほうが大きいことになってしまいます。タプルどうしなら `(2, 9) < (2, 40)` が正しく比べられます。
- 道具があるかは `shutil.which("docker")`、実行は `subprocess.run([...], capture_output=True, text=True)` で調べられます。
<!-- /design -->

```bash
python check.py A01-START-002-H1
```

動作確認に合格したら、自分のパソコンで実行してみましょう。

```bash
python 00-start/02-tools/env_check.py
```

```text
 python3: Python 3.14.6
     git: git version 2.54.0
  docker: Docker version 29.10.2, build 57d3ebd50e
      cc: Apple clang version 17.0.0 (clang-1700.6.4.2)

✓ 上級編の道具がそろっています
```

## AIの仕事を確かめよう

`env_check.py`を、Claude Codeに改良してもらいましょう。

```text
1-workspace/00-start/02-tools/env_check.py に、Node.js（22以上）の確認を足してください。
変更したら、何を変えたかと、どう確かめたかを教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 頼んだことだけを変えたか | `git diff`で、変わった行を全部読む。関係ない行が変わっていないか |
| 数として比べているか | `node --version`の出力は`v26.13.0`のように`v`で始まる。`parse_version`で正しく読めるか、自分で試す |
| 動作確認が通るか | `python check.py A01-START-002-H1`がまだ合格するか |
| ないときの表示 | 道具を探す場所（`PATH`）をしぼって実行し（例：`env PATH=/usr/bin:/bin ../.venv/bin/python 00-start/02-tools/env_check.py`）、「見つかりません」と出るか |

採用するか、直してもらうか、やめるかを決め、理由をノートに書きましょう。

## Claudeと答え合わせしよう

```text
A01-START-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 「何がそろっていればよいか」は、人の記憶ではなく、文書・スクリプト・設定ファイルに残す
    - Linuxにしかない道具は、Dockerの中のLinux（`uitho-lab`）で試す
    - バージョンは文字ではなく数として比べる
    - 設定ファイルは、一度作って確かめるまで「動く」とは言えない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `docker build`で「DEPRECATED: The legacy builder…」と出る | 注意の表示で、イメージは作られる。気になる人は、Docker Desktopを使うか、buildxを入れる |
| `Cannot connect to the Docker daemon` | Docker Desktopか`colima start`で、Dockerを起動したか |
| `strace: ptrace(PTRACE_TRACEME, ...): Operation not permitted` | 古いDockerでは制限されることがある。`docker run --cap-add SYS_PTRACE ...`で試す |
| Dev Containerで「Feature … failed to install」 | エラーの直前の行を読む。もとのイメージの版と、部品の設定が合っているか |
| `parse_version("jq-1.7")`が`None`になる | 「数.数.数」だけを探していないか。3つ目の数はなくてもよい |

## 片付け

実験室のイメージは、上級編の多くの章で使うので、残しておきます。消したいときは`docker rmi uitho-lab`で消せます（またいつでも作れます）。

!!! next "次のレベル"

    大きなチームでは、開発環境そのものをクラウドに置く方法（クラウドの開発環境）や、OSのレベルから環境をコードで決める方法（Nixなど）も使われます。
