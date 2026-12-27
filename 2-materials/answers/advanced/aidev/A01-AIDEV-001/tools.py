"""A01-AIDEV-001-H2 模範解答：エージェントに渡す、作業フォルダから出られない道具。"""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable


def safe_path(root, rel):
    """root の中の場所だけを返す。外（..・絶対パス・外を指すリンク）は PermissionError。"""
    base = Path(root).resolve()
    p = (base / rel).resolve()
    if p != base and base not in p.parents:
        raise PermissionError(f"作業フォルダの外は使えません：{rel}")
    return p


def truncate(text, limit=2000):
    """長い結果は、最初と最後だけを残す。真ん中は何文字省いたかを書く。"""
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n…（{len(text) - 2 * half} 文字を省略）…\n{text[-half:]}"


def make_tools(root, limit=2000):
    root = Path(root)

    def list_files():
        return "\n".join(sorted(str(p.relative_to(root)) for p in root.rglob("*")
                                if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts))

    def read_file(path):
        p = safe_path(root, path)
        if not p.is_file():
            raise FileNotFoundError(f"{path} はありません。list_files で場所を確かめてください")
        return truncate(p.read_text(encoding="utf-8"), limit)

    def edit_file(path, old, new):
        p = safe_path(root, path)
        text = p.read_text(encoding="utf-8")
        n = text.count(old)
        if n != 1:
            raise ValueError(f"old が {n} か所にあります。ちょうど 1 か所になるよう、前後も含めてください")
        p.write_text(text.replace(old, new), encoding="utf-8")
        return f"{path} を直しました"

    def run_tests():
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "-s"],
                               cwd=root, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise TimeoutError("テストが 60 秒で終わりませんでした")
        return truncate(r.stdout + r.stderr, limit)

    obj = lambda props, req: {"type": "object", "properties": props, "required": req, "additionalProperties": False}
    s = {"type": "string"}
    tools = [
        Tool("list_files", "作業フォルダのファイルの一覧を返す。", obj({}, []), list_files),
        Tool("read_file", "作業フォルダの中のファイルを読む。path は作業フォルダからの場所。", obj({"path": s}, ["path"]), read_file),
        Tool("edit_file", "ファイルの中の old を new に置きかえる。old はちょうど 1 か所にあること。",
             obj({"path": s, "old": s, "new": s}, ["path", "old", "new"]), edit_file),
        Tool("run_tests", "pytest でテストを動かし、結果を返す。", obj({}, []), run_tests),
    ]
    return {t.name: t for t in tools}
