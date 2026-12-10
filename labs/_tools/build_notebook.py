# /// script
# requires-python = ">=3.11"
# dependencies = ["nbformat>=5.9", "nbclient>=0.10", "ipykernel>=6.29"]
# ///
"""Writes labs/reid/reid_check.ipynb (lab 3.3) without outputs, and with --run executes a copy in a temporary
folder to prove that every cell runs on the starting files and gives the numbers in check.py.

    uv run labs/_tools/build_notebook.py          # write the notebook
    uv run labs/_tools/build_notebook.py --run    # write it, then run a copy and check the numbers

The notebook uses the standard library only (labs/reid/reid.py). It calls no model and no network service.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

LABS = Path(__file__).resolve().parent.parent
OUT = LABS / "reid" / "reid_check.ipynb"

CELLS = [
    ("md", """# المختبر 3.3: اختبار إعادة التعرف على مستخرج مرمّز

المستخرج `trips_extract.csv` مصنف **«مقيد»** في الحالة، وفيه بيانات شخصية مرمّزة. شغّل هذا الدفتر على جهازك فقط:
لا ترفع المستخرج ولا مخرجات الخلايا إلى أي مساعد ذكاء اصطناعي، ولا إلى خدمة دفاتر سحابية.

كل خلية تستخدم مكتبة Python القياسية عبر `reid.py` في المجلد نفسه. لا نموذج ولا اتصال بالشبكة."""),
    ("md", "## الخطوة 1 · شغّل خلية الإعداد واقرأ وصف المستخرج (4 د)\n\nاقرأ أيضًا `labs/files/trips_readme.txt`: ما الذي حل محل رقم البطاقة؟ وما الذي بقي كما هو؟"),
    ("code", """from reid import load_trips, describe, usual_morning, uniqueness, match_outside, trips_of, aggregate

trips = load_trips()          # labs/files/trips_extract.csv
describe(trips)"""),
    ("md", """## الخطوة 2 · احسب التفرد على مسار الصباح (7 د)

لكل بطاقة مسارها المعتاد صباحًا: محطة الدخول ومحطة الخروج الأكثر تكررًا قبل الدقيقة 600.
كم بطاقة **وحدها** في مجموعتها إذا وُصفت بهذين الحقلين فقط؟ البطاقة الوحيدة في مجموعتها k = 1."""),
    ("code", """patterns = usual_morning(trips)
u = uniqueness(patterns, ("origin", "destination"))
print(f"بطاقات فريدة على مسار الصباح: {u['unique']} من {u['cards']} = {u['share_unique']:.1%}")"""),
    ("code", """u = uniqueness(patterns, ("origin", "destination", "hour", "fare"))
print(f"بإضافة ساعة الركوب ونوع التذكرة: {u['unique']} من {u['cards']} = {u['share_unique']:.1%}")"""),
    ("md", """## الخطوة 3 · طبّق المعرفة الخارجية واكتب ما انكشف (8 د)

اقرأ `labs/files/outside_knowledge.txt`، وضع ما يعرفه الزميل في المعاملات أدناه. المعامل الذي تتركه `None` لا يُستخدم."""),
    ("code", """FARE = "كبار السن"       # نوع التذكرة
BOARD = "S17"            # محطة الركوب صباحًا
MINUTE_FROM, MINUTE_TO = 390, 410
RETURN = "S05"           # محطة العودة

matches = match_outside(trips, FARE, BOARD, MINUTE_FROM, MINUTE_TO, RETURN)
print("بطاقات تطابق ما يعرفه الزميل:", len(matches))"""),
    ("code", """if len(matches) == 1:
    exposed = trips_of(trips, matches[0])
    print("رحلات انكشفت لهذا المسافر في 30 يومًا:", len(exposed))
    weekend = [t for t in exposed if t["day"] % 7 in (4, 5)]   # اليوم 1 ثلاثاء، فالجمعة والسبت 4 و5
    for t in weekend:
        print("يوم", t["day"], ":", t["tap_on_station"], "←", t["tap_off_station"], "الدقيقة", t["tap_on_minute_of_day"])
