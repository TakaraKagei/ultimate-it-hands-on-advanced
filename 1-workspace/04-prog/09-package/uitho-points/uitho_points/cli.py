import argparse
from importlib.metadata import version

from uitho_points.core import earn


def main(argv=None):
    ap = argparse.ArgumentParser(prog="uitho-points")
    ap.add_argument("total", type=int)
    ap.add_argument("rank", choices=["gold", "normal"])
    ap.add_argument("--campaign", action="store_true")
    ap.add_argument("--version", action="version", version=version("uitho-points"))
    a = ap.parse_args(argv)
    print(earn(a.total, a.rank, campaign=a.campaign))
