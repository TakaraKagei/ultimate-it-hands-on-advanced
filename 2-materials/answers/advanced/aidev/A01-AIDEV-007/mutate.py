"""A01-AIDEV-007-H1 模範解答：ミューテーションテスト。コードを少しずつ壊して、テストが気づくかを数える。"""

import ast
import copy
import subprocess
import sys
import tempfile
from pathlib import Path

SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult,
        ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.And: ast.Or, ast.Or: ast.And, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
SYMBOL = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">",
          ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=", ast.In: "in", ast.NotIn: "not in", ast.And: "and", ast.Or: "or",
          ast.Is: "is", ast.IsNot: "is not"}
CALLS = {"min": "max", "max": "min"}


def _sites(tree):
    """壊せる場所を、見つけた順に (node, 種類, 何番目) で返す。"""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in SWAP:
            out.append((node, "op", None))
        elif isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                if type(op) in SWAP:
                    out.append((node, "cmp", i))
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool):
            out.append((node, "num", None))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            out.append((node, "bool", None))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in CALLS:
            out.append((node, "call", None))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            out.append((node, "not", None))
    return sorted(out, key=lambda s: (s[0].lineno, s[0].col_offset, s[1], s[2] or 0))


def mutants(source):
    """[{id, line, desc, source}]。1 つの変異体は、1 か所だけを変える。"""
    base = ast.parse(source)
    out = []
    for n, (_node, kind, idx) in enumerate(_sites(base)):
        tree = copy.deepcopy(base)
        node, _, _ = _sites(tree)[n]
        if kind == "op":
            old = type(node.op)
            node.op = SWAP[old]()
            desc = f"{SYMBOL[old]} → {SYMBOL[SWAP[old]]}"
        elif kind == "cmp":
            old = type(node.ops[idx])
            node.ops[idx] = SWAP[old]()
            desc = f"{SYMBOL[old]} → {SYMBOL[SWAP[old]]}"
        elif kind == "num":
            desc = f"{node.value!r} → {node.value + 1!r}"
            node.value = node.value + 1
        elif kind == "bool":
            desc = f"{node.value} → {not node.value}"
            node.value = not node.value
        elif kind == "call":
            desc = f"{node.func.id}() → {CALLS[node.func.id]}()"
            node.func.id = CALLS[node.func.id]
        else:  # not
            desc = "not を外す"
            parent = tree
            for p in ast.walk(parent):
                for field, value in ast.iter_fields(p):
                    if value is node:
                        setattr(p, field, node.operand)
                    elif isinstance(value, list) and node in value:
                        value[value.index(node)] = node.operand
        out.append({"id": f"m{len(out) + 1}", "line": _node.lineno, "desc": desc, "source": ast.unparse(ast.fix_missing_locations(tree))})
    return out


def run_suite(module_source, module_name, test_source, test_name, timeout=10):
    """一時フォルダに 2 つのファイルを置いてテストを動かす。(合格したか, 出力の最後の行)。"""
    with tempfile.TemporaryDirectory() as d:
        Path(d, f"{module_name}.py").write_text(module_source, encoding="utf-8")
        Path(d, f"{test_name}.py").write_text(test_source, encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-B", "-m", "unittest", "-q", test_name], cwd=d,
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, "時間切れ"
        lines = (p.stdout + p.stderr).strip().splitlines()
        return p.returncode == 0, (lines[-1] if lines else "")


def score(module_path, test_path, module_name=None):
    """{total, killed, survived: [変異体], score}。元のコードでテストが落ちるなら ValueError。"""
    module_path, test_path = Path(module_path), Path(test_path)
    name = module_name or module_path.stem
    src, tsrc = module_path.read_text(encoding="utf-8"), test_path.read_text(encoding="utf-8")
    ok, last = run_suite(src, name, tsrc, test_path.stem)
    if not ok:
        raise ValueError(f"元のコードでテストが通りません：{last}")
    ms = mutants(src)
    survived = []
    for m in ms:
        passed, _ = run_suite(m["source"], name, tsrc, test_path.stem)
        if passed:
            survived.append({k: m[k] for k in ("id", "line", "desc")})
    killed = len(ms) - len(survived)
    return {"total": len(ms), "killed": killed, "survived": survived, "score": round(killed / len(ms), 3) if ms else 1.0}
