from yamada_cafe.domain import order as order_module  # 名前ではなくモジュールを読むと、循環でもエラーにならない

LISTENERS = []


def order_placed(order: "order_module.Order"):
    for f in LISTENERS:
        f(order)
