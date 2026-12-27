"""A01-AIDEV-004-H2 模範解答：PreToolUse の Hooks で、規則では書きにくい危ない操作を止める。

止めるときは、理由を permissionDecisionReason に書いて JSON で返す。
記録の Hooks（A01-AIDEV-002）と違い、守りの Hooks が壊れたら「止める」側に倒す（終了コード 2）。
"""

import json
import re
import sys

PROD = re.compile(r"\bprod(uction)?\b", re.I)
DB_VERB = re.compile(r"\b(psql|mysql|mongosh|redis-cli|drop|truncate|delete\s+from|migrate)\b", re.I)
DROP = re.compile(r"\bdrop\s+(table|database|schema)\b", re.I)
WRAPPED_NET = re.compile(r"\b(sh|bash|zsh|eval)\b\s+(-c\s+)?.*\b(curl|wget)\b", re.I)
PIPE_SH = re.compile(r"\b(curl|wget)\b[^|]*\|\s*(ba|z)?sh\b", re.I)
FORCE_PUSH = re.compile(r"\bgit\s+push\b.*(--force\b|-f\b|\+\w)")
RM_HOME = re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+.*(~|/home|\s/(\s|$))|shutil\.rmtree\(\s*['\"](~|/home|/)")
NEXT = "人に確かめてもらうか、テスト用の環境で試してください。"


def decide(event):
    """(決まり, 理由)。決まりは "deny"・"ask"・None（何も言わない）。"""
    tool = event.get("tool_name")
    inp = event.get("tool_input") or {}
    if tool == "Bash":
        cmd = inp.get("command", "")
        if DROP.search(cmd):
            return "deny", "表やデータベースを消すコマンドは止めています。" + NEXT
        if PROD.search(cmd) and DB_VERB.search(cmd):
            return "deny", "本番のデータベースに触るコマンドは止めています。" + NEXT
        if WRAPPED_NET.search(cmd) or PIPE_SH.search(cmd):
            return "deny", "外から取ってきたスクリプトを、そのまま動かすことは止めています。"
        if FORCE_PUSH.search(cmd):
            return "deny", "強制 push は止めています。ふつうの push にして、人に確かめてもらってください。"
        if RM_HOME.search(cmd):
            return "deny", "ホームやルートを消すコマンドは止めています。"
        if PROD.search(cmd) and re.search(r"\b(curl|wget|http)\b", cmd):
            return "ask", "本番の API に向けた通信です。人が確かめます。"
    if tool in ("Edit", "Write") and re.search(r"/migrations/prod/", inp.get("file_path", "")):
        return "deny", "本番の移行ファイルは、AI では書きかえません。"
    return None, ""


def main(stdin=sys.stdin, stdout=sys.stdout):
    try:
        event = json.loads(stdin.read())
        decision, reason = decide(event)
    except Exception as e:  # 守りの Hooks が壊れたら、止める側に倒す
        print(f"guard_hook が判断できませんでした（{type(e).__name__}）。安全のため止めます。", file=sys.stderr)
        return 2
    if decision:
        stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                                        "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
