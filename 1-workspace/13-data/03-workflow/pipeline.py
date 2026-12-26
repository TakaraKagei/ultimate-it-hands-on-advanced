"""13-03 の夜の処理（作り物）。最初からあるファイル。

日付ごとに、次の 8 つの仕事（タスク）を動かす。矢印は「先に終わっていること」。

    extract_sales ──→ validate ──→ load ──→ aggregate ──→ forecast ──→ report
    extract_stores ─┘                          ↑
    extract_weather ───────────────────────────┘                       notify（いつも最後）

仕事は out/<日付>/<仕事>.json に結果を書く。中身は、時間がかかる代わりに time.sleep をしない、作り物。
fixtures/daily.json の "flaky" にある仕事は、その回数だけ一時的に失敗する（回線が切れた、など）。
"""

import json
from pathlib import Path

L = Path(__file__).resolve().parent
DAILY = {k: v for k, v in json.loads((L / "fixtures" / "daily.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}

DEPS = {
    "extract_sales": [],
    "extract_stores": [],
    "extract_weather": [],
    "validate": ["extract_sales", "extract_stores"],
    "load": ["validate"],
    "aggregate": ["load", "extract_weather"],
    "forecast": ["aggregate"],
    "report": ["forecast"],
    "notify": ["report"],
}
TRIGGER = {"notify": "all_done"}           # notify は、前の仕事が失敗しても動く。ほかは all_success
DURATION = {"extract_sales": 12, "extract_stores": 2, "extract_weather": 30, "validate": 4, "load": 9,
            "aggregate": 15, "forecast": 20, "report": 3, "notify": 1}      # かかる分（作り物）


class TransientError(Exception):
    """やり直せば通るかもしれない失敗。"""


class DataError(Exception):
    """やり直しても通らない失敗（データが壊れている）。"""


_fails = {}


def reset_flaky():
    _fails.clear()


def _flaky(day, task):
    n = DAILY[day]["flaky"].count(task)
    k = _fails.get((day, task), 0)
    if k < n:
        _fails[(day, task)] = k + 1
        raise TransientError(f"{task}: 回線が切れた（{k + 1} 回目）")


def run_task(task, day, inputs):
    """1 つの仕事を動かし、結果の dict を返す。inputs は {前の仕事: その結果}。"""
    _flaky(day, task)
    d = DAILY[day]
    if task == "extract_sales":
        return {"files": d["files"], "sales": d["sales"]}
    if task == "extract_stores":
        return {"stores": 120}
    if task == "extract_weather":
        return {"rain_mm": {"2026-12-01": 0, "2026-12-02": 3, "2026-12-03": 12, "2026-12-04": 0}[day]}
    if task == "validate":
        if d["gate"] == "stop":
            raise DataError("検品で stop：店舗 77 の単位・7 店が届かない")
        return {"gate": d["gate"], "files": inputs["extract_sales"]["files"], "sales": inputs["extract_sales"]["sales"]}
    if task == "load":
        return {"rows": inputs["validate"]["files"] * 8, "sales": inputs["validate"]["sales"]}
    if task == "aggregate":
        return {"sales": inputs["load"]["sales"], "rain_mm": inputs["extract_weather"]["rain_mm"]}
    if task == "forecast":
        return {"next_day": round(inputs["aggregate"]["sales"] * (0.97 if inputs["aggregate"]["rain_mm"] > 5 else 1.0))}
    if task == "report":
        return {"text": f"{day} の売上 {inputs['forecast']['next_day']:,} 円（予測）"}
    if task == "notify":
        return {"sent": True}
    raise KeyError(task)
