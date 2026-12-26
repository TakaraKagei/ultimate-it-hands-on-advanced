# Linuxの実験室（uitho-lab）

上級編で、Linuxの中身を観察するためのコンテナです。作り方と使い方は、教材の `A01-START-002` にあります。

```bash
cd ~/ultimate-it-hands-on-advanced
docker build -t uitho-lab 1-workspace/lab
docker run --rm -it -v "$PWD/1-workspace:/work" uitho-lab
```
