"""失敗の知らせ（作り物）。OnFailure= から呼ばれ、失敗したユニットの名前を記録する。"""

import sys
import time
from pathlib import Path

unit = sys.argv[1] if len(sys.argv) > 1 else "?"
Path("/var/lib/uitho-alerts").mkdir(exist_ok=True)
with open("/var/lib/uitho-alerts/alerts.log", "a") as f:
    f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {unit} が失敗しました\n")
print(f"notify: {unit} が失敗しました。担当者に知らせます", flush=True)
