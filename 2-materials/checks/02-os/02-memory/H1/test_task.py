"""A01-OS-002-H1 のチェック内容。テキストは、Linux の実験室で読んだ本物の中身（一部）。"""

import mmap

from helpers import load

STATUS = """Name:\tpython3
Umask:\t0022
State:\tR (running)
Pid:\t7
VmPeak:\t10507024 kB
VmSize:\t10506800 kB
VmHWM:\t   15800 kB
VmRSS:\t   15800 kB
RssAnon:\t    9132 kB
Threads:\t1
voluntary_ctxt_switches:\t3
"""

EVENTS = "low 0\nhigh 0\nmax 37\noom 1\noom_kill 1\noom_group_kill 0\n"


def test_1_statusを読む():
    M = load("memstat")
    s = M.parse_status(STATUS)
    assert s["VmSize"] == 10506800 and s["VmRSS"] == 15800 and s["RssAnon"] == 9132
    assert "Pid" not in s and "Threads" not in s, "kB の付いた行だけ"


def test_2_cgroupを読む():
    M = load("memstat")
    assert M.parse_kv(EVENTS) == {"low": 0, "high": 0, "max": 37, "oom": 1, "oom_kill": 1, "oom_group_kill": 0}
    assert M.read_limit("268435456\n") == 268435456
    assert M.read_limit("max\n") is None


def test_3_ページにさわる():
    M = load("memstat")
    mn, mj = M.faults()
    assert isinstance(mn, int) and isinstance(mj, int)
    m = mmap.mmap(-1, 32 * 1024 * 1024)
    assert M.touch(m) == 8192, "32MB を 4096 バイトおきに → 8192 回"
    assert M.touch(bytearray(10000), step=1000) == 10
    after = M.faults()[0]
    assert after > mn, "はじめてさわったページで、マイナーフォールトが増える"
    m.close()
