#!/bin/sh
# 山田さんのリリースの手順（毎月、手で動かしている）
set -e
VERSION=$(cat VERSION)                     # 例：1.4.0（毎回、手で書きかえる）
python -m build                            # 作業フォルダの今の中身から作る
git tag -f "v$VERSION"                     # 失敗したら、同じ番号でやり直せるように -f
git push -f origin "v$VERSION"
git log --oneline -20 > RELEASE_NOTES.txt  # 直近20個のコミットをそのままノートに
echo "v$VERSION をリリースしました"
