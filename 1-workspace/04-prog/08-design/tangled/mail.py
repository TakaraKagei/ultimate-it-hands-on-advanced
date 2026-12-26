from pathlib import Path

from tangled import db

LOG = Path("out/mail.log")


def send_receipt(member_id, total):
    m = db.get_member(member_id)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{m['email']}\t{m['name']}様 ご注文ありがとうございます。合計 {total}円\n")
