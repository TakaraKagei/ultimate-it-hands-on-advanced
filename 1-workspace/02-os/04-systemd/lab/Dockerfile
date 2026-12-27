# systemd が動く実験室（A01-OS-004）。systemd を 1 番のプロセスとして動かす。
#   docker build -t uitho-systemd 02-os/04-systemd/lab
#   docker run -d --name uitho-systemd --privileged --cgroupns=private \
#     --tmpfs /run --tmpfs /run/lock -v "$PWD/02-os/04-systemd:/work" uitho-systemd
#   docker exec -it uitho-systemd bash
FROM debian:trixie-slim

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      systemd systemd-sysv dbus python3 procps less tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && systemctl mask systemd-logind.service getty.target console-getty.service \
      systemd-udevd.service systemd-udev-trigger.service systemd-firstboot.service \
      systemd-modules-load.service \
 && ln -sf /usr/share/zoneinfo/Asia/Tokyo /etc/localtime && echo Asia/Tokyo > /etc/timezone \
 && useradd --system --no-create-home --shell /usr/sbin/nologin batch

STOPSIGNAL SIGRTMIN+3
WORKDIR /work
CMD ["/sbin/init"]
