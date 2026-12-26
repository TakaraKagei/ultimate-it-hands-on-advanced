# Ultimate IT Hands-on 上級編

[初級編](https://github.com/TakaraKagei/ultimate-it-hands-on)・[中級編](https://github.com/TakaraKagei/ultimate-it-hands-on-intermediate)の次に進む、オープンな実践教材です（制作中）。**要件に応じてシステムを設計し、性能・可用性・セキュリティ・費用を考えて改善できる**ようになることを目指します。

- 理念は「**自分で触る**（中身を小さく作る・測る）」「**考える**（比べて選び、理由を書く）」「**AIが何をやっているかを理解する**（AIの中身を作る・AIの仕事を確かめる）」の3つです。
- 架空のカフェチェーン「こもれび珈琲」（全国120店舗）の案件を通して、テックリードの立場で学びます。
- 図をたくさん使います。仕組みの図・測った結果のグラフ・流れの図に加え、画像生成AIで作ったイメージ図もあります（使ったプロンプトはすべて公開）。
- 答え合わせは、Claude Code との対話で行います（Claudeの有料プランが必要です）。
- 教材サイト：<https://takarakagei.github.io/ultimate-it-hands-on-advanced/>

## はじめ方

詳しい手順は、教材の「[00 上級の始め方](2-materials/lessons/advanced/00-start/index.md)」にあります。

まず、ブラウザでこのリポジトリをForkします（コマンドではなく、GitHubの画面で行います）。

1. <https://github.com/TakaraKagei/ultimate-it-hands-on-advanced> を開く。
2. 右上の「Fork」ボタンを押し、「Create fork」を押す。
3. ページ左上が「あなたのユーザー名 / ultimate-it-hands-on-advanced」になれば、Forkできている。

続けて、ターミナルで次を実行します。

```bash
# 1. 自分のFork（元のリポジトリではない）をcloneし、元の教材を upstream として登録する
git clone https://github.com/<あなたのユーザー名>/ultimate-it-hands-on-advanced.git
cd ultimate-it-hands-on-advanced
git remote add upstream https://github.com/TakaraKagei/ultimate-it-hands-on-advanced.git

# 2. 仮想環境を作り、必要なパッケージを入れる
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. 作業フォルダをVS Codeで開く（ここでファイルを作っていく）
code 1-workspace

# 4. 演習の動作確認（作業フォルダの中で）
cd 1-workspace
python check.py A01-START-003-H1
```

## フォルダ構成

初級・中級と同じく、大きく3つに分かれています。学習者が触るのは、基本的に`1-workspace`だけです。

| パス | 内容 | 学習者は |
|---|---|---|
| [`1-workspace/`](1-workspace/) | **作業フォルダ**。自分でフォルダとファイルを作り、コードを書く場所。演習で使うデータと、動作確認の入口`check.py`、自分だけのノート`progress/`がある | VS Codeで開いて作業する |
| `2-materials/` | **教材**。`lessons/`（教材サイトの本文）、`answers/`（模範解答と答え合わせの観点）、`checks/`（動作確認のテスト）、`tools/`（検査スクリプト） | 教材サイトで読む（直接開かなくてよい） |
| `3-documents/` | **設計資料**。方針は [`3-documents/DECISIONS.md`](3-documents/DECISIONS.md) | 読まなくてよい |
| `.claude/` | Claude Code の設定（先生役 `tutor`、制作用 `authoring`） | — |

## 参加する

誤りの報告や改善の提案は [CONTRIBUTING.md](.github/CONTRIBUTING.md) をご覧ください。

## ライセンス

- 教材の文章・図：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)（[LICENSE-CONTENT](LICENSE-CONTENT)）
- コード（演習コード・スクリプト・サイト設定など）：[MIT](LICENSE)

作者名（TakaraKagei）とライセンスを表示すれば、改変・再配布・商用利用を含めて自由に使えます。

登場する会社・人物（こもれび珈琲など）は架空のもので、実在のものとは関係ありません。
