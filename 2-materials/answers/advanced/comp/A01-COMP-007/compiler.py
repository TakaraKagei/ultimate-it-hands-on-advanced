"""Python の小さな部分を、minivm の命令に翻訳する（A01-COMP-007-H2 の模範解答）。"""

import ast

BIN = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Mod: "%"}
CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}


class Compiler:
    def __init__(self, fold=True):
        self.code = []
        self.fold = fold

    def emit(self, *ins):
        self.code.append(ins)
        return len(self.code) - 1

    # ---- 式
    def expr(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            self.emit("PUSH", node.value)
        elif isinstance(node, ast.Name):
            self.emit("LOAD", node.id)
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN:
            if self.fold:
                v = const_value(node)
                if v is not None:
                    self.emit("PUSH", v)
                    return
            self.expr(node.left)
            self.expr(node.right)
            self.emit("BINOP", BIN[type(node.op)])
        elif isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in CMP:
            self.expr(node.left)
            self.expr(node.comparators[0])
            self.emit("CMP", CMP[type(node.ops[0])])
        elif isinstance(node, ast.Subscript):
            self.expr(node.value)
            self.expr(node.slice)
            self.emit("INDEX")
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
              and len(node.args) == 1 and not node.keywords):
            self.expr(node.args[0])
            self.emit("LEN")
        else:
            raise ValueError(f"使えない式です：{ast.dump(node)[:60]}")

    # ---- 文
    def stmt(self, node):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            self.expr(node.value)
            self.emit("STORE", node.targets[0].id)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and type(node.op) in BIN:
            self.emit("LOAD", node.target.id)
            self.expr(node.value)
            self.emit("BINOP", BIN[type(node.op)])
            self.emit("STORE", node.target.id)
        elif isinstance(node, ast.While) and not node.orelse:
            top = len(self.code)
            self.expr(node.test)
            jf = self.emit("JUMP_IF_FALSE", None)
            for s in node.body:
                self.stmt(s)
            self.emit("JUMP", top)
            self.code[jf] = ("JUMP_IF_FALSE", len(self.code))
        elif isinstance(node, ast.If):
            self.expr(node.test)
            jf = self.emit("JUMP_IF_FALSE", None)
            for s in node.body:
                self.stmt(s)
            if node.orelse:
                j = self.emit("JUMP", None)
                self.code[jf] = ("JUMP_IF_FALSE", len(self.code))
                for s in node.orelse:
                    self.stmt(s)
                self.code[j] = ("JUMP", len(self.code))
            else:
                self.code[jf] = ("JUMP_IF_FALSE", len(self.code))
        elif isinstance(node, ast.Return) and node.value is not None:
            self.expr(node.value)
            self.emit("RETURN")
        elif isinstance(node, ast.Pass):
            pass
        else:
            raise ValueError(f"使えない文です：{type(node).__name__}")


def const_value(node):
    """node が整数の定数だけでできた式なら、その値を返す。そうでなければ None。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BIN:
        a = const_value(node.left)
        b = const_value(node.right)
        if a is not None and b is not None:
            op = BIN[type(node.op)]
            if op in ("//", "%") and b == 0:
                return None
            return {"+": a + b, "-": a - b, "*": a * b, "//": a // b if b else None, "%": a % b if b else None}[op]
    return None


def compile_src(src, fold=True):
    """Python のソース（文の並び）を、minivm の命令のリストにする。"""
    c = Compiler(fold=fold)
    for s in ast.parse(src).body:
        c.stmt(s)
    return c.code
