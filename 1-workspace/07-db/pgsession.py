"""PostgreSQL に「つなぎっぱなしの接続」を作る小さな道具（07章のロック・MVCC のレッスンで使う）。

    from pgsession import Session
    a, b = Session("A"), Session("B")
    a.run("begin")
    a.run("update item set stock = stock - 1 where id = 1")
    b.send("update item set stock = stock - 1 where id = 1")   # 待たされる（送るだけ）
    print(b.wait(0.5))     # None：まだ終わらない（ロックを待っている）
    a.run("commit")
    print(b.wait(5))       # 終わった結果

1つの Session は、コンテナの中の psql を1つ動かし続ける。container を渡すと、uitho-pg 以外のコンテナにつなぐ（07-07 の実験室）。エラーは Result.error に入る（例外にはしない）。
"""

import itertools
import queue
import subprocess
import threading
import time
from dataclasses import dataclass, field

from pg import DB, NAME, start


@dataclass
class Result:
    rows: list = field(default_factory=list)   # 1行ずつの文字列（列はタブ区切り）
    error: str | None = None                   # エラーの文（例：deadlock detected）
    sqlstate: str | None = None                # エラーの種類（40P01 デッドロック・40001 直列化の失敗 など）
    seconds: float = 0.0                       # 送ってから終わるまでの時間


class Session:
    _ids = itertools.count(1)

    def __init__(self, name="S", db=DB, container=NAME):
        if container == NAME:
            start()
        self.name = name
        self.proc = subprocess.Popen(
            ["docker", "exec", "-i", container, "sh", "-c",
             f"psql -U postgres -d {db} -X -q -A -t -F '\t' -v ON_ERROR_STOP=0 -v VERBOSITY=verbose 2>&1"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.pending = None
        self.pid = int(self.run("select pg_backend_pid()").rows[0])

    def _read(self):
        for line in self.proc.stdout:
            self.lines.put(line.rstrip("\n"))

    def send(self, sql):
        """SQL を送るだけで、終わるのを待たない。"""
        if self.pending:
            raise RuntimeError(f"{self.name}：前の文がまだ終わっていない")
        mark = f"__END_{next(self._ids)}__"
        self.proc.stdin.write(sql.strip().rstrip(";") + ";\n" + f"\\echo {mark}\n")
        self.proc.stdin.flush()
        self.pending = (mark, time.perf_counter(), Result())

    def wait(self, timeout=10.0):
        """送った文の結果。timeout 秒たっても終わらなければ None（まだ待っている）。"""
        if not self.pending:
            raise RuntimeError(f"{self.name}：送った文がない")
        mark, t0, res = self.pending
        end = time.perf_counter() + timeout
        while True:
            left = end - time.perf_counter()
            if left <= 0:
                return None
            try:
                line = self.lines.get(timeout=left)
            except queue.Empty:
                return None
            if line == mark:
                res.seconds = time.perf_counter() - t0
                self.pending = None
                return res
            if line.startswith("ERROR:"):
                if res.error is None:
                    # 例：ERROR:  40P01: deadlock detected
                    head = line[len("ERROR:"):].strip()
                    code, _, msg = head.partition(": ")
                    if len(code) == 5 and code.isalnum():
                        res.sqlstate, res.error = code, msg
                    else:
                        res.error = head
            elif line and not line.startswith(("WARNING:", "NOTICE:", "DETAIL:", "HINT:", "CONTEXT:", "STATEMENT:", "LOCATION:")):
                res.rows.append(line)

    def run(self, sql, timeout=30.0):
        """送って、終わるまで待つ。"""
        self.send(sql)
        res = self.wait(timeout)
        if res is None:
            raise TimeoutError(f"{self.name}：{timeout} 秒たっても終わらない：{sql}")
        return res

    def close(self):
        try:
            self.proc.stdin.write("\\q\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError):
            pass
        self.proc.wait(timeout=5)
