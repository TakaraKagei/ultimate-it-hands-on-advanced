"""いろいろな push を試して、共有のリポジトリの決まり（あなたの rules.py）が受け付けるかを見る。

    python 05-git/04-release/tools/try_pushes.py

試すたびに setup.py で場を作り直す（out/try の中）。
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import setup  # noqa: E402


def commit(repo, name, msg, minute, sign=True):
    (repo / name).write_text(f"{msg}\n")
    setup.run(repo, "git", "add", "-A")
    args = ["git", "commit", "-qm", msg] + ([] if sign else ["--no-gpg-sign"])
    setup.run(repo, *args, env=setup.base_env(minute))


def s_signed(p):
    commit(p["alice"], "sort.py", "feat: 並べ替え", 30)
    return ["git", "push", "origin", "main"], p["alice"]


def s_unsigned(p):
    commit(p["alice"], "sort.py", "feat: 並べ替え", 30, sign=False)
    return ["git", "push", "origin", "main"], p["alice"]


def s_other_key(p):
    commit(p["mallory"], "pay.py", "fix: 支払いの計算", 30)
    return ["git", "push", "origin", "main"], p["mallory"]


def s_force(p):
    setup.run(p["alice"], "git", "commit", "-q", "--amend", "-m", "fix: 空の言葉で全部を返していた（直した）", env=setup.base_env(40))
    return ["git", "push", "--force", "origin", "main"], p["alice"]


def s_delete(p):
    return ["git", "push", "origin", ":main"], p["alice"]


def s_retag(p):
    commit(p["alice"], "sort.py", "feat: 並べ替え", 30)
    setup.run(p["alice"], "git", "push", "-q", "origin", "main")
    setup.run(p["alice"], "git", "tag", "-f", "v1.0.0")
    return ["git", "push", "--force", "origin", "v1.0.0"], p["alice"]


def s_tag_off_main(p):
    setup.run(p["alice"], "git", "switch", "-q", "-c", "try")
    commit(p["alice"], "try.py", "feat: 試しの機能", 30)
    setup.run(p["alice"], "git", "tag", "v1.1.0")
    return ["git", "push", "origin", "v1.1.0"], p["alice"]


def s_new_tag(p):
    commit(p["alice"], "sort.py", "feat: 並べ替え", 30)
    setup.run(p["alice"], "git", "tag", "v1.1.0")
    return ["git", "push", "origin", "main", "v1.1.0"], p["alice"]


def s_branch(p):
    setup.run(p["alice"], "git", "switch", "-q", "-c", "work")
    commit(p["alice"], "wip.py", "書きかけ", 30, sign=False)
    return ["git", "push", "origin", "work"], p["alice"]


SCENARIOS = [
    ("アリスが署名して main へ", s_signed, True),
    ("アリスが署名せずに main へ", s_unsigned, False),
    ("アリスの名前で、許していない鍵の署名", s_other_key, False),
    ("push 済みのコミットを書きかえて force push", s_force, False),
    ("main を消す", s_delete, False),
    ("v1.0.0 のタグを別のコミットへ動かす", s_retag, False),
    ("main にないコミットに v1.1.0 を付ける", s_tag_off_main, False),
    ("main のコミットに v1.1.0 を付ける", s_new_tag, True),
    ("作業のブランチへ、署名なしで", s_branch, True),
]


def run_all(base, rules=setup.RULES):
    out = []
    for name, fn, expect in SCENARIOS:
        p = setup.make(Path(base) / "lab", rules)
        cmd, cwd = fn(p)
        r = setup.run(cwd, *cmd, check=False)
        msgs = [x.split("remote: ", 1)[1].strip() for x in r.stderr.splitlines() if x.startswith("remote: ")]
        out.append((name, expect, r.returncode == 0, msgs))
    return out


if __name__ == "__main__":
    ok = 0
    for name, expect, accepted, msgs in run_all(HERE.parent / "out" / "try"):
        mark = "受け付けた" if accepted else "断った"
        good = accepted == expect
        ok += good
        print(f"{'✅' if good else '❌'} {name:<28} → {mark}  {' / '.join(msgs)}")
    print(f"決まりどおり：{ok}/{len(SCENARIOS)}")
