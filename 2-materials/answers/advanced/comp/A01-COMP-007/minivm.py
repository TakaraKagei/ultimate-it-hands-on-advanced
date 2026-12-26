"""小さなスタックマシン（A01-COMP-007-H1 の模範解答）。

命令は、タプルのリスト。例：[("PUSH", 1), ("PUSH", 2), ("BINOP", "+"), ("RETURN",)]
"""

import operator

BINOPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "//": operator.floordiv, "%": operator.mod}
CMPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


class VMError(Exception):
    """命令の誤り・スタックの不足・命令の数の上限を超えたとき。"""


def run(code, env=None, max_steps=10_000_000):
    """code を先頭から実行し、(RETURN で返した値, 実行した命令の数) を返す。

    env は変数の辞書（指定がなければ空）。STORE は env を書き換える。
    最後まで RETURN がなければ、(None, 命令の数) を返す。
    """
    env = {} if env is None else env
    stack = []
    pc = 0
    steps = 0
    n = len(code)
    try:
        while pc < n:
            if steps >= max_steps:
                raise VMError("命令の数が上限を超えました")
            ins = code[pc]
            op = ins[0]
            steps += 1
            pc += 1
            if op == "PUSH":
                stack.append(ins[1])
            elif op == "LOAD":
                stack.append(env[ins[1]])
            elif op == "STORE":
                env[ins[1]] = stack.pop()
            elif op == "BINOP":
                b = stack.pop()
                a = stack.pop()
                stack.append(BINOPS[ins[1]](a, b))
            elif op == "CMP":
                b = stack.pop()
                a = stack.pop()
                stack.append(CMPS[ins[1]](a, b))
            elif op == "INDEX":
                i = stack.pop()
                seq = stack.pop()
                stack.append(seq[i])
            elif op == "LEN":
                stack.append(len(stack.pop()))
            elif op == "JUMP":
                pc = ins[1]
            elif op == "JUMP_IF_FALSE":
                if not stack.pop():
                    pc = ins[1]
            elif op == "RETURN":
                return stack.pop(), steps
            else:
                raise VMError(f"知らない命令です：{op}")
    except IndexError as e:
        if not stack:
            raise VMError("スタックが空です") from e
        raise
    except KeyError as e:
        raise VMError(f"知らない名前です：{e}") from e
    return None, steps
