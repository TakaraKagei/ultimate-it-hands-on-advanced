"""小さなミューテーションテスト（A01-PROG-007-H2 の模範解答）。"""

import ast
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Mult}
CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
BOOL = {ast.And: ast.Or, ast.Or: ast.And}
SYM = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//", ast.Lt: "<", ast.LtE: "<=",
       ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=", ast.And: "and", ast.Or: "or"}
SWAP_NAMES = {"min": "max", "max": "min"}


@dataclass
class Mutant:
    line: int
    desc: str
    source: str


def _sites(tree):
    """変えられる場所の一覧 [(節, 何番目の比べる記号か)]。行・列の順。同じ位置なら ast.walk で先に来るもの（外側）が先。"""
    out = []
    for order, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.BinOp) and type(node.op) in BIN:
            out.append((node.lineno, node.col_offset, order, 0, node, None))
        elif isinstance(node, ast.Compare):
            for k, op in enumerate(node.ops):
                if type(op) in CMP:
                    out.append((node.lineno, node.col_offset, order, k, node, k))
        elif isinstance(node, ast.BoolOp):
            out.append((node.lineno, node.col_offset, order, 0, node, None))
        elif isinstance(node, ast.Constant) and type(node.value) in (int, bool):
            out.append((node.lineno, node.col_offset, order, 0, node, None))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SWAP_NAMES:
            out.append((node.lineno, node.col_offset, order, 0, node, None))
    out.sort(key=lambda s: s[:4])
    return [(s[4], s[5]) for s in out]


def _apply(node, k):
    """node をその場で変え、説明を返す。"""
    if isinstance(node, ast.BinOp):
        old = type(node.op)
        node.op = BIN[old]()
        return f"{SYM[old]} → {SYM[BIN[old]]}"
    if isinstance(node, ast.Compare):
        old = type(node.ops[k])
        node.ops[k] = CMP[old]()
        return f"{SYM[old]} → {SYM[CMP[old]]}"
    if isinstance(node, ast.BoolOp):
        old = type(node.op)
        node.op = BOOL[old]()
        return f"{SYM[old]} → {SYM[BOOL[old]]}"
    if isinstance(node, ast.Constant):
        old = node.value
        node.value = (not old) if isinstance(old, bool) else old + 1
        return f"{old!r} → {node.value!r}"
    old = node.func.id
    node.func.id = SWAP_NAMES[old]
    return f"{old} → {node.func.id}"


def mutants(source):
    """1か所だけ変えたソースの一覧。"""
    n = len(_sites(ast.parse(source)))
    out = []
    for j in range(n):
        tree = ast.parse(source)
        node, k = _sites(tree)[j]
        desc = _apply(node, k)
        out.append(Mutant(node.lineno, f"{node.lineno}行：{desc}", ast.unparse(tree)))
    return out


@dataclass
class Report:
    total: int
    killed: int
    survived: list[str] = field(default_factory=list)

    @property
    def score(self):
        return self.killed / self.total if self.total else 1.0


def run(folder, target, test_cmd, timeout=20):
    """folder を一時フォルダに写し、target のファイルを1つずつ変えて test_cmd を動かす。
    テストが失敗（終了コードが0以外・時間切れ）なら「倒した」。"""
    folder = Path(folder)
    source = (folder / target).read_text(encoding="utf-8")
    ms = mutants(source)
    report = Report(len(ms), 0)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "w"
        shutil.copytree(folder, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        for m in ms:
            (work / target).write_text(m.source, encoding="utf-8")
            try:
                # 古い .pyc を使わないように、毎回消して、書き出させない
                shutil.rmtree(work / "__pycache__", ignore_errors=True)
                env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
                r = subprocess.run(test_cmd, cwd=work, capture_output=True, timeout=timeout, env=env)
                killed = r.returncode != 0
            except subprocess.TimeoutExpired:
                killed = True
            if killed:
                report.killed += 1
            else:
                report.survived.append(m.desc)
        (work / target).write_text(source, encoding="utf-8")
    return report
