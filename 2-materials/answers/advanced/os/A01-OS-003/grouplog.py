"""まとめて fsync するログ（A01-OS-003-H2 の模範解答）。"""

import json
import os


class GroupLog:
    """記録を1行ずつ書き、batch 件ごとに1回 fsync する。"""

    def __init__(self, path, batch=100, fsync=os.fsync):
        if batch < 1:
            raise ValueError("batch は1以上")
        self.batch = batch
        self._fsync = fsync
        self.fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        self.written = 0        # write した件数
        self.durable = 0        # fsync が終わった件数（電源が切れても残る、と言える件数）
        self.fsync_calls = 0

    def append(self, record):
        if self.fd is None:
            raise ValueError("閉じたログには書けません")
        os.write(self.fd, (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8"))
        self.written += 1
        if self.written - self.durable >= self.batch:
            self.sync()

    def sync(self):
        if self.fd is None or self.durable == self.written:
            return
        self._fsync(self.fd)
        self.fsync_calls += 1
        self.durable = self.written

    def at_risk(self):
        """電源が切れたら消えるかもしれない件数。"""
        return self.written - self.durable

    def close(self):
        if self.fd is not None:
            self.sync()
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
