"""振り分け先が元気かを決める（A01-NET-005-H2 の模範解答）。"""

import threading


class Health:
    """能動的な確認（check）と、実際の返事の観察（observe）から、使ってよいかを決める。

    rise 回続けて成功したら戻す・fall 回続けて失敗したら外す。
    実際の返事で、5xx か接続の失敗が eject_after 回続いたら、eject_s 秒のあいだ外す。
    """

    def __init__(self, rise=2, fall=3, eject_after=5, eject_s=10.0):
        if min(rise, fall, eject_after) < 1 or eject_s < 0:
            raise ValueError("rise・fall・eject_after は1以上、eject_s は0以上")
        self.rise, self.fall, self.eject_after, self.eject_s = rise, fall, eject_after, eject_s
        self._s = {}
        self._lock = threading.Lock()

    def _st(self, b):
        return self._s.setdefault(b, {"up": True, "ok": 0, "ng": 0, "errors": 0, "until": 0.0})

    def check(self, backend, ok, now=0.0):
        """能動的な確認の結果を入れる。状態が変われば "down" か "up"、変わらなければ None。"""
        with self._lock:
            s = self._st(backend)
            if ok:
                s["ok"], s["ng"] = s["ok"] + 1, 0
                if not s["up"] and s["ok"] >= self.rise:
                    s["up"] = True
                    return "up"
            else:
                s["ng"], s["ok"] = s["ng"] + 1, 0
                if s["up"] and s["ng"] >= self.fall:
                    s["up"] = False
                    return "down"
            return None

    def observe(self, backend, status, now=0.0):
        """実際の返事を入れる。status は HTTP の状態コード、接続できなければ None。外したら True。"""
        with self._lock:
            s = self._st(backend)
            if status is None or status >= 500:
                s["errors"] += 1
                if s["errors"] >= self.eject_after:
                    s["errors"] = 0
                    s["until"] = now + self.eject_s
                    return True
            else:
                s["errors"] = 0
            return False

    def is_up(self, backend, now=0.0):
        with self._lock:
            s = self._st(backend)
            return s["up"] and now >= s["until"]
