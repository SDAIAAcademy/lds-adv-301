"""Helpers for lab 3.3 (re-identification test). Python standard library only; nothing leaves this computer.

Used by reid_check.ipynb. It also runs without Jupyter:

    python labs/reid/reid.py                 # every step on labs/files/trips_extract.csv

No function here calls a network service or a language model. Output names files by their name only.
"""
from __future__ import annotations

import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _find(name: str) -> Path:
    """labs/files/<name> in the course folder; else next to this script; else the current folder."""
    for folder in (HERE.parent / "files", HERE, Path.cwd()):
        if (folder / name).exists():
            return folder / name
    return HERE.parent / "files" / name


DEFAULT = _find("trips_extract.csv")


def load_trips(path: str | Path = DEFAULT) -> list[dict]:
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"لم أجد {path.name}: ضعه في labs/files، أو بجانب reid.py، أو مرّر مسار الملف.")
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["day"] = int(r["day"])
        r["tap_on_minute_of_day"] = int(r["tap_on_minute_of_day"])
    return rows


def describe(trips: list[dict]) -> dict:
    cards = {t["card_token"] for t in trips}
    days = {t["day"] for t in trips}
    stations = {t["tap_on_station"] for t in trips} | {t["tap_off_station"] for t in trips}
    fares = Counter(t["fare_product"] for t in trips)
    return {"trips": len(trips), "cards": len(cards), "days": len(days), "stations": len(stations), "fares": dict(fares)}


def period(minute: int) -> str:
    return "صباح" if minute < 600 else ("نهار" if minute < 960 else "مساء")


def week(day: int) -> int:
    return (day - 1) // 7 + 1


def usual_morning(trips: list[dict], before: int = 600) -> dict:
    """For each card: its most frequent morning trip (origin, destination), median boarding hour, fare product."""
    by = defaultdict(list)
    for t in trips:
        by[t["card_token"]].append(t)
    out = {}
    for card, ts in by.items():
        morning = [t for t in ts if t["tap_on_minute_of_day"] < before]
        if not morning:
            continue
        o, d = Counter((t["tap_on_station"], t["tap_off_station"]) for t in morning).most_common(1)[0][0]
        hour = int(statistics.median(t["tap_on_minute_of_day"] for t in morning) // 60)
        out[card] = {"origin": o, "destination": d, "hour": hour, "fare": ts[0]["fare_product"]}
    return out


def uniqueness(patterns: dict, fields: tuple[str, ...]) -> dict:
    """How many cards are alone in their group when described only by these fields (group size 1 = k of 1)."""
    keys = {c: tuple(p[f] for f in fields) for c, p in patterns.items()}
    sizes = Counter(keys.values())
    unique = sum(1 for k in keys.values() if sizes[k] == 1)
    return {"fields": fields, "cards": len(keys), "unique": unique, "share_unique": unique / len(keys) if keys else 0.0,
            "k_min": min(sizes.values()) if sizes else 0, "groups": len(sizes)}


def match_outside(trips: list[dict], fare: str | None, board_station: str | None, minute_from: int | None,
                  minute_to: int | None, return_station: str | None) -> list[str]:
    """Cards that fit what an outsider knows. A parameter left as None is not used."""
    by = defaultdict(list)
    for t in trips:
        by[t["card_token"]].append(t)
    out = []
    for card, ts in by.items():
        if fare is not None and ts[0]["fare_product"] != fare:
            continue
        if board_station is not None and not any(
                t["tap_on_station"] == board_station
                and (minute_from is None or t["tap_on_minute_of_day"] >= minute_from)
                and (minute_to is None or t["tap_on_minute_of_day"] <= minute_to) for t in ts):
            continue
        if return_station is not None and not any(t["tap_on_station"] == return_station for t in ts):
            continue
        out.append(card)
    return out


def trips_of(trips: list[dict], card: str) -> list[dict]:
    return sorted((t for t in trips if t["card_token"] == card), key=lambda t: (t["day"], t["tap_on_minute_of_day"]))


def zones(path: str | Path | None = None) -> dict:
    path = Path(path) if path else _find("stations.csv")
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["station"]: r["zone"] for r in csv.DictReader(f)}


LEVELS = {
    "station_pair_week_period": lambda t, z: (week(t["day"]), t["tap_on_station"], t["tap_off_station"], period(t["tap_on_minute_of_day"])),
    "station_week_period": lambda t, z: (week(t["day"]), t["tap_on_station"], period(t["tap_on_minute_of_day"])),
    "zone_pair_month_period": lambda t, z: (z[t["tap_on_station"]], z[t["tap_off_station"]], period(t["tap_on_minute_of_day"])),
}


def aggregate(trips: list[dict], level: str, threshold: int = 10) -> dict:
    """Counts at one aggregation level; cells under the threshold are suppressed (removed, not rounded)."""
    z = zones() if level.startswith("zone") else {}
    cells = Counter(LEVELS[level](t, z) for t in trips)
    kept = {k: v for k, v in cells.items() if v >= threshold}
    return {"level": level, "cells": len(cells), "suppressed": len(cells) - len(kept),
            "share_suppressed": (len(cells) - len(kept)) / len(cells), "trips_kept": sum(kept.values()),
            "share_trips_kept": sum(kept.values()) / len(trips), "smallest_kept": min(kept.values()) if kept else None}


def main() -> None:
    trips = load_trips()
    print("المستخرج:", describe(trips))
    patt = usual_morning(trips)
    for fields in (("origin", "destination"), ("origin", "destination", "hour", "fare"), ("origin", "destination", "fare")):
        u = uniqueness(patt, fields)
        print(f"التفرد على {fields}: {u['unique']} من {u['cards']} = {u['share_unique']:.1%}")
    m = match_outside(trips, "كبار السن", "S17", 390, 410, "S05")
    print("البطاقات المطابقة للمعرفة الخارجية:", len(m))
    for level in LEVELS:
        a = aggregate(trips, level)
        print(f"{level}: خلايا {a['cells']}، محجوبة {a['suppressed']} ({a['share_suppressed']:.1%})، أصغر خلية باقية {a['smallest_kept']}")


if __name__ == "__main__":
    main()
