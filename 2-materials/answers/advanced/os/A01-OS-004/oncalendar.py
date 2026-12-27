"""A01-OS-004-H1 模範解答：systemd の OnCalendar= の、次に動く時刻を計算する（よく使う書き方だけ）。"""

from datetime import datetime, timedelta

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SHORTHANDS = {
    "minutely": "*-*-* *:*:00",
    "hourly": "*-*-* *:00:00",
    "daily": "*-*-* 00:00:00",
    "weekly": "Mon *-*-* 00:00:00",
    "monthly": "*-*-01 00:00:00",
    "yearly": "*-01-01 00:00:00",
}


def parse_field(text, lo, hi):
    """'*'・'5'・'1,15'・'1..5'・'0/15'・'*/10' を、数の集合にする。"""
    out = set()
    for part in text.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
            if part == "*":
                part = str(lo)
            if ".." not in part:
                part = f"{part}..{hi}"
        if part == "*":
            a, b = lo, hi
        elif ".." in part:
            a, b = (int(x) for x in part.split(".."))
        else:
            a = b = int(part)
        if not (lo <= a <= hi and lo <= b <= hi):
            raise ValueError(f"範囲の外です：{text}")
        out.update(range(a, b + 1, step))
    return out


def parse_weekdays(text):
    out = set()
    for part in text.split(","):
        if ".." in part:
            a, b = (WEEKDAYS.index(x[:3].title()) for x in part.split(".."))
            out.update(range(a, b + 1))
        else:
            out.add(WEEKDAYS.index(part[:3].title()))
    return out


def parse(spec):
    """{'weekdays', 'year', 'month', 'day', 'hour', 'minute', 'second'} の辞書（weekdays は None なら毎日）。"""
    spec = SHORTHANDS.get(spec.strip(), spec.strip())
    tokens = spec.split()
    weekdays = None
    if tokens and tokens[0][0].isalpha():
        weekdays = parse_weekdays(tokens.pop(0))
    date, time = "*-*-*", "00:00:00"
    for t in tokens:
        if ":" in t:
            time = t
        elif "-" in t:
            date = t
        else:
            raise ValueError(f"読めません：{t}")
    d = date.split("-")
    if len(d) == 2:
        d = ["*"] + d
    t = time.split(":")
    if len(t) == 2:
        t = t + ["00"]
    return {"weekdays": weekdays,
            "year": None if d[0] == "*" else parse_field(d[0], 1970, 2199),
            "month": parse_field(d[1], 1, 12), "day": parse_field(d[2], 1, 31),
            "hour": parse_field(t[0], 0, 23), "minute": parse_field(t[1], 0, 59),
            "second": parse_field(t[2], 0, 59)}


def _day_ok(p, day):
    return ((p["year"] is None or day.year in p["year"]) and day.month in p["month"]
            and day.day in p["day"] and (p["weekdays"] is None or day.weekday() in p["weekdays"]))


def next_elapse(spec, after):
    """after より後（after は含まない）で、spec に合う最初の時刻。5 年先までに無ければ None。"""
    p = parse(spec) if isinstance(spec, str) else spec
    day = after.replace(hour=0, minute=0, second=0, microsecond=0)
    for _ in range(366 * 5):
        if _day_ok(p, day):
            for h in sorted(p["hour"]):
                for m in sorted(p["minute"]):
                    for s in sorted(p["second"]):
                        t = day.replace(hour=h, minute=m, second=s)
                        if t > after:
                            return t
        day += timedelta(days=1)
    return None


def iterations(spec, after, n):
    p = parse(spec)
    out, t = [], after
    for _ in range(n):
        t = next_elapse(p, t)
        if t is None:
            break
        out.append(t)
    return out


def missed(spec, last, now):
    """last（前に動いた時刻）より後で、now までに来るはずだった回数。"""
    p = parse(spec)
    n, t = 0, last
    while True:
        t = next_elapse(p, t)
        if t is None or t > now:
            return n
        n += 1


def runs_at_boot(spec, last, now, persistent):
    """パソコンが止まっていて now に起きたとき、すぐに動く回数。Persistent=true なら、逃した分を 1 回だけ。"""
    return 1 if persistent and missed(spec, last, now) > 0 else 0


def parse_line(line):
    """systemd-analyze calendar の『Next elapse: Mon 2026-12-28 02:30:00 JST』から datetime を取り出す。"""
    parts = line.split(":", 1)[1].split()
    return datetime.strptime(parts[1] + " " + parts[2], "%Y-%m-%d %H:%M:%S")
