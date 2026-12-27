# 共有フォルダと sudo の案（山田）

先週、鈴木さんが作ったレポートを、山田が開けない事故がありました。店長の田中さんが、ほかの人のファイルを消してしまう事故もありました。
次のようにします。

1. 共有フォルダ `/srv/shared/reports` は、誰でも読み書きできるように `chmod -R 777` にする。
2. 新しく作ったファイルのグループは、作った人のグループのままでよい。
3. 店長の田中さんにも読ませたいので、`setfacl -m u:tanaka:r-x /srv/shared/reports` だけを実行する。
4. 秘密が漏れないように、みんなの umask を 077 にする。
5. 山田は管理を全部するので、`yamada ALL=(ALL) NOPASSWD: ALL` にする（`review/yamada_sudoers`）。
6. データの係（`%data`）には、ログを読むために `less`、ファイルを探すために `find` を root で使わせる。
7. 毎晩の集計を動かし直せるように、`/usr/bin/systemctl * nightly*` を許す。
8. 店の係（`%store`）は、`/srv/scripts/backup.sh` を root で動かせる。このスクリプトは店の係が自分で直せるように、グループ store で書けるようにする。
9. sudoers は、急ぐときは vim で `/etc/sudoers` を直接直す。