else:
    print("المطابقة ليست بطاقة واحدة: راجع المعاملات.")"""),
    ("md", """## الخطوة 4 · جرّب مستويي تجميع وقِس الخلايا المحجوبة (9 د)

نحجب كل خلية أقل من 10 رحلات. قارن ما يبقى من البيانات في كل مستوى:

- `station_pair_week_period`: من محطة إلى محطة، كل أسبوع، لثلاث فترات
- `station_week_period`: دخول كل محطة، كل أسبوع، لثلاث فترات
- `zone_pair_month_period`: من منطقة إلى منطقة (ثماني مناطق)، للشهر، لثلاث فترات"""),
    ("code", """for level in ("station_pair_week_period", "station_week_period", "zone_pair_month_period"):
    a = aggregate(trips, level, threshold=10)
    print(f"{level}: خلايا {a['cells']}، محجوبة {a['suppressed']} ({a['share_suppressed']:.1%})، "
          f"رحلات في الخلايا الباقية {a['share_trips_kept']:.1%}، أصغر خلية باقية {a['smallest_kept']}")"""),
    ("md", """## الخطوة 5 · اكتب حكمك وإعادة التصميم (7 د)

اكتب هنا، في أربعة أسطر: هل المستخرج «مجهول الهوية» كما يقول مقدم المقترح؟ ما الدليل بالأرقام؟
ما التصميم البديل الذي تقترحه، وما الذي يُحجب منه؟ ومن يعتمد التصميم قبل أي إتاحة؟

- الحكم:
- الدليل:
- إعادة التصميم:
- من يعتمد:"""),
    ("md", "## ✱ إضافي · أضف نوع التذكرة إلى المعرفات\n\nقِس التفرد على المسار مع نوع التذكرة دون الساعة، واكتب لماذا يزيده."),
    ("code", """u = uniqueness(patterns, ("origin", "destination", "fare"))
print(f"المسار ونوع التذكرة: {u['unique']} من {u['cards']} = {u['share_unique']:.1%}")"""),
]

EXPECT = ["1037 من 1500 = 69.1%", "1403 من 1500 = 93.5%", "بطاقات تطابق ما يعرفه الزميل: 1",
          "رحلات انكشفت لهذا المسافر في 30 يومًا: 31", "station_pair_week_period: خلايا 16527، محجوبة 16249",
          "station_week_period: خلايا 960، محجوبة 3", "zone_pair_month_period: خلايا 192، محجوبة 0",
          "1229 من 1500 = 81.9%"]


def build() -> None:
    nb = new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    for i, (kind, src) in enumerate(CELLS):
        cell = new_markdown_cell(src) if kind == "md" else new_code_cell(src)
        cell["id"] = f"c{i:02d}"
        nb.cells.append(cell)
    nbformat.validate(nb)
    OUT.write_text(nbformat.writes(nb) + "\n", encoding="utf-8", newline="\n")
    print("written:", OUT.relative_to(LABS.parent).as_posix())


def run() -> None:
    from nbclient import NotebookClient
    work = Path(tempfile.mkdtemp(prefix="lds301_nb_"))
    try:
        shutil.copytree(LABS / "reid", work / "labs" / "reid", ignore=shutil.ignore_patterns("__pycache__"))
        (work / "labs" / "files").mkdir(parents=True)
        for name in ("trips_extract.csv", "stations.csv"):
            shutil.copy(LABS / "files" / name, work / "labs" / "files" / name)
        nb = nbformat.read(work / "labs" / "reid" / "reid_check.ipynb", as_version=4)
        NotebookClient(nb, timeout=300, kernel_name="python3",
                       resources={"metadata": {"path": str(work / "labs" / "reid")}}).execute()
        text = "\n".join(o.get("text", "") for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []))
        missing = [e for e in EXPECT if e not in text]
        print(text)
        assert not missing, missing
        print("notebook ran on the starting files; every expected number found")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    build()
    if "--run" in sys.argv:
        run()
