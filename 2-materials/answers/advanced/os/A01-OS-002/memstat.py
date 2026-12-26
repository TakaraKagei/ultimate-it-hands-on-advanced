"""プロセスのメモリを、/proc と getrusage から読む（A01-OS-002-H1 の模範解答）。"""

import resource


def parse_status(text):
    """/proc/<pid>/status の中身から、"Vm" で始まる行と "RssAnon" などを {名前: キロバイト(int)} にして返す。"""
    out = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        parts = val.split()
        if len(parts) == 2 and parts[1] == "kB" and parts[0].isdigit():
            out[key.strip()] = int(parts[0])
    return out


def parse_kv(text):
    """cgroup の memory.events や memory.stat のような「名前 数」の行を、{名前: int} にして返す。"""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("-").isdigit():
            out[parts[0]] = int(parts[1])
    return out


def read_limit(text):
    """cgroup の memory.max の中身を、バイト数（int）にする。"max" なら None（上限なし）。"""
    t = text.strip()
    return None if t == "max" else int(t)


def faults():
    """このプロセスの (マイナーフォールト, メジャーフォールト) の回数。"""
    r = resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_minflt, r.ru_majflt


def touch(buf, step=4096):
    """buf（bytearray や mmap）に、step バイトおきに1バイトずつ書き、書いた回数を返す。"""
    n = 0
    for i in range(0, len(buf), step):
        buf[i] = 1
        n += 1
    return n
