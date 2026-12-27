# 権限の実験室（A01-OS-005）。ACL と sudo が使える。
#   docker build -t uitho-perms 02-os/05-perms/lab
#   docker run --rm -it -v "$PWD/02-os/05-perms:/work" uitho-perms
FROM debian:trixie-slim

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      acl sudo python3 less \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd data && groupadd store \
 && useradd -m -s /bin/bash -G data suzuki \
 && useradd -m -s /bin/bash -G data yamada \
 && useradd -m -s /bin/bash -G store tanaka \
 && useradd -m -s /bin/bash kuroda \
 && printf '#!/bin/sh\necho "(実験用の代わり) systemctl $*"\n' > /usr/bin/systemctl \
 && printf '#!/bin/sh\necho "(実験用の代わり) journalctl $*"\n' > /usr/bin/journalctl \
 && chmod 755 /usr/bin/systemctl /usr/bin/journalctl \
 && mkdir -p /srv/scripts && printf '#!/bin/sh\necho backup\n' > /srv/scripts/backup.sh \
 && chown root:store /srv/scripts/backup.sh && chmod 775 /srv/scripts/backup.sh

WORKDIR /work
CMD ["bash"]
