"""A01-GIT-002-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import GIT_ENV, TARGET, git, load


def scenario(tmp):
    mk = load("make_incident", TARGET / "tools")
    return mk, mk.make(Path(tmp) / "incident")


def test_1_文字列から秘密を探す():
    s = load("leakscan")
    assert s.entropy("") == 0 and s.entropy("aaaa") == 0
    assert abs(s.entropy("abcd") - 2.0) < 1e-9
    mk = load("make_incident", TARGET / "tools")
    text = "\n".join([
        "# 設定",
        f"PAY_API_KEY={mk.LIVE_KEY}",
        'DB_PASSWORD = "Tq8vL2pXz9mK4wRb"',
        'password = "aaaaaaaaaaaaaaaa"',
        'DB_PASSWORD = os.environ["DB_PASSWORD"]',
        'api_token: "short"',
        mk.DEPLOY_KEY.splitlines()[0],
    ])
    got = s.find_secrets(text)
    assert got == [(2, "kmr_key", mk.LIVE_KEY), (3, "assignment", "Tq8vL2pXz9mK4wRb"),
                   (7, "private_key", mk.DEPLOY_KEY.splitlines()[0])], got


def test_2_すべてのオブジェクト():
    s = load("leakscan")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        repo = p["yamada"]
        (Path(tmp) / "x.txt").write_text(f"token = \"{mk.NEW_KEY}\"\n")
        dangling = git("hash-object", "-w", str(Path(tmp) / "x.txt"), cwd=repo)
        objs = s.objects(repo)
        want = dict(line.split() for line in git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)", cwd=repo).splitlines())
        assert objs == want
        assert objs[dangling] == "blob", "どこからも指されていないオブジェクトも数える"


def test_3_リポジトリを調べる():
    s = load("leakscan")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        repo = p["yamada"]
        (Path(tmp) / "x.txt").write_text(f"KEY={mk.NEW_KEY}\n")
        dangling = git("hash-object", "-w", str(Path(tmp) / "x.txt"), cwd=repo)
        found = s.scan_repo(repo)
        kinds = sorted((f.kind, f.line) for f in found)
        assert kinds == [("assignment", 2), ("kmr_key", 1), ("kmr_key", 1), ("private_key", 1)], kinds
        assert [f.blob for f in found] == sorted(f.blob for f in found), "ブロブの ID の順"
        env = next(f for f in found if f.kind == "kmr_key" and f.places)
        assert env.places == [("refs/heads/feature/menu", ".env"), ("refs/heads/main", ".env"),
                              ("refs/remotes/origin/feature/menu", ".env"), ("refs/remotes/origin/main", ".env")]
        assert env.commits == {git("rev-parse", "main", cwd=repo), git("rev-parse", "feature/menu", cwd=repo)}
        db = next(f for f in found if f.kind == "assignment")
        assert ("refs/tags/v1.0", "config.py") in db.places
        assert db.commits == {git("rev-parse", "v1.0~1", cwd=repo)}, "パスワードが入っていたのは1つのコミットだけ"
        lost = next(f for f in found if f.blob == dangling)
        assert lost.places == [] and lost.commits == set()


def test_4_reflogだけから届く():
    s = load("leakscan")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        repo = p["bob"]
        git("switch", "-q", "-c", "oops", cwd=repo)
        (repo / "secret.txt").write_text('api_key = "Zx9Lm2Qr7Tp4KwBn"\n')
        git("add", "secret.txt", cwd=repo)
        git("commit", "-qm", "oops", cwd=repo)
        git("switch", "-q", "main", cwd=repo)
        git("branch", "-q", "-D", "oops", cwd=repo)
        f = next(f for f in s.scan_repo(repo) if f.value == "Zx9Lm2Qr7Tp4KwBn")
        assert f.places == [("reflog", "secret.txt")], f.places
