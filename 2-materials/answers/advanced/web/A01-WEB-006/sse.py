"""Server-Sent Events の書き方と読み方（A01-WEB-006-H2 の模範解答）。"""


def format_event(data, event=None, id=None, retry=None):
    lines = []
    if event is not None:
        lines.append(f"event: {event}")
    if id is not None:
        lines.append(f"id: {id}")
    if retry is not None:
        lines.append(f"retry: {int(retry)}")
    for line in str(data).replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        lines.append(f"data: {line}")
    return "\n".join(lines) + "\n\n"


def comment(text=""):
    return f": {text}\n"


class SSEParser:
    def __init__(self):
        self.buf = ""
        self.data = []
        self.event = ""
        self.last_id = ""
        self.retry = None
        self._cr = False

    def feed(self, text):
        """届いた文字列を入れ、そろったイベント（{"type", "data", "id"}）のリストを返す。"""
        out = []
        if self._cr and text.startswith("\n"):
            text = text[1:]
        self._cr = text.endswith("\r")
        self.buf += text
        while True:
            idx = [i for i in (self.buf.find("\r"), self.buf.find("\n")) if i >= 0]
            if not idx:
                break
            i = min(idx)
            line, rest = self.buf[:i], self.buf[i + 1:]
            if self.buf[i] == "\r" and rest.startswith("\n"):
                rest = rest[1:]
            self.buf = rest
            ev = self._line(line)
            if ev is not None:
                out.append(ev)
        return out

    def _line(self, line):
        if line == "":
            if not self.data:
                self.event = ""
                return None
            ev = {"type": self.event or "message", "data": "\n".join(self.data), "id": self.last_id}
            self.data, self.event = [], ""
            return ev
        if line.startswith(":"):
            return None
        name, colon, value = line.partition(":")
        if colon and value.startswith(" "):
            value = value[1:]
        if name == "data":
            self.data.append(value)
        elif name == "event":
            self.event = value
        elif name == "id":
            if "\x00" not in value:
                self.last_id = value
        elif name == "retry":
            if value.isascii() and value.isdigit():
                self.retry = int(value)
        return None
