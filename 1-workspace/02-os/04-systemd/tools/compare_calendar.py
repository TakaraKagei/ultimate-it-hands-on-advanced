"""実験室の中で動かす。自分の oncalendar.py の答えと、systemd-analyze calendar の答えを比べる。

    docker exec uitho-systemd python3 /work/tools/compare_calendar.py
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import oncalendar as mycal  # noqa: E402

EXPRS = ["daily", "hourly", "weekly", "monthly", "*-*-* 02:30:00", "Mon..Fri *-*-* 02:30", "Sat,Sun 10:00",
         "*:0/15", "*-*-01 03:00", "*-12-25 09:00", "Mon *-*-1..7 04:00", "*-*-* 08..18:00/30"]
BASE = datetime(2026, 12, 27, 10, 30, 0)

ok = 0
for e in EXPRS:
    res = subprocess.run(["systemd-analyze", "calendar", e, "--iterations=3", f"--base-time={BASE:%Y-%m-%d %H:%M:%S}"],
                         capture_output=True, text=True)
    sysd = [mycal.parse_line(line) for line in res.stdout.splitlines() if "Next elapse:" in line or "Iteration #" in line]
    mine = mycal.iterations(e, BASE, 3)
    same = sysd == mine
    ok += same
    print(f"{'✅' if same else '❌'} {e:<24} systemd: {', '.join(f'{t:%m/%d %a %H:%M}' for t in sysd)}"
          + ("" if same else f"\n   {'':<24} 自分:    {', '.join(f'{t:%m/%d %a %H:%M}' for t in mine)}"))
print(f"\n{ok} / {len(EXPRS)} が一致しました（基準の時刻：{BASE:%Y-%m-%d %H:%M}）")
