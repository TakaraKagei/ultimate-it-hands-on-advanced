"""ホストの .venv で動かす：自作の組み立て係で wheel を作り、本物の pip で入れて確かめ、package.json に書く。
インターネットは使わない（pip は --no-index）。"""

import hashlib
import json
import random
import shutil
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

from packaging.specifiers import SpecifierSet
from packaging.version import Version as PV

HERE = Path(__file__).resolve().parent
ANS = HERE.parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/04-prog/09-package"
sys.path[:0] = [str(ANS / "uitho-points"), str(ANS)]
import minibuild  # noqa: E402
import verspec  # noqa: E402

res = {"python": sys.version.split()[0]}
tmp = Path(tempfile.mkdtemp()).resolve()


def project_copy(src, name, edit=None):
    dst = tmp / name
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ANS / "uitho-points/minibuild.py", dst / "minibuild.py")
    if edit:
        p = dst / "pyproject.toml"
        p.write_text(edit(p.read_text(encoding="utf-8")), encoding="utf-8")
    return dst


# 1. 2回作って同じか・中身
proj = project_copy(WS / "uitho-points", "p1")
n1 = minibuild.build(proj, tmp / "o1")
n2 = minibuild.build(proj, tmp / "o2")
h = [hashlib.sha256((tmp / d / n1).read_bytes()).hexdigest() for d in ("o1", "o2")]
with zipfile.ZipFile(tmp / "o1" / n1) as z:
    res["wheel"] = {"name": n1, "same_twice": h[0] == h[1], "files": [(i.filename, i.file_size) for i in z.infolist()],
                    "record": z.read(f"uitho_points-2.1.0.dist-info/RECORD").decode().splitlines()}

# 2. 本物の pip で入れる
env = tmp / "venv"
venv.create(env, with_pip=True)
py, bin_ = env / "bin/python", env / "bin"


def pip_install(target):
    r = subprocess.run([str(py), "-m", "pip", "install", "--no-index", "--no-cache-dir", "--force-reinstall", str(target)],
                       capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines()
    return {"ok": r.returncode == 0, "last": [x for x in lines if x.strip()][-3:]}


res["install"] = pip_install(proj)
res["cli"] = {
    "campaign": subprocess.run([str(bin_ / "uitho-points"), "4000", "gold", "--campaign"], capture_output=True, text=True).stdout.strip(),
    "version": subprocess.run([str(bin_ / "uitho-points"), "--version"], capture_output=True, text=True).stdout.strip(),
    "metadata": subprocess.run([str(py), "-c", "import importlib.metadata as m; d = m.metadata('uitho-points'); "
                                "print(d['Name'], d['Version'], d['Requires-Python'])"], capture_output=True, text=True).stdout.strip(),
}

# 3. requires-python が合わない
p3 = project_copy(WS / "uitho-points", "p3", lambda s: s.replace('">=3.12"', '">=3.15"'))
res["requires_python_315"] = pip_install(p3)

# 4. RECORD の hash をこわした wheel
bad = tmp / "bad"
bad.mkdir()
with zipfile.ZipFile(tmp / "o1" / n1) as z, zipfile.ZipFile(bad / n1, "w") as w:
    for i in z.infolist():
        data = z.read(i)
        if i.filename == "uitho_points/core.py":
            data = data.replace(b"500", b"900")     # 中身だけ変え、RECORD は古いまま
        w.writestr(i, data)
res["tampered_record"] = pip_install(bad / n1)
r = subprocess.run([str(py), "-c", "from uitho_points import earn; print(earn(100000, 'gold'))"], capture_output=True, text=True)
res["tampered_record"]["earn_100000_gold"] = r.stdout.strip()
pip_install(proj)

# 5. 山田さんの版
y = project_copy(WS / "review/yamada-points", "yamada")
yn = minibuild.build(y, tmp / "oy")
with zipfile.ZipFile(tmp / "oy" / yn) as z:
    res["yamada"] = {"wheel": yn, "files": [n for n in z.namelist() if not n.endswith((".dist-info/RECORD",))]}
res["yamada"]["install"] = pip_install(tmp / "oy" / yn)
r = subprocess.run([sys.executable, str(WS / "tools/check_python.py"), str(y)], capture_output=True, text=True)
res["yamada"]["check_python"] = r.stdout.strip().splitlines()
code = ("import sys; sys.path.insert(0, %r); from uitho_points import earn\n"
        "try:\n    print(earn(4000, 'gold', campaign=True))\nexcept Exception as e:\n    print(type(e).__name__, e)") % str(y)
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
res["yamada"]["old_call"] = (r.stdout + r.stderr).strip().splitlines()[-1]

# 6. packaging と比べる
rng = random.Random(0)


def rv():
    rel = ".".join(str(rng.randint(0, 3)) for _ in range(rng.randint(1, 3)))
    if rng.random() < 0.3:
        rel += rng.choice(["a", "b", "rc"]) + str(rng.randint(1, 2))
    if rng.random() < 0.15:
        rel += f".post{rng.randint(1, 2)}"
    return rel


def rs():
    out = []
    for _ in range(rng.randint(1, 2)):
        op = rng.choice(["==", "!=", "<=", ">=", "<", ">", "~=", "==*", "!=*"])
        v = rv()
        if op == "~=":
            v = ".".join(str(rng.randint(0, 3)) for _ in range(rng.randint(2, 3)))
        if op.endswith("*"):
            out.append(op[:-1] + ".".join(str(rng.randint(0, 3)) for _ in range(rng.randint(1, 2))) + ".*")
        else:
            out.append(op + v)
    return ",".join(out)


order_agree = spec_agree = 0
N = 5000
diffs = []
for _ in range(N):
    a, b = rv(), rv()
    order_agree += ((verspec.Version.parse(a) < verspec.Version.parse(b)) == (PV(a) < PV(b)) and
                    (verspec.Version.parse(a) == verspec.Version.parse(b)) == (PV(a) == PV(b)))
    v, s = rv(), rs()
    for pre in (False, True):
        mine = verspec.Spec(s).contains(v, pre)
        ss = SpecifierSet(s)   # 条件に pre-release が書かれていれば、pre-release も認める（ss.prereleases）
        theirs = ss.contains(v, prereleases=True if pre or ss.prereleases else False)
        if mine == theirs:
            spec_agree += 1
        elif len(diffs) < 5:
            diffs.append([v, s, pre, mine, theirs])
res["vs_packaging"] = {"pairs": N, "order_agree": order_agree, "spec_checks": 2 * N, "spec_agree": spec_agree,
                       "diffs": diffs}

shutil.rmtree(tmp)
(HERE / "package.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
