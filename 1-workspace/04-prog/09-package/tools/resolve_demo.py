"""社内のパッケージの一覧（index）で、あなたの verspec.resolve を試す。

    python 04-prog/09-package/tools/resolve_demo.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import verspec  # noqa: E402

INDEX = {
    "uitho-points": {"1.8.0": [], "1.9.2": [], "2.0.0": [], "2.1.0": [], "2.2.0rc1": []},
    "uitho-coupon": {"1.3.0": ["uitho-points>=1.8,<2"], "1.4.1": ["uitho-points~=1.9"],
                     "2.0.0": ["uitho-points>=2.1", "uitho-money>=1.2"]},
    "uitho-money": {"1.0.0": [], "1.2.0": [], "1.3.0": []},
    "uitho-receipt": {"0.9.0": ["uitho-money<1.2"], "1.0.0": ["uitho-money>=1.3", "uitho-points>=2.0"]},
}
SERVICES = {
    "注文サービス": ["uitho-points>=2.0", "uitho-coupon"],
    "レジ": ["uitho-coupon<2", "uitho-receipt"],
    "古い会員サイト": ["uitho-points<2", "uitho-receipt>=1.0"],
}
for name, reqs in SERVICES.items():
    try:
        print(f"{name}：{verspec.resolve(INDEX, reqs)}")
    except verspec.ResolutionError as e:
        print(f"{name}：解けない → {e}")
