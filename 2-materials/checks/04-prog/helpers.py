"""04章の動作確認で使う共通部品。"""

import importlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = Path(os.environ.get("UITHO_TARGET", "."))


def load(name: str, folder: Path | None = None):
    """学習者のフォルダから、モジュール name（例："money"、"cafe.menu"）を新しく読み込む。"""
    folder = folder or TARGET
    for key in [k for k in sys.modules if k == name.split(".")[0] or k.startswith(name.split(".")[0] + ".")]:
        del sys.modules[key]
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(name)
    except SyntaxError as e:
        raise AssertionError(f"{e.filename} の {e.lineno}行目に、書き方の誤りがあります") from None
    finally:
        sys.path.remove(str(folder))




def mypy_check(files: list[str], extra: dict[str, str] | None = None, folder: Path | None = None) -> list[str]:
    """学習者のファイル（と extra のファイル）を一時フォルダに写し、mypy --strict の出力の行を返す。"""
    from mypy import api

    folder = folder or TARGET
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            shutil.copy(folder / f, Path(tmp) / f)
        for name, text in (extra or {}).items():
            (Path(tmp) / name).write_text(text, encoding="utf-8")
        names = [*files, *(extra or {})]
        out, err, _ = api.run(["--strict", "--no-incremental", "--cache-dir", os.devnull, "--python-version", "3.14",
                               "--hide-error-context", "--no-error-summary", *[str(Path(tmp) / n) for n in names]])
        return [line.replace(tmp + os.sep, "") for line in (out + err).splitlines() if line.strip()]
