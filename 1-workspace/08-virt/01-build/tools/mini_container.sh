#!/bin/sh
# 名前空間・overlayfs・cgroup だけで、小さなコンテナを手で組み立てる（08-01）。
# Linux の実験室の中で、root で動かす：
#   docker run --rm -it --privileged -v "$PWD/1-workspace:/work" uitho-lab sh /work/08-virt/01-build/tools/mini_container.sh
# 引数を付けると、コンテナの中でそのコマンドを動かす（なければ sh）。
set -eu
R=/ctr

# 1. ファイルシステム：実験室の / を下の層にし、書きこみは tmpfs の上の層へ（overlayfs）
mkdir -p $R
mount -t tmpfs -o size=200m tmpfs $R
mkdir $R/upper $R/work $R/root
mount -t overlay overlay -o lowerdir=/,upperdir=$R/upper,workdir=$R/work $R/root

# 2. 使える量：cgroup v2（いまのプロセスを init に移してから、子に制御を渡す）
CG=/sys/fs/cgroup
mkdir -p $CG/init $CG/box
for p in $(cat $CG/cgroup.procs); do echo "$p" > $CG/init/cgroup.procs 2>/dev/null || true; done
echo "+memory +cpu +pids" > $CG/cgroup.subtree_control
echo 64M > $CG/box/memory.max
echo "20000 100000" > $CG/box/cpu.max
echo 32 > $CG/box/pids.max
echo $$ > $CG/box/cgroup.procs

# 3. 見える範囲：名前空間を分け、新しい / に入る
echo "--- コンテナを始めます（メモリ 64MB・CPU 0.2・プロセス 32）"
unshare --pid --fork --uts --net --ipc --mount --cgroup --mount-proc=$R/root/proc \
  chroot $R/root /bin/sh -c 'hostname komorebi-box; cd /; exec "$@"' sh "${@:-sh}"
status=$?

echo "--- コンテナが終わりました。上の層に残ったもの："
(cd $R/upper && find . -mindepth 1 -maxdepth 2 | head -20)
exit $status
