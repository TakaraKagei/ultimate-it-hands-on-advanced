"""2つの測定結果を比べ、「速くなった」と言えるかを判断する（A01-START-003-H2 の模範解答）。"""

import random
import statistics
import sys
from pathlib import Path


def load(path: str | Path) -> list[float]:
    """1行に1つの秒数が書かれたファイルを読む。空行と # で始まる行は飛ばす。"""
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(float(line))
    return out


def ratio(before: list[float], after: list[float]) -> float:
    """中央値の比（after / before）。1より小さければ after のほうが速い。"""
    return statistics.median(after) / statistics.median(before)


def bootstrap_ratio(before: list[float], after: list[float], *, rounds: int = 2000, seed: int = 0,
                    level: float = 95) -> tuple[float, float]:
    """ブートストラップで、中央値の比の信頼区間（level %）を求める。"""
    rng = random.Random(seed)
    ratios = sorted(
        statistics.median(rng.choices(after, k=len(after))) / statistics.median(rng.choices(before, k=len(before)))
        for _ in range(rounds)
    )
    cut = (100 - level) / 2 / 100
    return ratios[int(rounds * cut)], ratios[min(rounds - 1, int(rounds * (1 - cut)))]


def verdict(low: float, high: float) -> str:
    if high < 1:
        return "速くなった"
    if low > 1:
        return "遅くなった"
    return "差があるとは言えない"


def main(argv: list[str]) -> int:
    before, after = load(argv[1]), load(argv[2])
    low, high = bootstrap_ratio(before, after)
    print(f"中央値の比 after/before = {ratio(before, after):.3f}（95%の区間 {low:.3f}〜{high:.3f}）")
    print(f"判断：{verdict(low, high)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
