"""A01-AIDEV-008-H2 模範解答：機能フラグで、少しずつ公開し、悪ければすぐ止める。"""

import hashlib


def bucket(flag, user_id):
    """0 以上 100 未満の数。同じフラグと人なら、いつも同じ。"""
    h = hashlib.sha256(f"{flag}:{user_id}".encode()).digest()
    return int.from_bytes(h[:8], "big") % 10000 / 100


def enabled(conf, user):
    """conf：{name, percent, kill, allow, deny}。止める（kill）→ 除く → 許す → 割合 の順で決める。"""
    if conf.get("kill"):
        return False
    if user["id"] in conf.get("deny", ()):
        return False
    if user["id"] in conf.get("allow", ()) or (conf.get("staff") and user.get("staff")):
        return True
    return bucket(conf["name"], user["id"]) < conf.get("percent", 0)


def monotonic(users, flag, low, high):
    """low % で有効だった人が、high % でも全員有効か（割合を上げても、一度見せた人から取り上げない）。"""
    a = {u["id"] for u in users if enabled({"name": flag, "percent": low}, u)}
    b = {u["id"] for u in users if enabled({"name": flag, "percent": high}, u)}
    return a <= b


def rollout(users, flag, stages, is_error, threshold=0.02, min_users=50):
    """段階ごとに公開する人を広げ、その段階で有効な人のエラーの割合が threshold を超えたら止める。
    stages：[{"percent": 5}, {"staff": True, "percent": 0}, ...]。
    戻り値：{stages: [{percent, staff, enabled, errors, rate}], stopped_at, affected}。affected は、エラーに当たった人の合計。"""
    out, affected, seen = [], 0, set()
    for st in stages:
        conf = {"name": flag, "percent": st.get("percent", 0), "staff": st.get("staff", False)}
        on = [u for u in users if enabled(conf, u)]
        errs = [u for u in on if is_error(u)]
        new_errs = [u for u in errs if u["id"] not in seen]
        seen.update(u["id"] for u in errs)
        affected += len(new_errs)
        rate = len(errs) / len(on) if on else 0.0
        out.append({"percent": conf["percent"], "staff": conf["staff"], "enabled": len(on), "errors": len(errs), "rate": round(rate, 4)})
        if len(on) >= min_users and rate > threshold:
            return {"stages": out, "stopped_at": len(out) - 1, "affected": affected}
    return {"stages": out, "stopped_at": None, "affected": affected}
