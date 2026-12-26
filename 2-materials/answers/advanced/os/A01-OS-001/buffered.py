"""書き込みをためて、システムコールの回数を減らす（A01-OS-001-H2 の模範解答）。"""


class BufferedLog:
    """write(データ) で書いた bytes をためておき、size バイトを超えたら、まとめて書き出す。

    raw_write は、os.write(fd, data) のような「書けたバイト数を返す関数」。
    一度に全部を書けるとは限らない（書けたのが一部だけのこともある）ので、残りをくり返し書く。
    """

    def __init__(self, raw_write, size=65536):
        self.raw_write = raw_write
        self.size = size
        self.buf = bytearray()
        self.calls = 0
        self.closed = False

    def write(self, data):
        if self.closed:
            raise ValueError("閉じたあとには書けません")
        self.buf += data
        if len(self.buf) >= self.size:
            self.flush()
        return len(data)

    def flush(self):
        view = memoryview(self.buf)
        done = 0
        while done < len(view):
            n = self.raw_write(bytes(view[done:]))
            self.calls += 1
            if n is None or n <= 0:
                raise OSError("書き込めませんでした")
            done += n
        view.release()
        self.buf.clear()

    def close(self):
        if not self.closed:
            self.flush()
            self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
