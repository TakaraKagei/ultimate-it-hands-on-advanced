"""練習用の 2 万人の会員（決まった乱数で作るので、毎回同じ）。app はアプリの版。最初の 30 人は社員。"""

import random


def users(n=20000, seed=1508):
    rnd = random.Random(seed)
    return [{"id": f"u{i:05d}", "app": rnd.choices(["4.2", "4.1", "3.9"], [70, 22, 8])[0], "staff": i < 30} for i in range(n)]


def bug_old_app(user):
    """受け取り時間の画面に、古いアプリ（3.9）でだけ落ちる不具合がある。"""
    return user["app"] == "3.9"
