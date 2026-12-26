import argparse

from uitho_points.core import earn


def main(argv=None):
    ap = argparse.ArgumentParser(prog="uitho-points")
    ap.add_argument("total", type=int)
    ap.add_argument("rank", choices=["gold", "normal"])
    a = ap.parse_args(argv)
    print(earn(a.total, {"rank": a.rank}))
