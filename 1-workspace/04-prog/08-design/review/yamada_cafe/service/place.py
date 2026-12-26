from yamada_cafe.domain.order import Order, price


def place(member, items, coupon=None):
    from yamada_cafe.infra.mailer import Mailer  # テストのとき差しかえやすいように、ここで読む
    _, _, total = price(items, member["rank"], coupon)
    order = Order(member["id"], items, total)
    order.save()
    Mailer().send(member["email"], f"合計 {total}円")
    return order
