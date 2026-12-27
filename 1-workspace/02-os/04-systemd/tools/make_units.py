"""自分の unitfile.py の render() で、毎晩の集計のユニットを作り、out/units/ に書く。

    python 02-os/04-systemd/tools/make_units.py
"""

import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import unitfile  # noqa: E402

SPEC = {
    "description": "Nightly sales report",
    "user": "batch",
    "exec": "/usr/bin/python3 /work/jobs/nightly.py",
    "calendar": "*-*-* 02:30:00",
    "credentials": {"db": "/etc/uitho/db.secret"},
    "state_dir": "uitho",
    "memory_max": "200M",
    "cpu_quota": "50%",
    "timeout": "30min",
    "randomized_delay": "10min",
}

service, timer = unitfile.render(SPEC)
out = L / "out" / "units"
out.mkdir(parents=True, exist_ok=True)
(out / "nightly.service").write_text(service)
(out / "nightly.timer").write_text(timer)
problems = unitfile.audit(service, timer)
print(f"{out} に nightly.service と nightly.timer を書きました")
print("自分の audit() の結果：" + ("問題なし" if not problems else "、".join(problems)))
yamada = L / "review" / "yamada_units"
print("山田さんの案：" + "、".join(unitfile.audit((yamada / "nightly.service").read_text(), (yamada / "nightly.timer").read_text())))
