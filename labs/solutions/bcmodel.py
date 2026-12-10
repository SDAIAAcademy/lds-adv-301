"""The business-case model of the labs and the capstone, in Python, cell for cell like the workbooks.

Used by check.py. labs/_tools/verify_workbooks.py evaluates the workbook formulas and compares them with this.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

FILES = Path(__file__).resolve().parents[1] / "files"


def _inputs(path: Path) -> dict:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["name"]: float(r["value"]) for r in csv.DictReader(f)}


def product_a() -> dict:
    return _inputs(FILES / "business_case_inputs.csv")


def xl_round(x: float) -> int:
    """Spreadsheet ROUND(x, 0): halves away from zero."""
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def tiers(inp: dict) -> list[tuple[str, str, str]]:
    if "price_basic" in inp:
        return [("price_basic", "buyers_basic_y1", "cts_basic"), ("price_pro", "buyers_pro_y1", "cts_pro"),
                ("price_ent", "buyers_ent_y1", "cts_ent")]
    return [("price_feed", "buyers_feed_y1", "cts_feed"), ("price_bulk", "buyers_bulk_y1", "cts_bulk")]


def model(inp: dict) -> dict:
    ts = tiers(inp)
    subs = []
    for _, b, _ in ts:
        row = [0, inp[b]]
        for y in range(2, 6):
            row.append(xl_round(row[-1] * (1 - inp["churn"]) + inp[b] * inp["new_share"]))
        subs.append(row)
    revenue = [sum(subs[i][y] * inp[p] for i, (p, _, _) in enumerate(ts)) for y in range(6)]
    gov = inp.get("gov_users", 0) * inp.get("cts_gov", 0)
    cts = [0 if y == 0 else sum(subs[i][y] * inp[c] for i, (_, _, c) in enumerate(ts)) + gov for y in range(6)]
    fixed = [inp["build_cost"] + inp["compliance_y0"]] + [inp["run_fixed"] + inp["compliance_run"]] * 5
    net = [revenue[y] - cts[y] - fixed[y] for y in range(6)]
    cum = []
    for y in range(6):
        cum.append(net[y] + (cum[-1] if cum else 0))
    disc = [net[y] / (1 + inp["discount_rate"]) ** y for y in range(6)]
    npv = sum(disc)
    payback = next((y for y in range(6) if cum[y] >= 0), "لا تتعادل")
    n3 = sum(subs[i][3] for i in range(len(ts)))
    contrib = sum(subs[i][3] * (inp[p] - inp[c]) for i, (p, _, c) in enumerate(ts)) / n3
    be = math.ceil(round((inp["run_fixed"] + inp["compliance_run"] + gov) / contrib, 9))  # spreadsheets keep 15 significant digits
    return {"subs": subs, "revenue": revenue, "cts": cts, "fixed": fixed, "net": net, "cum": cum,
            "npv": npv, "payback": payback, "contrib_y3": contrib, "be_subs": be}


SENSITIVITY_A = [
    ("prices -20% / +20%", ("price_basic", "price_pro", "price_ent"), 0.8, 1.2),
    ("first-year buyers -30% / +30%", ("buyers_basic_y1", "buyers_pro_y1", "buyers_ent_y1"), 0.7, 1.3),
    ("churn x1.5 / x0.5", ("churn",), 1.5, 0.5),
    ("cost to serve +30% / -30%", ("cts_basic", "cts_pro", "cts_ent"), 1.3, 0.7),
    ("build cost +30% / -30%", ("build_cost",), 1.3, 0.7),
    ("fixed running cost +20% / -20%", ("run_fixed",), 1.2, 0.8),
]
