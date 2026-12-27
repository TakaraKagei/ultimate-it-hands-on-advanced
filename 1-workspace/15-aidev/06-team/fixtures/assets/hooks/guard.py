"""チームの守りの Hooks（PreToolUse）の小さな版。本番の DB に触る Bash を止める。"""

import json
import re
import sys

try:
    event = json.load(sys.stdin)
except Exception:
    print("guard.py が入力を読めませんでした。安全のため止めます。", file=sys.stderr)
    sys.exit(2)
cmd = (event.get("tool_input") or {}).get("command", "")
if re.search(r"\bprod", cmd, re.I) and re.search(r"\b(psql|mysql|drop)\b", cmd, re.I):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": "本番の DB に触るコマンドは止めています。人に確かめてもらってください。"}},
                     ensure_ascii=False))
