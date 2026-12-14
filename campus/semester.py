"""学期与校历: data/semester.json.

这里是学期起始日、周数、作息时间、节假日、考试场次的唯一来源.
代码里不再硬编码 2026-08-31 或节次时间.
"""

from __future__ import annotations

import json
from datetime import date, datetime

from campus.config import ROOT

PATH = ROOT / "config" / "semester.json"

FALLBACK = {
    "current": "2026-2027-1",
    "semesters": [
        {
            "id": "2026-2027-1",
            "name": "2026-2027 学年第一学期",
            "start": "2026-08-31",
            "weeks": 20,
            "end": "2027-01-17",
        }
    ],
    "periods": {
        "1": ["08:00", "08:45"], "2": ["08:55", "09:40"],
        "3": ["10:00", "10:45"], "4": ["10:55", "11:40"],
        "5": ["14:00", "14:45"], "6": ["14:55", "15:40"],
        "7": ["16:00", "16:45"], "8": ["16:55", "17:40"],
        "9": ["19:00", "19:45"], "10": ["19:55", "20:40"],
        "11": ["20:50", "21:10"], "12": ["21:10", "21:30"],
    },
    "exam_slots": [],
}


def load() -> dict:
    if not PATH.exists():
        return FALLBACK
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
    except Exception:
        return FALLBACK
    data.setdefault("semesters", FALLBACK["semesters"])
    data.setdefault("periods", FALLBACK["periods"])
    return data


def current(data: dict | None = None) -> dict:
    data = data or load()
    cid = data.get("current")
    for item in data.get("semesters") or []:
        if item.get("id") == cid:
            return item
    return (data.get("semesters") or [FALLBACK["semesters"][0]])[0]


def start(data: dict | None = None) -> date:
    item = current(data or load())
    try:
        return datetime.strptime(item.get("start"), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return date(2026, 8, 31)


def end(data: dict | None = None) -> date | None:
    item = current(data or load())
    value = item.get("end")
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def weeks(data: dict | None = None) -> int:
    return int(current(data or load()).get("weeks") or 20)


def week_of(day: date, data: dict | None = None) -> int | None:
    begin = start(data)
    if day < begin:
        return None
    return (day - begin).days // 7 + 1


def periods(data: dict | None = None) -> dict[int, tuple[str, str]]:
    data = data or load()
    out: dict[int, tuple[str, str]] = {}
    for key, value in (data.get("periods") or {}).items():
        try:
            out[int(key)] = (value[0], value[1])
        except (IndexError, TypeError):
            continue
    return out


def exam_slots(data: dict | None = None) -> list[tuple[str, str]]:
    data = data or load()
    return [(a, b) for a, b in (data.get("exam_slots") or [])]


def holidays(data: dict | None = None) -> dict[str, str]:
    """日期 -> 节日名, 只含当前学期."""
    item = current(data or load())
    return {
        h["date"]: h.get("name") or ""
        for h in (item.get("holidays") or [])
        if h.get("date")
    }


def workdays(data: dict | None = None) -> dict[str, str]:
    item = current(data or load())
    return {
        h["date"]: h.get("name") or ""
        for h in (item.get("workdays") or [])
        if h.get("date")
    }


def notes(data: dict | None = None) -> dict[str, str]:
    item = current(data or load())
    return {
        h["date"]: h.get("name") or ""
        for h in (item.get("notes") or [])
        if h.get("date")
    }


def summary(data: dict | None = None) -> str:
    data = data or load()
    item = current(data)
    begin = start(data)
    today = date.today()
    week = week_of(today, data)
    lines = [
        f"{item.get('name')}  ({item.get('id')})",
        f"开学 {begin:%Y-%m-%d}  结束 {item.get('end') or '?'}  共 {item.get('weeks')} 周",
        f"今天 {today:%Y-%m-%d}  第 {week} 周" if week else f"今天 {today:%Y-%m-%d}  不在学期内",
    ]
    hols = holidays(data)
    if hols:
        lines.append("")
        lines.append("节假日:")
        for day, name in sorted(hols.items()):
            lines.append(f"  {day}  {name}")
    works = workdays(data)
    if works:
        lines.append("")
        lines.append("调休上班:")
        for day, name in sorted(works.items()):
            lines.append(f"  {day}  {name}")
    extra = notes(data)
    if extra:
        lines.append("")
        lines.append("校历事项:")
        for day, name in sorted(extra.items()):
            lines.append(f"  {day}  {name}")
    return "\n".join(lines)
