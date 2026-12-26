"""zone.json の1つのレコードを書きかえる（権威サーバーは、次の問い合わせから新しい中身で答える）。

    python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.9 [TTL]
    python3 tools/set_record.py zone.json new.shop.test A 10.0.0.7 30      # なければ足す
"""

import json
import os
import sys
import tempfile
from pathlib import Path


def main(zone, name, rtype, data, ttl=None):
    z = json.loads(Path(zone).read_text(encoding="utf-8"))
    for r in z["records"]:
        if r["name"] == name and r["type"] == rtype:
            r["data"] = data
            if ttl:
                r["ttl"] = int(ttl)
            break
    else:
        z["records"].append({"name": name, "type": rtype, "ttl": int(ttl or 300), "data": data})
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(zone)))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(z, f, ensure_ascii=False, indent=2)
    os.replace(tmp, zone)                            # 途中の中身を読まれないように、入れかえる（02章03）
    print(f"{name} {rtype} → {data}（TTL {ttl or '変えない'}）")


if __name__ == "__main__":
    main(*sys.argv[1:])
