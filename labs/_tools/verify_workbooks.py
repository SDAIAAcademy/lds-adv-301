# /// script
# requires-python = ">=3.11"
# dependencies = ["formulas>=1.2", "openpyxl>=3.1"]
# ///
"""Evaluate the formulas of the course workbooks with a spreadsheet engine and compare them with check.py.

    uv run labs/_tools/verify_workbooks.py

No spreadsheet application is needed: the formulas package computes every cell from its formula. The
business-case workbooks are also recomputed after changing price and demand cells, as the committee does.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import formulas
import openpyxl

LABS = Path(__file__).resolve().parents[1]
# Working copies go to a temporary folder (set TMP to keep it in a folder of your choice); it is removed at the end.
WORK = Path(tempfile.mkdtemp(prefix="lds301_wb_"))
_N = 0
FILES = LABS / "files"
sys.path.insert(0, str(LABS / "solutions"))
import bcmodel as BM  # noqa: E402


def evaluate(path: Path, changes: dict[str, float] | None = None) -> dict:
    """Return {'SHEET!CELL': value} after applying changes to the Inputs sheet (by input name)."""
    global _N
    _N += 1
    if True:
        work = WORK / f"{_N}_{path.name}"
        shutil.copy(path, work)
        if changes:
            wb = openpyxl.load_workbook(work)
            ws = wb["Inputs"]
            for row in ws.iter_rows(min_row=2):
                if row[0].value in changes:
                    row[1].value = changes[row[0].value]
            wb.save(work)
        model = formulas.ExcelModel().loads(str(work)).finish()
        sol = model.calculate()
        out = {}
        for k, v in sol.items():
            key = k.split("]")[-1].replace("'", "").upper()
            try:
                out[key] = v.value[0, 0]
            except Exception:
                pass
        del model, sol
        import gc
        gc.collect()
        return out


def cell(res: dict, sheet: str, ref: str):
    return res[f"{sheet.upper()}!{ref.upper()}"]


def find_row(path: Path, label: str) -> int:
    ws = openpyxl.load_workbook(path)["Model"]
    for row in ws.iter_rows(min_col=1, max_col=1):
        if row[0].value == label:
            return row[0].row
    raise KeyError(label)


def close(a, b, tol=1.0) -> bool:
    return abs(float(a) - float(b)) <= tol


def check_business_case(path: Path, inp: dict, changes: list[tuple[str, dict]]) -> None:
    npv_row, pb_row, be_row = find_row(path, "NPV"), find_row(path, "payback_year"), find_row(path, "break_even_subscribers_per_year")
    for label, factors in [("base", {}), *changes]:
        alt = dict(inp)
        new = {}
        for k, f in factors.items():
            alt[k] = inp[k] * f
            new[k] = alt[k]
        res = evaluate(path, new)
        py = BM.model(alt)
        npv = cell(res, "Model", f"B{npv_row}")
        pb = cell(res, "Model", f"B{pb_row}")
        be = cell(res, "Model", f"B{be_row}")
        ok = close(npv, py["npv"]) and str(pb) == str(py["payback"]) and int(be) == py["be_subs"]
        print(f"{path.name} [{label}] NPV {float(npv):,.0f} (python {py['npv']:,.0f}), payback {pb} ({py['payback']}), break-even {be} ({py['be_subs']}) {'OK' if ok else 'MISMATCH'}")
        assert ok


def check_valuation() -> None:
    import check as C  # noqa: E402
    path = FILES / "valuation_start.xlsx"
    res = evaluate(path)
    cost = cell(res, "Cost", "F10")
    market = cell(res, "Market", "B12")
    print(f"valuation_start.xlsx cost {float(cost):,.0f} (python {C.cost_estimate():,.0f}), market {float(market):,.0f} (python {C.market_estimate()[0]:,.0f})")
    assert close(cost, C.cost_estimate()) and close(market, C.market_estimate()[0])
    ref = evaluate(LABS / "solutions" / "valuation_reference.xlsx")
    income, weighted = cell(ref, "Income", "J8"), cell(ref, "Reconcile", "B6")
    c, m, i = C.cost_estimate(), C.market_estimate()[0], C.income_estimate()[0]
    print(f"valuation_reference.xlsx income {float(income):,.0f} (python {i:,.0f}), weighted {float(weighted):,.0f} (python {0.2 * c + 0.3 * m + 0.5 * i:,.0f})")
    assert close(income, i) and close(weighted, 0.2 * c + 0.3 * m + 0.5 * i)


def main() -> None:
    check_valuation()
    a_changes = [("prices -20%", {"price_basic": 0.8, "price_pro": 0.8, "price_ent": 0.8}),
                 ("first-year buyers -30%", {"buyers_basic_y1": 0.7, "buyers_pro_y1": 0.7, "buyers_ent_y1": 0.7})]
    check_business_case(FILES / "business_case_reference.xlsx", BM.product_a(), a_changes)
    print("all workbook formulas agree with check.py")
    import gc
    gc.collect()
    shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
