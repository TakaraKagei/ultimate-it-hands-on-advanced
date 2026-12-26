"""みんなが使う便利な関数。"""

from yamada_cafe.infra.mailer import Mailer


def yen(n):
    return f"{n:,}円"


def log(msg, alert=False):
    print(msg)
    if alert:
        Mailer().send("ops@example.com", msg)
