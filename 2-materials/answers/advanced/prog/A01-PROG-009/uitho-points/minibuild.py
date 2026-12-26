"""小さな組み立て係（ビルドバックエンド）。A01-PROG-009-H1 の模範解答。

pip install . で呼ばれる build_wheel だけを持つ（本物の係は build_sdist も持つ）。
"""

import base64
import hashlib
import re
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ZIP_TIME = (2026, 1, 1, 0, 0, 0)     # 同じ中身なら同じ wheel になるように、時刻をそろえる


def read_project(root=ROOT):
    data = tomllib.loads((Path(root) / "pyproject.toml").read_text(encoding="utf-8"))
    p = data.get("project", {})
    for key in ("name", "version"):
        if key not in p:
            raise ValueError(f"[project] に {key} がない")
    return {
        "name": p["name"], "version": p["version"], "summary": p.get("description", ""),
        "requires_python": p.get("requires-python"), "dependencies": list(p.get("dependencies", [])),
        "scripts": dict(p.get("scripts", {})),
        "packages": list(data.get("tool", {}).get("minibuild", {}).get("packages", [])),
    }


def dist_name(name):
    """wheel のファイル名とフォルダ名に使う名前：-_. の連続を _ にし、小文字にする。"""
    return re.sub(r"[-_.]+", "_", name).lower()


def wheel_name(project):
    return f"{dist_name(project['name'])}-{project['version']}-py3-none-any.whl"


def metadata_text(project):
    lines = ["Metadata-Version: 2.1", f"Name: {project['name']}", f"Version: {project['version']}"]
    if project["summary"]:
        lines.append(f"Summary: {project['summary']}")
    if project["requires_python"]:
        lines.append(f"Requires-Python: {project['requires_python']}")
    lines += [f"Requires-Dist: {d}" for d in project["dependencies"]]
    return "\n".join(lines) + "\n"


def wheel_text():
    return "Wheel-Version: 1.0\nGenerator: minibuild 0.1\nRoot-Is-Purelib: true\nTag: py3-none-any\n"


def entry_points_text(project):
    if not project["scripts"]:
        return None
    return "[console_scripts]\n" + "".join(f"{k} = {v}\n" for k, v in project["scripts"].items())


def record_line(path, data):
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"{path},sha256={digest},{len(data)}"


def wheel_files(root, project):
    """wheel に入れる (中での場所, 中身) を順に。パッケージの .py だけ（__pycache__ などは入れない）。"""
    root = Path(root)
    out = []
    for pkg in project["packages"]:
        base = root / pkg
        if not (base / "__init__.py").exists():
            raise ValueError(f"{pkg} はパッケージではない（__init__.py がない）")
        for f in sorted(base.rglob("*.py")):
            if "__pycache__" in f.parts:
                continue
            out.append((f.relative_to(root).as_posix(), f.read_bytes()))
    info = f"{dist_name(project['name'])}-{project['version']}.dist-info"
    out.append((f"{info}/METADATA", metadata_text(project).encode()))
    out.append((f"{info}/WHEEL", wheel_text().encode()))
    ep = entry_points_text(project)
    if ep:
        out.append((f"{info}/entry_points.txt", ep.encode()))
    return out, info


def build(root, out_dir):
    project = read_project(root)
    files, info = wheel_files(root, project)
    records = [record_line(p, d) for p, d in files] + [f"{info}/RECORD,,"]
    name = wheel_name(project)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(Path(out_dir) / name, "w", zipfile.ZIP_DEFLATED) as z:
        for p, d in files + [(f"{info}/RECORD", ("\n".join(records) + "\n").encode())]:
            zi = zipfile.ZipInfo(p, ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, d)
    return name


# ---- PEP 517 の口 ----
def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    return build(ROOT, wheel_directory)


def get_requires_for_build_wheel(config_settings=None):
    return []
