from uitho_points import earn


def test_earn():
    assert earn(1000, {"rank": "gold"}) == 50
