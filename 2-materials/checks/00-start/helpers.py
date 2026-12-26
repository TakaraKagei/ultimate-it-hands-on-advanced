"""00章の動作確認で使う共通部品。"""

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


