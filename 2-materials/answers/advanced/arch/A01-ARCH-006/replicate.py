"""A01-ARCH-006-H2 模範解答：Raft のログの複製と、確定（commit）の規則。ログの番号は 1 から数える。"""


def on_append_entries(log, prev_index, prev_term, entries):
    """log：[{"term", "cmd"}, ...]。リーダーの「prev_index 番目は prev_term」と、自分のログが合うか確かめ、
    合えば entries を続けて書く。食い違う項目があれば、そこから後ろを捨ててから書く。
    戻り値：(成功したか, 新しいログ)。元の log は書きかえない。"""
    if prev_index > len(log):
        return False, list(log)
    if prev_index > 0 and log[prev_index - 1]["term"] != prev_term:
        return False, list(log)
    new = list(log)
    for k, e in enumerate(entries):
        i = prev_index + k            # 0 から数えた位置
        if i < len(new):
            if new[i]["term"] == e["term"]:
                continue
            del new[i:]
        new.append(dict(e))
    return True, new


def commit_index(match, log, term, n, current):
    """リーダーが確定できる、いちばん大きな番号。match：ほかの台ごとの「ここまで同じ」番号（リーダー自身は含まない）。
    過半数（リーダーを含む）がその番号まで持っていて、しかもその項目が今の term のものだけを確定する。"""
    need = n // 2 + 1
    for N in range(len(log), current, -1):
        if log[N - 1]["term"] != term:
            continue
        have = 1 + sum(1 for m in match.values() if m >= N)
        if have >= need:
            return N
    return current
