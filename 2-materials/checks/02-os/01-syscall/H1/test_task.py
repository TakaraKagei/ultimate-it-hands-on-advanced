"""A01-OS-001-H1 のチェック内容。行は、Linux の実験室で strace -f -T を動かした本物の出力。"""

from helpers import load

TRACE = '''10    execve("/usr/local/bin/python3", ["python3", "-c", "open(\\"a.txt\\").read(); import os;"...], 0xffffe2f66b50 /* 8 vars */) = 0 <0.000088>
10    openat(AT_FDCWD, "a.txt", O_RDONLY|O_CLOEXEC) = 3 <0.000019>
10    read(3, "hi\\n", 8192)              = 3 <0.000002>
10    close(3)                          = 0 <0.000002>
10    newfstatat(AT_FDCWD, "nope", 0xffffdbf42c28, 0) = -1 ENOENT (No such file or directory) <0.000020>
10    openat(AT_FDCWD, "/usr/lib/python3/x.py", O_RDONLY|O_CLOEXEC) = -1 ENOENT (No such file or directory) <0.000011>
10    openat(AT_FDCWD, "b.log", O_WRONLY|O_CREAT|O_APPEND|O_CLOEXEC, 0666) = 3 <0.000026>
10    fstat(3, {st_mode=S_IFREG|0644, st_size=0, ...}) = 0 <0.000018>
10    lseek(3, 0, SEEK_END)             = 0 <0.000017>
10    lseek(3, 0, SEEK_CUR)             = 0 <0.000016>
10    write(3, "x\\n", 2)                = 2 <0.000021>
10    close(3)                          = 0 <0.000017>
10    munmap(0xec001cb06000, 1048576)   = 0 <0.000035>
10    exit_group(0)                     = ?
10    +++ exited with 0 +++'''.splitlines()


def test_1_1行を読む():
    S = load("straceparse")
    r = S.parse_line(TRACE[1])
    assert r == {"pid": 10, "name": "openat", "args": 'AT_FDCWD, "a.txt", O_RDONLY|O_CLOEXEC', "ret": 3,
                 "err": None, "dur": 0.000019}, f"openat の行：{r}"
    r = S.parse_line(TRACE[4])
    assert (r["name"], r["ret"], r["err"]) == ("newfstatat", -1, "ENOENT")
    assert S.parse_line(TRACE[13])["ret"] is None, "exit_group の = ? は ret が None"
    assert S.parse_line(TRACE[14]) is None, "+++ の行はシステムコールではない"
    r = S.parse_line('read(3, "abc", 10) = 3')
    assert (r["pid"], r["name"], r["dur"]) == (None, "read", None), "-f・-T がない行も読む"


def test_2_まとめる():
    S = load("straceparse")
    s = S.summarize(TRACE)
    assert s["openat"]["count"] == 3 and s["openat"]["errors"] == 1
    assert s["close"]["count"] == 2 and s["lseek"]["count"] == 2
    assert abs(s["openat"]["time"] - (0.000019 + 0.000011 + 0.000026)) < 1e-12
    assert "+++" not in s and sum(v["count"] for v in s.values()) == 14


def test_3_開いたファイル():
    S = load("straceparse")
    assert S.opened_files(TRACE) == [("a.txt", True), ("/usr/lib/python3/x.py", False), ("b.log", True)]
