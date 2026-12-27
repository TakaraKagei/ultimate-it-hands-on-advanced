"""A01-ARCH-006-H1 模範解答：Raft の選挙の規則。"""


def majority(n):
    """n 台のうちの過半数。"""
    return n // 2 + 1


def election_timeout(rnd, low=150, high=300):
    """選挙を始めるまでの待ち時間（ミリ秒）。台ごとにばらばらにする。"""
    return rnd.uniform(low, high)


def log_up_to_date(my_last_term, my_last_index, c_last_term, c_last_index):
    """候補のログが、自分のログと同じかそれより新しいか。最後の項目の term を先に比べ、同じなら長さで比べる。"""
    if c_last_term != my_last_term:
        return c_last_term > my_last_term
    return c_last_index >= my_last_index


def on_request_vote(me, req):
    """me：{term, voted_for, last_term, last_index}。req：{term, candidate, last_term, last_index}。
    戻り値：(投票したか, 新しい term, 新しい voted_for)。"""
    term, voted = me["term"], me["voted_for"]
    if req["term"] < term:
        return False, term, voted
    if req["term"] > term:
        term, voted = req["term"], None
    ok = voted in (None, req["candidate"]) and log_up_to_date(me["last_term"], me["last_index"], req["last_term"], req["last_index"])
    if ok:
        voted = req["candidate"]
    return ok, term, voted
