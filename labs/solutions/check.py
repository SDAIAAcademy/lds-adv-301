# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Reference solution of every lab, computed from the course files, with assertions.

    uv run labs/solutions/check.py              # every lab
    uv run labs/solutions/check.py 1.2 3.3      # some labs

Every number in the lab keys (the trainer block of each lab page), the debrief slides and the bank comes from this script. It uses the Python
standard library only and writes nothing to disk. No lab calls a language model. The judgements a participant
writes in words (a product form, a licence clause, an approval) are keyed here as rules over the files, and
explained in the trainer block of each lab page.
"""
from __future__ import annotations

import csv
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parent
FILES = LABS / "files"
sys.path.insert(0, str(HERE))
import bcmodel as BM  # noqa: E402

RUN = {}


def lab(lab_id):
    def wrap(fn):
        RUN[lab_id] = fn
        return fn
    return wrap


def read(name: str) -> list[dict]:
    with open(FILES / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sar(x: float) -> str:
    return f"{x:,.0f}"


# ------------------------------------------------------------------ Day 1

PRODUCT_KEY = {
    # idea: (form, lever, verdict)
    "I01": ("بيانات خام", "بيع", "يُرفض: بيانات خام، والسياسة تقصر الإيرادات على المنتجات والخدمات"),
    "I02": ("منتج تحليلي", "تغليف", "منتج"),
    "I03": ("واجهة برمجية", "تغليف", "منتج"),
    "I04": ("مجموعة بيانات مشتقة تُحدَّث", "تغليف", "منتج؛ والجهات الحكومية دون مقابل"),
    "I05": ("خدمة رؤى", "بيع", "خدمة"),
    "I06": ("تحسين داخلي", "تحسين", "قيمة داخلية لا إيراد"),
    "I07": ("خدمة رؤى", "بيع", "خدمة"),
    "I08": ("بيانات مفتوحة", "بيع", "يُرفض: بيانات مفتوحة منشورة دون مقابل"),
    "I09": ("مشاركة حكومية", "تغليف", "دون مقابل: المستفيد جهة حكومية"),
    "I10": ("منتج تحليلي", "تغليف", "منتج"),
}


@lab("1.1")
def lab_1_1():
    ideas = read("offer_ideas.csv")
    assert len(ideas) == 10
    c = Counter(v[1] for v in PRODUCT_KEY.values())
    print("levers:", dict(c))
    rejected = [k for k, v in PRODUCT_KEY.items() if v[2].startswith("يُرفض")]
    print("rejected as not a product:", rejected)
    assert rejected == ["I01", "I08"]
    print("no fee (government beneficiary):", [i["idea_id"] for i in ideas if i["beneficiary"] == "جهة حكومية"])


QUAL_FRESH = {"لحظي": 20, "يومي": 16, "أسبوعي": 10, "شهري": 6, "مرة واحدة": 2}
DOC = {"كامل": 20, "جزئي": 10, "لا يوجد": 0}
SUBS = {"قليلة": 30, "متوسطة": 15, "كثيرة": 0}


def readiness(a: dict) -> dict:
    comp = float(a["completeness_pct"])
    err = float(a["error_rate_pct"])
    q = min(30.0, max(0.0, (comp - 90) * 3))
    q = max(0.0, q - 2 * max(0.0, err - 1))
    fresh = QUAL_FRESH[a["refresh"]]
    doc = DOC[a["documentation"]]
    hist = min(15.0, int(a["history_months"]) / 4)
    pers = 15 if a["personal_data"] == "لا" else 0
    total = round(q + fresh + doc + hist + pers, 1)
    out, gaps = [], []
    if a["classification"] in ("سري", "سري للغاية"):
        out.append("ب1: سري، خارج نطاق السياسة")
    if a["classification"] == "غير مصنف بعد":
        gaps.append("ب1: لم يعتمد المالك تصنيف المخرج")
    r = a["rights_of_use"]
    if r == "منشور بيانات مفتوحة":
        out.append("ب3: بيانات مفتوحة")
    elif r.startswith("يجمعها المشغل المتعاقد"):
        gaps.append("ب2: عقد المشغل لا يذكر إعادة الاستخدام (تعديل العقد)")
    elif r != "ملك للهيئة":
        out.append("ب2: " + r)
    if a["personal_data"] == "نعم":
        gaps.append("ب4: بيانات شخصية (تجميع وتقويم لإعادة التعرف)")
    value = min(40, int(a["external_enquiries_12m"]) * 2) + SUBS[a["substitutes"]] + min(30, int(a["buyer_segments"]) * 6)
    return {"id": a["asset_id"], "quality": round(q, 1), "fresh": fresh, "doc": doc, "hist": hist, "pers": pers,
            "readiness": total, "out": out, "gaps": gaps, "gates": out + gaps, "value": value,
            "invest": round(value * total / 100, 1)}


def scored() -> list[dict]:
    return [readiness(a) for a in read("assets.csv")]


@lab("1.2")
def lab_1_2():
    rows = scored()
    for r in rows:
        print(f"{r['id']}  readiness {r['readiness']:5.1f}  (q {r['quality']}, f {r['fresh']}, d {r['doc']}, h {r['hist']}, p {r['pers']})  gates: {'; '.join(r['gates']) or '-'}")
    out = [r["id"] for r in rows if r["out"]]
    print("taken out of the ranking by a gate:", out)
    assert out == ["A04", "A05", "A09", "A12", "A13", "A14", "A15"], out


@lab("1.3")
def lab_1_3():
    rows = scored()
    cand = sorted((r for r in rows if not r["out"]), key=lambda r: -r["invest"])
    for r in cand:
        print(f"{r['id']} value {r['value']:3d}  readiness {r['readiness']:5.1f}  invest {r['invest']:5.1f}  gaps: {'; '.join(r['gaps']) or 'none'}")
    top = [r["id"] for r in cand[:3]]
    print("three most investable:", top)
    assert top == ["A02", "A01", "A03"], top
    naive = sorted(rows, key=lambda r: -r["invest"])[:3]
    print("ranking without the gates would give:", [r["id"] for r in naive])


SALE_KEY = {
    "S01": ("يجوز", "منتج مجمع لجهة خاصة بسعر منشور غير تمييزي؛ بعد اعتماد تصنيف المخرج وتنسيق التسعير (ن9)"),
    "S02": ("لا يجوز بمقابل", "المستفيد جهة حكومية: لا يُفرض مقابل (ن3)؛ يُتاح عبر مشاركة البيانات"),
    "S03": ("لا يجوز", "بيانات خام (ن2) وشخصية"),
    "S04": ("لا يجوز بالحصرية", "الحصرية تخالف قاعدة الهيئة ه9 المبنية على الإتاحة دون تمييز ومنع الاحتكار (ن7)؛ يجوز ترخيص غير حصري"),
    "S05": ("لا يجوز", "بيانات مفتوحة منشورة: لا يُفرض عليها مقابل ولا يتأثر نشرها (ن4)"),
    "S06": ("لا يجوز", "سري: خارج نطاق السياسة (ن1)، وبيانات شخصية"),
    "S07": ("يجوز دون مقابل", "استخدام ثانوي للبحث عبر طلب مشاركة بحد أدنى من البيانات (ق1)؛ ليس بيعًا"),
    "S08": ("لا يجوز", "موافقة المشاركين محصورة في التخطيط، وحذف الأسماء ترميز لا إخفاء هوية (ق2)، وبيانات خام"),
}


@lab("1.4")
def lab_1_4():
    sales = read("sale_scenarios.csv")
    assert [s["scenario_id"] for s in sales] == list(SALE_KEY)
    for s in sales:
        v, why = SALE_KEY[s["scenario_id"]]
        print(f"{s['scenario_id']}  {v:18s} {why}")
    print("allowed with a fee:", [k for k, v in SALE_KEY.items() if v[0] == "يجوز"])


# ------------------------------------------------------------------ Day 2

WTP_MID = {"0": 0, "أقل من 25 ألفًا": 12500, "25 إلى 75 ألفًا": 50000, "75 إلى 150 ألفًا": 112500, "أكثر من 150 ألفًا": 150000}


def survey_dedup() -> tuple[list[dict], int]:
    rows = read("market_survey.csv")
    seen, out = set(), []
    for r in rows:
        if r["org_ref"] in seen:
            continue
        seen.add(r["org_ref"])
        out.append(r)
    return out, len(rows) - len(out)


@lab("2.1")
def lab_2_1():
    rows, dups = survey_dedup()
    print(f"responses {len(rows) + dups}, duplicates removed {dups}, organisations {len(rows)}")
    assert dups == 8
    by = defaultdict(list)
    for r in rows:
        by[r["sector"]].append(r)
    table = []
    for sector, rs in by.items():
        yes = [r for r in rs if r["interest"] == "نعم"]
        paying = [r for r in yes if WTP_MID[r["wtp_band_sar_per_year"]] > 0]
        med = statistics.median([WTP_MID[r["wtp_band_sar_per_year"]] for r in yes]) if yes else 0
        gran = Counter(r["granularity_needed"] for r in yes).most_common(1)[0][0] if yes else "-"
        use = Counter(r["main_use_case"] for r in yes).most_common(1)[0][0] if yes else "-"
        table.append((sector, len(rs), len(yes), len(paying), med, gran, use))
    for t in sorted(table, key=lambda t: -t[3]):
        print(f"{t[0]:38s} n {t[1]:3d}  yes {t[2]:3d}  yes and pays {t[3]:3d}  median wtp(yes) {sar(t[4]):>8s}  needs: {t[5]}  top use: {t[6]}")
    gov = [r for r in rows if r["sector"] == "جهات حكومية" and r["interest"] == "نعم" and WTP_MID[r["wtp_band_sar_per_year"]] > 0]
    print("government respondents who said they would pay (cannot be charged):", len(gov))
    # stretch: median wtp (yes) by size in the two largest paying segments
    for sector in [t[0] for t in sorted(table, key=lambda t: -t[3])[:2]]:
        for size in ("كبيرة", "متوسطة", "صغيرة"):
            v = [WTP_MID[r["wtp_band_sar_per_year"]] for r in by[sector] if r["interest"] == "نعم" and r["size"] == size]
            if v:
                print(f"   stretch {sector} / {size}: n {len(v)}, median wtp {sar(statistics.median(v))}")


@lab("2.2")
def lab_2_2():
    rows, _ = survey_dedup()
    # Demand estimate per use case: yes-and-pays organisations in the survey, as a share of the sector sample,
    # applied to the organisations in the city; here the survey is the evidence, so the estimate is the count.
    hourly = [r for r in rows if r["interest"] == "نعم" and WTP_MID[r["wtp_band_sar_per_year"]] > 0 and r["granularity_needed"] == "لكل ساعة لكل محطة"]
    daily = [r for r in rows if r["interest"] == "نعم" and WTP_MID[r["wtp_band_sar_per_year"]] > 0 and r["granularity_needed"] == "يومي لكل محطة"]
    for name, rs in (("hourly per station (API)", hourly), ("daily per station (dashboard)", daily)):
        sectors = Counter(r["sector"] for r in rs)
        med = statistics.median(WTP_MID[r["wtp_band_sar_per_year"]] for r in rs)
        print(f"{name}: {len(rs)} paying organisations, median wtp {sar(med)}; sectors {dict(sectors)}")
    # Government respondents cannot be charged (fee-free for government beneficiaries): take them out first.
    hp = [r for r in hourly if r["sector"] != "جهات حكومية"]
    dp = [r for r in daily if r["sector"] != "جهات حكومية"]
    api = math.floor(len(hp) / 4 + 0.5)
    dash = math.floor(len(dp) / 4 + 0.5)
    print(f"private paying organisations: hourly {len(hp)}, daily {len(dp)} (government taken out: they cannot be charged)")
    print(f"conversion assumption to state: 1 in 4 buys in year 1 -> {len(hp) / 4} -> {api} API buyers "
          f"(8 professional + 1 enterprise in the business case) and {len(dp) / 4} -> {dash} dashboard buyers (basic tier)")
    assert (len(hp), len(dp), api, dash) == (34, 10, 9, 3)


def cost_estimate() -> float:
    total = 0.0
    for r in read("cost_records.csv"):
        if r["replace_today"] == "نعم":
            total += float(r["amount_sar"]) * float(r["share_for_A02"]) * (1 - float(r["obsolescence_pct"]) / 100)
    return total


def annuity(rate: float, n: int) -> float:
    return (1 - (1 + rate) ** -n) / rate


def market_estimate() -> tuple[float, float, list]:
    used = []
    for r in read("comparables.csv"):
        if int(r["year"]) >= 2023 and r["exclusive"] == "لا":
            p = float(r["price_sar"]) / int(r["stations"]) * (1.25 if r["granularity"] == "يومي" else 1)
            used.append((r["comp_id"], p))
    med = statistics.median(p for _, p in used)
    return med * 64, med, used


def income_estimate() -> tuple[float, list]:
    pv, rows = 0.0, []
    for r in read("forecast.csv"):
        y = int(r["year"])
        rev = int(r["licensees_private"]) * float(r["avg_revenue_per_licensee_sar"])
        cf = rev - float(r["product_costs_sar"]) - rev * float(r["contributory_charge_pct"]) / 100
        d = cf / 1.1 ** y
        rows.append((y, rev, cf, d))
        pv += d
    return pv, rows


@lab("2.3")
def lab_2_3():
    c = cost_estimate()
    m, med, used = market_estimate()
    print("cost approach (replacement cost):", sar(c))
    print("comparables used (price per station, adjusted):", [(c, round(p, 1)) for c, p in used], "median", sar(med))
    print("market approach:", sar(m))
    assert round(c) == 1_238_800, c
    assert round(m) == 1_513_333, m
    spent = sum(float(r["amount_sar"]) for r in read("cost_records.csv"))
    print("spent on the seven items:", sar(spent), "; mean (not median) per station:", sar(statistics.mean(p for _, p in used)))
    # stretch: keep the exclusive deal M3
    per = sorted([p for _, p in used] + [2_400_000 / 40])
    print("stretch with M3 kept: median", sar(statistics.median(per)), "market", sar(statistics.median(per) * 64))


@lab("2.4")
def lab_2_4():
    c = cost_estimate()
    m, _, _ = market_estimate()
    i, rows = income_estimate()
    for y, rev, cf, d in rows:
        print(f"Y{y} revenue {sar(rev):>10s} cash flow to data {sar(cf):>10s} PV {sar(d):>10s}")
    print("income approach:", sar(i))
    w = {"cost": 0.2, "market": 0.3, "income": 0.5}
    weighted = c * w["cost"] + m * w["market"] + i * w["income"]
    print(f"three estimates: cost {sar(c)}, market {sar(m)}, income {sar(i)}")
    print(f"reference weights 20/30/50 -> {sar(weighted)}; range {sar(min(c, m, i))} to {sar(max(c, m, i))}")
    assert round(i) == 1_149_937
    i12 = sum(cf / 1.12 ** y for y, rev, cf, d in rows)
    print(f"stretch at 12%: income {sar(i12)}; order low to high:",
          sorted((("cost", c), ("market", m), ("income", i12)), key=lambda t: t[1]))


# ------------------------------------------------------------------ Day 3

@lab("3.1")
def lab_3_1():
    p = read("pricing_inputs.csv")
    for r in p:
        print(r["tier"], "|", r["what_is_delivered"], "|", r["service_level"])


@lab("3.2")
def lab_3_2():
    ref = {"أساسي": 48000, "احترافي": 110000, "مؤسسي": 240000, "جهات حكومية": 0}
    for r in read("pricing_inputs.csv"):
        price = ref[r["tier"]]
        cts = int(r["cost_to_serve_sar_per_year"])
        wtp = int(r["survey_median_wtp_sar"])
        margin = price - cts
        print(f"{r['tier']:12s} price {sar(price):>8s}  cost to serve {sar(cts):>7s}  margin {sar(margin):>8s}  median wtp {sar(wtp):>8s}")
        if r["tier"] != "جهات حكومية":
            assert price > cts
        else:
            assert price == 0
    print("flawed clauses in licence_clauses.txt: 1 (exclusive), 2 (any purpose), 4 (AI training without limits), 10 (no service level)")
    # stretch: overage above 100,000 queries a month at 0.05 SAR a query; a professional buyer who doubles its queries
    extra = 100_000 * 12 * 0.05
    print("stretch overage: extra", sar(extra), "a year; professional total", sar(ref["احترافي"] + extra))
    assert extra == 60_000


def load_trips():
    with open(FILES / "trips_extract.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@lab("3.3")
def lab_3_3():
    trips = load_trips()
    cards = defaultdict(list)
    for t in trips:
        cards[t["card_token"]].append(t)
    print(f"trips {len(trips)}, cards {len(cards)}")
    # pattern of each card: most frequent morning trip (before minute 600) and fare product
    patt = {}
    for c, ts in cards.items():
        morning = [t for t in ts if int(t["tap_on_minute_of_day"]) < 600]
        if not morning:
            continue
        o, d = Counter((t["tap_on_station"], t["tap_off_station"]) for t in morning).most_common(1)[0][0]
        hour = statistics.median(int(t["tap_on_minute_of_day"]) for t in morning) // 60
        patt[c] = (o, d, int(hour), ts[0]["fare_product"])
    k_od = Counter((p[0], p[1]) for p in patt.values())
    unique_od = sum(1 for p in patt.values() if k_od[(p[0], p[1])] == 1)
    print(f"cards unique on (usual morning origin, destination): {unique_od} of {len(patt)} = {unique_od / len(patt):.1%}")
    k_full = Counter(patt.values())
    unique_full = sum(1 for p in patt.values() if k_full[p] == 1)
    print(f"cards unique on (origin, destination, hour, fare product): {unique_full} of {len(patt)} = {unique_full / len(patt):.1%}")
    # outside knowledge: boards at S17 between minute 390 and 410 on weekdays, returns from S05, senior fare
    match = [c for c, ts in cards.items()
             if ts[0]["fare_product"] == "كبار السن"
             and any(t["tap_on_station"] == "S17" and 390 <= int(t["tap_on_minute_of_day"]) <= 410 for t in ts)
             and any(t["tap_on_station"] == "S05" for t in ts)]
    k_fare = Counter((p[0], p[1], p[3]) for p in patt.values())
    unique_fare = sum(1 for p in patt.values() if k_fare[(p[0], p[1], p[3])] == 1)
    print(f"stretch: cards unique on (origin, destination, fare product): {unique_fare} of {len(patt)} = {unique_fare / len(patt):.1%}")
    assert (unique_od, unique_full, unique_fare) == (1037, 1403, 1229)
    print("cards matching the outside knowledge:", len(match))
    assert len(match) == 1
    exposed = cards[match[0]]
    hosp = [t for t in exposed if t["tap_off_station"] == "S41"]
    print(f"trips exposed for that traveller: {len(exposed)}; weekend trips to S41: {len(hosp)}")
    # redesign: weekly counts per station pair and three periods, suppress cells under 10
    def period(m):
        return "صباح" if m < 600 else ("نهار" if m < 960 else "مساء")
    cells = Counter(((int(t["day"]) - 1) // 7 + 1, t["tap_on_station"], t["tap_off_station"], period(int(t["tap_on_minute_of_day"]))) for t in trips)
    small = sum(1 for v in cells.values() if v < 10)
    kept = {k: v for k, v in cells.items() if v >= 10}
    print(f"aggregate cells {len(cells)}, suppressed (<10) {small} = {small / len(cells):.1%}; trips in kept cells {sum(kept.values())} of {len(trips)} = {sum(kept.values()) / len(trips):.1%}")
    # station-level weekly totals per period keep almost everything
    st = Counter(((int(t["day"]) - 1) // 7 + 1, t["tap_on_station"], period(int(t["tap_on_minute_of_day"]))) for t in trips)
    st_small = sum(1 for v in st.values() if v < 10)
    print(f"station x week x period cells {len(st)}, suppressed {st_small}")
    zone = {r["station"]: r["zone"] for r in read("stations.csv")}
    zc = Counter((zone[t["tap_on_station"]], zone[t["tap_off_station"]], period(int(t["tap_on_minute_of_day"]))) for t in trips)
    z_small = sum(1 for v in zc.values() if v < 10)
    print(f"zone x zone x period cells for the month (P1 design) {len(zc)}, suppressed {z_small}, smallest kept {min(v for v in zc.values() if v >= 10)}")
    assert st_small < 10 and z_small == 0


PROPOSAL_KEY = {
    "P1": "قابل للموافقة بشروط: مالك A01 (الأجرة والإيرادات) يعتمد تصنيف المخرج؛ مسؤولة حماية البيانات تتحقق من الحجب "
          "(خلايا أقل من 10) وتقويم الأثر؛ المستشار القانوني يراجع الترخيص؛ التسعير ينسق مع المالية لاستكمال ما يلزم مع "
          "وزارة المالية ومركز تنمية الإيرادات غير النفطية؛ اللجنة تعتمد؛ الأمانة دون مقابل؛ يُسجَّل حين تتاح آلية السجل الوطني.",
    "P2": "غير قابل للموافقة بمقابل: المستفيد جهة حكومية فلا يُفرض مقابل؛ يعاد تصميمه مشاركةَ بيانات دون مقابل وفق سياسة المشاركة.",
    "P3": "غير قابل للموافقة: بيانات مرمزة تبقى شخصية، والاختبار يميز مسافرًا ويكشف رحلاته، وهي بيانات خام، والترخيص يجيز التدريب "
          "والاحتفاظ دون قيد. إعادة التصميم: أعداد أسبوعية مجمعة لكل محطة وفترة مع حجب ما دون 10، دون رمز بطاقة ولا دقيقة، "
          "وترخيص يمنع إعادة التعرف والربط ويقصر التدريب على المجمّع.",
}


@lab("3.4")
def lab_3_4():
    text = (FILES / "proposals.txt").read_text(encoding="utf-8")
    for p, k in PROPOSAL_KEY.items():
        assert p in text
        print(p, k)


# ------------------------------------------------------------------ Day 4

@lab("4.1")
def lab_4_1():
    m = BM.model(BM.product_a())
    for k in ("subs", "revenue", "cts", "fixed", "net", "cum"):
        print(f"{k:8s}", m[k])
    assert m["revenue"][1] == 1_264_000 and m["net"][1] == 8_000
    # stretch: an annual registration and approvals cost (example estimate 20,000 a year, years 1 to 5)
    inp = BM.product_a()
    alt = dict(inp)
    alt["compliance_run"] = inp["compliance_run"] + 20_000
    print("stretch: +20,000 a year for registration and approvals -> NPV", sar(BM.model(alt)["npv"]),
          "change", sar(BM.model(alt)["npv"] - m["npv"]))


@lab("4.2")
def lab_4_2():
    inp = BM.product_a()
    m = BM.model(inp)
    print("NPV:", sar(m["npv"]), " payback year:", m["payback"], " contribution per subscriber (Y3):", sar(m["contrib_y3"]),
          " break-even subscribers per year:", m["be_subs"])
    for scale in (0.8, 1.2):
        alt = dict(inp)
        for k in ("price_basic", "price_pro", "price_ent"):
            alt[k] = inp[k] * scale
        mm = BM.model(alt)
        print(f"prices x{scale}: NPV {sar(mm['npv'])}, payback {mm['payback']}")
    # stretch: the largest whole-percent price cut that keeps NPV positive
    cut = 0
    while True:
        alt = dict(inp)
        for k in ("price_basic", "price_pro", "price_ent"):
            alt[k] = inp[k] * (1 - (cut + 1) / 100)
        if BM.model(alt)["npv"] <= 0:
            break
        cut += 1
    alt = dict(inp)
    for k in ("price_basic", "price_pro", "price_ent"):
        alt[k] = inp[k] * (1 - cut / 100)
    print(f"stretch: prices can fall {cut}% and NPV stays positive ({sar(BM.model(alt)['npv'])}); at {cut + 1}% it turns negative")
    assert (round(m["npv"]), m["payback"], m["be_subs"]) == (796_209, 4, 13)


@lab("4.3")
def lab_4_3():
    inp = BM.product_a()
    base = BM.model(inp)["npv"]
    print("base NPV", sar(base))
    for name, keys, lo, hi in BM.SENSITIVITY_A:
        res = []
        for f in (lo, hi):
            alt = dict(inp)
            for k in keys:
                alt[k] = inp[k] * f
            res.append(BM.model(alt)["npv"])
        print(f"{name:34s} low {sar(res[0]):>12s}  high {sar(res[1]):>12s}  swing {sar(abs(res[1] - res[0])):>12s}")
    # committee style: demand -30% and price -20% together
    alt = dict(inp)
    for k in ("buyers_basic_y1", "buyers_pro_y1", "buyers_ent_y1"):
        alt[k] = inp[k] * 0.7
    for k in ("price_basic", "price_pro", "price_ent"):
        alt[k] = inp[k] * 0.8
    mm = BM.model(alt)
    print("demand -30% and prices -20% together: NPV", sar(mm["npv"]), "payback", mm["payback"])
    # switching value of demand: smallest whole-percent fall in first-year buyers that makes NPV negative
    fall = 0
    while True:
        alt = dict(inp)
        for k in ("buyers_basic_y1", "buyers_pro_y1", "buyers_ent_y1"):
            alt[k] = inp[k] * (1 - (fall + 1) / 100)
        if BM.model(alt)["npv"] < 0:
            break
        fall += 1
    alt = dict(inp)
    for k in ("buyers_basic_y1", "buyers_pro_y1", "buyers_ent_y1"):
        alt[k] = inp[k] * (1 - (fall + 1) / 100)
    print(f"switching value: first-year buyers can fall {fall}% with NPV still >= 0; at {fall + 1}% NPV is {sar(BM.model(alt)['npv'])}")


@lab("4.4")
def lab_4_4():
    rows = read("portfolio.csv")
    by = defaultdict(list)
    for r in rows:
        by[r["product_id"]].append(r)
    for p, rs in by.items():
        h1 = rs[:4]
        h2 = rs[4:]
        rev1, rev2 = sum(int(r["revenue_sar"]) for r in h1), sum(int(r["revenue_sar"]) for r in h2)
        cost2 = sum(int(r["cost_sar"]) for r in h2)
        lic2 = statistics.mean(int(r["active_licensees"]) for r in h2)
        sat_first, sat_last = float(rs[0]["satisfaction_1_to_5"]), float(rs[-1]["satisfaction_1_to_5"])
        cpl1 = sum(int(r["cost_sar"]) for r in h1) / statistics.mean(int(r["active_licensees"]) for r in h1) if statistics.mean(int(r["active_licensees"]) for r in h1) else 0
        cpl2 = cost2 / lic2 if lic2 else 0
        print(f"{p}: revenue last 4q {sar(rev2)} (prev {sar(rev1)}, {((rev2 - rev1) / rev1):+.0%}), margin last 4q {(rev2 - cost2) / rev2:.0%}, "
              f"cost per avg licensee {sar(cpl1)} -> {sar(cpl2)}, satisfaction {sat_first} -> {sat_last}")
    for p, rs in by.items():
        t1 = sum(int(r["support_tickets"]) for r in rs[:4]) / sum(int(r["active_licensees"]) for r in rs[:4]) if sum(int(r["active_licensees"]) for r in rs[:4]) else 0
        t2 = sum(int(r["support_tickets"]) for r in rs[4:]) / sum(int(r["active_licensees"]) for r in rs[4:])
        print(f"   stretch {p}: support tickets per licensee-quarter {t1:.2f} -> {t2:.2f}")
    print("reference decisions: D1 keep; D2 retire (paid copy of the free open real-time feed, policy conflict); D3 redesign on A02 only before any repricing; D4 keep as a service, watch lumpiness")


def main(args: list[str]) -> None:
    ids = args or list(RUN)
    for i in ids:
        print(f"\n===== lab {i} =====")
        RUN[i]()
    print("\nall checks passed")


# ------------------------------------------------------------------ Parallel examples on the slides
# Each slide that teaches a method before its lab uses a parallel example: another organisation, other numbers.

@lab("demo")
def demo():
    # Day 1: a public library's loans register (not a transport asset), scored with the same rubric
    lib = {"asset_id": "L1", "completeness_pct": "96.5", "error_rate_pct": "2.0", "refresh": "أسبوعي",
           "documentation": "جزئي", "history_months": "30", "personal_data": "لا", "classification": "مقيد",
           "rights_of_use": "ملك للهيئة", "external_enquiries_12m": "9", "substitutes": "متوسطة", "buyer_segments": "3"}
    r = readiness(lib)
    print(f"day 1 library loans: quality {r['quality']}, freshness {r['fresh']}, documentation {r['doc']}, history {r['hist']}, "
          f"personal {r['pers']} -> readiness {r['readiness']}; value {r['value']}; investability {r['invest']}")
    assert r["readiness"] == 60.0 and r["value"] == 51



def demo_day2():
    # Day 2: a fictional water utility's asset "network pressure per zone per hour" (40 zones), not the transport case
    survey = [  # (org, interest, wtp band midpoint) with one duplicate org
        ("W1", "نعم", 12500), ("W2", "نعم", 50000), ("W3", "لا", 0), ("W2", "نعم", 50000),
        ("W4", "نعم", 50000), ("W5", "نعم", 112500), ("W6", "نعم", 0), ("W7", "ربما", 12500)]
    seen, rows = set(), []
    for r in survey:
        if r[0] not in seen:
            seen.add(r[0])
            rows.append(r)
    pays = [r[2] for r in rows if r[1] == "نعم" and r[2] > 0]
    print(f"day 2 survey demo: {len(survey)} responses, {len(survey) - len(rows)} duplicate, {len(rows)} organisations; "
          f"yes and pays {len(pays)}, median wtp {sar(statistics.median(pays))}; mean {sar(statistics.mean(pays))}")
    assert (len(rows), len(pays), statistics.median(pays)) == (7, 4, 50000)
    print("day 2 demand demo: 20 paying private organisations x 1 in 4 ->", 20 // 4, "buyers in year 1")
    items = [  # (amount, share, replace today, obsolescence %)
        (4_000_000, 0.05, True, 50), (800_000, 0.5, True, 20), (200_000, 1.0, False, 0),
        (300_000, 0.5, True, 0), (500_000, 0.0, False, 0)]
    cost = sum(a * s * (1 - o / 100) for a, s, r, o in items if r)
    spent = sum(a for a, s, r, o in items)
    print(f"day 2 cost demo: replacement {sar(cost)} against {sar(spent)} spent")
    comps = [  # (price, zones, granularity, exclusive, year)
        (400_000, 20, "لكل ساعة", False, 2025), (250_000, 16, "يومي", False, 2024), (900_000, 25, "لكل ساعة", True, 2025),
        (150_000, 10, "لكل ساعة", False, 2020), (600_000, 25, "لكل ساعة", False, 2025)]
    per = [p / z * (1.25 if g == "يومي" else 1) for p, z, g, e, y in comps if not e and y >= 2023]
    market = statistics.median(per) * 40
    print(f"day 2 market demo: per zone {[round(x, 2) for x in per]}, median {sar(statistics.median(per))}, market {sar(market)}")
    flows = [(1, 400_000, 350_000), (2, 600_000, 420_000), (3, 750_000, 450_000)]
    income = 0.0
    for y, rev, costs in flows:
        cf = rev - costs - 0.10 * rev
        income += cf / 1.1 ** y
        print(f"   income demo Y{y}: cash flow {sar(cf)}, PV {sar(cf / 1.1 ** y)}")
    weighted = 0.25 * cost + 0.25 * market + 0.5 * income
    print(f"day 2 income demo: {sar(income)}; weights 25/25/50 -> {sar(weighted)}; range {sar(min(cost, market, income))} to {sar(max(cost, market, income))}")
    assert round(cost) == 570_000 and round(market) == 800_000
    ex = read("examples/npv_refresher.csv")
    npv = sum(float(r["cash_flow_sar"]) / 1.1 ** int(r["year"]) for r in ex)
    print(f"pre-work NPV refresher at 10%: {sar(npv)}")


RUN["demo2"] = demo_day2


@lab("bank")
def bank_numbers():
    """Numbers in the parallel scenarios of assessments/bank.json and the deck checkpoints (not lab answers)."""
    # day 2 deck checkpoint: platform 800,000 x share 0.5 x (1 - 20%)
    assert 800_000 * 0.5 * (1 - 0.20) == 320_000
    # bank q-d2-cost: servers 2,000,000 x 0.25 x (1 - 40%); the campaign produces no data
    assert 2_000_000 * 0.25 * (1 - 0.40) == 300_000
    # bank q-d2-market: median of the non-exclusive deals x 30 zones; distractors
    med = statistics.median([18_000, 20_000, 21_000])
    assert med * 30 == 600_000
    assert statistics.median([18_000, 20_000, 21_000, 45_000]) * 30 == 615_000
    assert statistics.mean([18_000, 20_000, 21_000, 45_000]) * 30 == 780_000
    assert round(statistics.mean([18_000, 20_000, 21_000]) * 30) == 590_000
    # bank q-d2-income: two years, 10% charge, 10% discount
    def pv(rows, charge=0.10, times=1, rate=0.10):
        return sum((rev - cost - times * charge * rev) / (1 + rate) ** y for y, rev, cost in rows)
    rows = [(1, 500_000, 400_000), (2, 800_000, 500_000)]
    print("q-d2-income: key", sar(pv(rows)), "no charge", sar(pv(rows, charge=0)), "charge twice", sar(pv(rows, times=2)),
          "undiscounted", sar(pv(rows, rate=0)))
    assert (round(pv(rows)), round(pv(rows, charge=0)), round(pv(rows, times=2)), round(pv(rows, rate=0))) == (227_273, 338_843, 115_702, 270_000)
    # day 4 deck demos (a fictional municipal air-quality service) and checkpoints
    subs = [5]
    for _ in range(4):
        subs.append(BM.xl_round(subs[-1] * (1 - 0.2) + 5 * 0.4))
    print("day 4 subscriber demo (y1 5, churn 20%, new 40% of y1):", subs)
    assert subs == [5, 6, 7, 8, 8]
    assert math.ceil(300_000 / (50_000 - 10_000)) == 8 and 300_000 // 50_000 == 6 and 300_000 // 10_000 == 30
    ex = [float(r["cash_flow_sar"]) for r in read("examples/npv_refresher.csv")]
    cum = [sum(ex[: i + 1]) for i in range(len(ex))]
    print("npv refresher cumulative:", cum, "payback year", next(i for i, c in enumerate(cum) if c >= 0))
    # bank q-d4-subs and q-d4-npv
    assert BM.xl_round(10 * 0.8 + 10 * 0.3) == 11
    flows = [-100_000, 60_000, 60_000]
    npv = sum(f / 1.1 ** y for y, f in enumerate(flows))
    npv_all = sum(f / 1.1 ** (y + 1) for y, f in enumerate(flows))
    print(f"q-d4-npv: key {sar(npv)}, NPV() over every year {sar(npv_all)}, undiscounted {sar(sum(flows))}, no investment {sar(npv + 100_000)}")
    assert (round(npv), round(npv_all)) == (4_132, 3_757)
    # bank q-d1-quality: the course's quality score; q-d1-invest: investability = value x readiness / 100
    assert max(0, min(30, (95 - 90) * 3) - 2 * (3 - 1)) == 11
    assert (70 * 80 // 100, 95 * 40 // 100) == (56, 38)
    print("bank and checkpoint numbers agree")


def demo_day3():
    # Day 3: a fictional municipal gym's visit extract (not the transport case): k-anonymity on three fields
    visits = [("النخيل", "30-39", 7), ("النخيل", "30-39", 7), ("النخيل", "30-39", 7), ("الروضة", "20-29", 18),
              ("الروضة", "20-29", 18), ("الروضة", "60+", 6), ("الربوة", "40-49", 19), ("الربوة", "40-49", 19)]
    groups = Counter(visits)
    k = min(groups.values())
    alone = [g for g, n in groups.items() if n == 1]
    print(f"day 3 k-anonymity demo: {len(visits)} visitors, {len(groups)} groups, k = {k}, alone: {alone}")
    gen = Counter((h, "60+" if a == "60+" else "أقل من 60", "صباح" if t < 12 else "مساء") for h, a, t in visits)
    print("   after generalising age and hour:", dict(gen), "k =", min(gen.values()))
    no_hood = Counter((a, "صباح" if t < 12 else "مساء") for h, a, t in visits)
    print("   dropping the district instead:", dict(no_hood), "k =", min(no_hood.values()))
    assert k == 1 and len(alone) == 1
    # Day 3 pricing demo: a fictional municipal air-quality service tier
    cost, wtp, substitute = 10_000, 60_000, 90_000
    price = 55_000
    print(f"day 3 pricing demo: cost {sar(cost)}, median wtp {sar(wtp)}, substitute {sar(substitute)} -> price {sar(price)}, margin {sar(price - cost)}")


RUN["demo3"] = demo_day3

if __name__ == "__main__":
    main(sys.argv[1:])
