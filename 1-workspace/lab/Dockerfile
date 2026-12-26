# 上級編の「Linuxの実験室」（uitho-lab）
# 02章（システムコール・メモリ・I/O）、03章（パケット・遅延）、08章（コンテナの中身）で使う。
#   docker build -t uitho-lab 1-workspace/lab
#   docker run --rm -it uitho-lab
FROM python:3.14-slim-trixie

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      gcc libc6-dev make strace tcpdump iproute2 iputils-ping procps psmisc \
      jq curl dnsutils time sysstat less util-linux \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
CMD ["bash"]
