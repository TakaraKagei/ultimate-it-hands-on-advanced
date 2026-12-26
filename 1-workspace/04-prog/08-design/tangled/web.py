from tangled import db, mail, models, pricing


def handle(request):
    """request = {"member": "M1", "items": [...], "coupon": None}"""
    order = models.Order(request["member"], request["items"], request.get("coupon"))
    order.check_items()
    subtotal, discount, total = pricing.calc(order.member_id, order.items, order.coupon)
    order.total = total
    db.add_order(order)
    mail.send_receipt(order.member_id, total)
    return {"member": order.member_id, "items": list(order.items), "subtotal": subtotal, "discount": discount,
            "total": total}


def daily(day):
    return db.sales_on(day)
