"""共有のリポジトリの pre-receive で、push を決まりで確かめる（A01-GIT-004-H1 の模範解答）。

hooks/pre-receive から `python rules.py` として呼ばれる。標準入力の1行は「古い ID 新しい ID 参照の名前」。
1つでも決まりに反すれば、理由を表示して 1 で終わる（push 全体が断られる）。
"""

import subprocess
import sys

ZERO = "0" * 40
MAIN = "refs/heads/main"


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r


def parse_updates(text):
    return [tuple(line.split()) for line in text.splitlines() if line.strip()]


def is_ancestor(repo, a, b):
    return git(repo, "merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def new_commits(repo, old, new):
    """この push で新しく main に入るコミット（古い順）。"""
    rng = [new] if old == ZERO else [f"{old}..{new}"]
    return git(repo, "rev-list", "--reverse", *rng).stdout.split()


def signature(repo, commit, allowed):
    """"ok"・"unsigned"・"bad" のどれか。"""
    raw = git(repo, "cat-file", "commit", commit).stdout
    if "\ngpgsig " not in raw.split("\n\n", 1)[0] and not raw.startswith("gpgsig "):
        return "unsigned"
    r = git(repo, "-c", "gpg.format=ssh", "-c", f"gpg.ssh.allowedSignersFile={allowed}", "verify-commit", commit, check=False)
    return "ok" if r.returncode == 0 else "bad"


def check_update(repo, old, new, ref, allowed, main_tip=None):
    """決まりに反するものを [(コード, くわしく)] で返す。

    main：消せない・force push できない・新しいコミットは全部、許した人の署名が要る。
    refs/tags/v*：一度作ったら動かせない・消せない。作るときは main の上のコミットを指す。
    """
    out = []
    if ref == MAIN:
        if new == ZERO:
            return [("main-delete", ref)]
        if old != ZERO and not is_ancestor(repo, old, new):
            out.append(("main-force", ref))
            return out
        for c in new_commits(repo, old, new):
            s = signature(repo, c, allowed)
            if s != "ok":
                out.append((s, c))
    elif ref.startswith("refs/tags/v"):
        if old != ZERO:
            out.append(("tag-change", ref))
        else:
            target = git(repo, "rev-parse", f"{new}^{{commit}}").stdout.strip()
            tip = main_tip or git(repo, "rev-parse", "--verify", "-q", MAIN, check=False).stdout.strip()
            if not tip or not is_ancestor(repo, target, tip):
                out.append(("tag-not-on-main", ref))
    return out


def main(stdin=None, repo="."):
    updates = parse_updates(stdin if stdin is not None else sys.stdin.read())
    allowed = git(repo, "config", "rules.allowedSigners", check=False).stdout.strip()
    tip = next((new for old, new, ref in updates if ref == MAIN and new != ZERO), None)
    bad = []
    for old, new, ref in updates:
        bad += check_update(repo, old, new, ref, allowed, tip)
    for code, what in bad:
        print(f"決まりに反しています：{code} {what}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
