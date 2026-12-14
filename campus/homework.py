"""跨平台作业清单.

来源:
    智慧树  data/out/zhihuishu-probability/tasks.json (campus zhs list 生成)
    U+      campus/collectors/uplus/homework.py (实时接口)
    学习通  campus/collectors/chaoxing/tasks.py (Playwright)
    对分易  campus/collectors/duifene/tasks.py (Playwright)

以链接为主: 每组作业给一个能直接打开列表的地址.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from campus.config import DATA_DIR

ZHS_TASK_URL = (
    "https://ai-smart-course-student-pro.zhihuishu.com/singleCourse/taskAndExam/"
    "2083547319324798976/240167?mapUid=1987785294785851392"
)
OUT = DATA_DIR / "out" / "homework.md"


def _zhs_items() -> tuple[list[dict], str | None]:
    path = DATA_DIR / "out" / "zhihuishu-probability" / "tasks.json"
    if not path.exists():
        return [], "没有智慧树缓存, 先跑 campus zhs list"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [], f"智慧树缓存读取失败: {exc}"

    items = []
    for task in data.get("tasks") or []:
        if task.get("done"):
            continue
        items.append(
            {
                "platform": "zhs",
                "course": "概率论与数理统计",
                "title": task.get("name") or "?",
                "due": (task.get("end") or "")[:16] or None,
                "status": task.get("status") or "",
                "score": task.get("score"),
                "url": ZHS_TASK_URL,
                "list_url": ZHS_TASK_URL,
            }
        )
    return items, None


def _uplus_items() -> tuple[list[dict], str | None]:
    from campus.collectors.uplus import homework as uplus

    try:
        rows, _ = uplus.collect()
    except Exception as exc:
        return [], f"U+ 拉取失败: {type(exc).__name__}: {str(exc)[:80]}"
    items = []
    for row in rows:
        if row.get("submitted"):
            continue
        items.append(
            {
                "platform": "uplus",
                "course": row["course"],
                "course_id": row.get("course_id"),
                "title": row["title"],
                "due": row["due"],
                "status": "未提交",
                "score": row.get("score"),
                "url": row["url"],
                "list_url": uplus.list_url(row["course_id"]),
            }
        )
    return items, None


def _chaoxing_items() -> tuple[list[dict], str | None]:
    from campus.collectors.chaoxing import tasks as cx

    try:
        rows = cx.collect()
    except Exception as exc:
        return [], f"学习通拉取失败: {type(exc).__name__}: {str(exc)[:80]}"
    items = []
    for row in rows:
        items.append(
            {
                "platform": "chaoxing",
                "course": row["course"],
                "title": row["title"],
                "due": row.get("due"),
                "status": row.get("status") or "",
                "score": row.get("score"),
                "url": row.get("url"),
                "list_url": row.get("list_url"),
            }
        )
    return items, None


def _duifene_items() -> tuple[list[dict], str | None]:
    from campus.collectors.duifene import tasks as dfn

    try:
        rows = dfn.collect()
    except Exception as exc:
        return [], f"对分易拉取失败: {type(exc).__name__}: {str(exc)[:80]}"
    items = []
    for row in rows:
        if row.get("submitted"):
            continue
        items.append(
            {
                "platform": "duifene",
                "course": row["course"],
                "title": row["title"],
                "due": row.get("due"),
                "status": row.get("status") or "",
                "score": row.get("score"),
                "url": row.get("url"),
                "list_url": row.get("list_url"),
            }
        )
    return items, None


def _xuetangx_items() -> tuple[list[dict], str | None]:
    from campus.collectors.xuetangx import tasks as xtx

    try:
        rows = xtx.collect()
    except Exception as exc:
        return [], f"学堂在线拉取失败: {type(exc).__name__}: {str(exc)[:80]}"
    items = []
    locked: list[str] = []
    for row in rows:
        if row.get("locked"):
            locked.append(row["course"])
            continue
        items.append(
            {
                "platform": "xuetangx",
                "course": row["course"],
                "title": row["title"],
                "due": row.get("due"),
                "status": row.get("status") or "",
                "score": None,
                "url": row.get("url"),
                "list_url": row.get("list_url"),
            }
        )
    hint = None
    if locked:
        hint = "学堂在线未解锁: " + "、".join(locked) + " (需学币兑换)"
    return items, hint


def collect() -> dict:
    errors: list[str] = []
    items: list[dict] = []

    zhs, err = _zhs_items()
    items += zhs
    if err:
        errors.append(err)

    up, err = _uplus_items()
    items += up
    if err:
        errors.append(err)

    cx, err = _chaoxing_items()
    items += cx
    if err:
        errors.append(err)

    dfn, err = _duifene_items()
    items += dfn
    if err:
        errors.append(err)

    xtx, err = _xuetangx_items()
    items += xtx
    if err:
        errors.append(err)

    items.sort(key=lambda x: (x["due"] or "9999", x["course"], x["title"]))
    return {
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": items,
        "errors": errors,
    }


def _groups(items: list[dict]) -> list[tuple[tuple[str, str], list[dict]]]:
    order: list[tuple[str, str]] = []
    table: dict[tuple[str, str], list[dict]] = {}
    for item in items:
        key = (item["course"], item.get("list_url") or "")
        if key not in table:
            table[key] = []
            order.append(key)
        table[key].append(item)
    return [(key, table[key]) for key in order]


PLATFORM_NAMES = {
    "zhs": "智慧树",
    "uplus": "U+",
    "chaoxing": "学习通",
    "duifene": "对分易",
    "xuetangx": "学堂在线",
}


def _platform(group: list[dict]) -> str:
    return PLATFORM_NAMES.get(group[0].get("platform", ""), "其他")


def _pick(group: list[dict]) -> dict:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    upcoming = [i for i in group if i.get("due") and i["due"] >= now]
    if upcoming:
        return min(upcoming, key=lambda i: i["due"])
    return max(group, key=lambda i: i.get("due") or "")


def _summary(group: list[dict]) -> str:
    pick = _pick(group)
    text = f"{pick['title']} 等 {len(group)} 个作业"
    if pick.get("due"):
        text += f" · 最近截止 {pick['due']}"
    return text


def render_markdown(data: dict) -> str:
    groups = _groups(data["items"])
    lines = [
        "# 作业清单",
        "",
        f"> 数据时间 {data['fetched_at']} · {len(groups)} 类 · "
        f"{len(data['items'])} 个作业",
        "",
    ]
    for (course, list_url), group in groups:
        platform = _platform(group)
        lines.append(f"## {course} ({platform})")
        line = _summary(group)
        if list_url:
            line += f" · [打开作业列表]({list_url})"
        lines.append(line)
        lines.append("")
    if not data["items"]:
        lines.append("没有未完成的作业")
    if data["errors"]:
        lines += ["", "## 提示"] + [f"- {e}" for e in data["errors"]]
    return "\n".join(lines).rstrip() + "\n"


def write(data: dict) -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render_markdown(data), encoding="utf-8")
    return OUT


def format_compact(data: dict) -> str:
    groups = _groups(data["items"])
    rows = [f"未完成 {len(data['items'])} 个作业 · {len(groups)} 类"]
    for (course, list_url), group in groups:
        platform = _platform(group)
        rows.append(f"{course} ({platform}) · {_summary(group)}")
        if list_url:
            rows.append(f"  {list_url}")
        rows.append("")
    for err in data["errors"]:
        rows.append(f"! {err}")
    return "\n".join(rows).rstrip()
