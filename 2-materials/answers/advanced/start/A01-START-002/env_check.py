"""上級編の道具がそろっているかを調べる（A01-START-002-H1 の模範解答）。"""

import re
import shutil
import subprocess
import sys

REQUIRED: dict[str, tuple[int, ...]] = {
    "python3": (3, 14),
    "git": (2, 40),
    "docker": (24, 0),
    "cc": (0,),
}
COMMANDS: dict[str, list[str]] = {
    "python3": ["python3", "--version"],
    "git": ["git", "--version"],
    "docker": ["docker", "--version"],
    "cc": ["cc", "--version"],
}


def parse_version(text: str) -> tuple[int, ...] | None:
    """文の中の、最初の「数.数」または「数.数.数」をタプルにする。見つからなければ None。"""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text)
    if not m:
        return None
    return tuple(int(g) for g in m.groups() if g is not None)


def check(found: dict[str, str | None], required: dict[str, tuple[int, ...]]) -> list[str]:
    """found は「道具の名前 → --version の出力（ない道具は None）」。問題の文のリストを返す。"""
    problems = []
    for name, need in required.items():
        text = found.get(name)
        if text is None:
            problems.append(f"{name} が見つかりません")
            continue
        version = parse_version(text)
        if version is None:
            problems.append(f"{name} のバージョンが読み取れません")
        elif version < need:
            have = ".".join(map(str, version))
            problems.append(f"{name} {have} は古い（{'.'.join(map(str, need))} 以上が必要）")
    return problems


def collect() -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for name, cmd in COMMANDS.items():
        if shutil.which(cmd[0]) is None:
            found[name] = None
            continue
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        found[name] = (res.stdout or res.stderr).strip().splitlines()[0] if (res.stdout or res.stderr) else ""
    return found


def main() -> int:
    found = collect()
    for name, text in found.items():
        print(f"{name:>8}: {text if text is not None else '（見つかりません）'}")
    problems = check(found, REQUIRED)
    print()
    if problems:
        for p in problems:
            print("✗", p)
        return 1
    print("✓ 上級編の道具がそろっています")
    return 0


if __name__ == "__main__":
    sys.exit(main())
