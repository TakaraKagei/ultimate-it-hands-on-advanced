"""A01-VIRT-006-H1 の模範解答：おもちゃの CPU で、トラップしてまねる（trap-and-emulate）仮想化を作る。

命令（タプル）：
  ("mov", r, 数) ("add", r, r2) ("dec", r) ("jnz", r, 行) ("hlt",)        … ふつうの命令
  ("out", r)       … r の値を、シリアルの出力に書く（特権命令）
  ("cli",) ("sti",) … 割り込みを止める・許す（特権命令）
  ("popf", r)      … r の値の 1 の位を割り込みの許可にする。ただし特権がないと、黙って何もしない（注意が要る命令なのに特権命令ではない）
  ("pushf", r)     … 割り込みの許可（0/1）を r に入れる（特権がなくても実行でき、本物の値が見える）
  ("kick", r)      … 準仮想化：r 個ぶんの、共有の輪（ring）にたまった出力を、まとめて VMM に渡す
  ("put", r)       … 準仮想化：r の値を共有の輪に足す（ふつうの命令）
"""

PRIVILEGED = {"out", "cli", "sti", "kick"}


class Fault(Exception):
    pass


def new_state():
    return {"regs": {}, "if": 1, "serial": [], "ring": [], "pc": 0, "exits": 0, "steps": 0}


def _plain(st, ins, real_if_key):
    """特権の要らない命令を実行する。pc を進めたら True。"""
    op, r = ins[0], st["regs"]
    if op == "mov":
        r[ins[1]] = ins[2]
    elif op == "add":
        r[ins[1]] = r.get(ins[1], 0) + r.get(ins[2], 0)
    elif op == "dec":
        r[ins[1]] = r.get(ins[1], 0) - 1
    elif op == "jnz":
        if r.get(ins[1], 0) != 0:
            st["pc"] = ins[2]
            return True
    elif op == "put":
        st["ring"].append(r.get(ins[1], 0))
    elif op == "pushf":
        r[ins[1]] = st[real_if_key]
    else:
        raise Fault(f"分からない命令: {ins}")
    st["pc"] += 1
    return True


def _emulate(st, ins, if_key):
    """特権命令を、状態 st の if_key（本物か、まねたものか）を使って実行する。"""
    op = ins[0]
    if op == "out":
        st["serial"].append(st["regs"].get(ins[1], 0))
    elif op == "cli":
        st[if_key] = 0
    elif op == "sti":
        st[if_key] = 1
    elif op == "kick":
        n = st["regs"].get(ins[1], 0)
        st["serial"].extend(st["ring"][:n])
        del st["ring"][:n]
    elif op == "popf":
        st[if_key] = st["regs"].get(ins[1], 0) & 1
    st["pc"] += 1


def run_native(prog, limit=100000):
    """特権のある状態（カーネルのモード）で、そのまま実行する。結果の状態を返す。"""
    st = new_state()
    while st["steps"] < limit:
        ins = prog[st["pc"]]
        st["steps"] += 1
        if ins[0] == "hlt":
            return st
        if ins[0] in PRIVILEGED or ins[0] == "popf":
            _emulate(st, ins, "if")
        else:
            _plain(st, ins, "if")
    raise Fault("終わらない")


def run_trap_emulate(prog, limit=100000):
    """ゲストのカーネルを、特権のない状態で動かす。特権命令はトラップ（exits を 1 増やす）して VMM がまねる。
    VMM は割り込みの許可を、ゲストのぶん（vif）として別に持つ。本物の if は 1 のまま。
    popf は特権命令ではないので、トラップせず、特権のない CPU では黙って何もしない。pushf は本物の if を見せてしまう。"""
    st = new_state()
    st["vif"] = 1
    while st["steps"] < limit:
        ins = prog[st["pc"]]
        st["steps"] += 1
        if ins[0] == "hlt":
            st["if"] = st.pop("vif")
            return st
        if ins[0] in PRIVILEGED:
            st["exits"] += 1
            _emulate(st, ins, "vif")
        elif ins[0] == "popf":
            st["pc"] += 1            # 特権がないので無視される（本当の x86 の問題）
        else:
            _plain(st, ins, "if")
    raise Fault("終わらない")


def translate(prog):
    """実行の前に、注意が要るのに特権命令でない命令（popf・pushf）を、トラップする命令 ("vmcall", 元の命令) に置きかえる。"""
    return [("vmcall", ins) if ins[0] in ("popf", "pushf") else ins for ins in prog]


def run_translated(prog, limit=100000):
    """translate したものを trap-and-emulate で動かす。vmcall もトラップし、VMM が vif を使ってまねる。"""
    prog = translate(prog)
    st = new_state()
    st["vif"] = 1
    while st["steps"] < limit:
        ins = prog[st["pc"]]
        st["steps"] += 1
        if ins[0] == "hlt":
            st["if"] = st.pop("vif")
            return st
        if ins[0] in PRIVILEGED or ins[0] == "vmcall":
            st["exits"] += 1
            inner = ins[1] if ins[0] == "vmcall" else ins
            if inner[0] == "pushf":
                st["regs"][inner[1]] = st["vif"]
                st["pc"] += 1
            else:
                _emulate(st, inner, "vif")
        else:
            _plain(st, ins, "if")
    raise Fault("終わらない")


def same(a, b):
    """2つの結果が、ゲストから見て同じか（regs・if・serial）。"""
    return all(a[k] == b[k] for k in ("regs", "if", "serial"))
