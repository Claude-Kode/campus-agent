"""应用配置: config/app.json.

URL、教务查询参数、导出目录都从这里读, 代码里不再散落硬编码.
文件缺失或字段缺失时退回 FALLBACK, 保证命令仍能跑.
"""

from __future__ import annotations

import json
from pathlib import Path

from campus.config import ROOT

PATH = ROOT / "config" / "app.json"

FALLBACK: dict = {
    "urls": {
        "jwxt": "https://jwxt.swust.edu.cn",
        "jwxt_sso": "https://jwxt.swust.edu.cn/sso/zfiotlogin",
        "cas": "https://cas.swust.edu.cn/authserver/login",
        "uplus": "http://10.10.15.34",
        "sjjx": "https://sjjx.dean.swust.edu.cn",
        "sjjx_app": "https://sjjx.dean.swust.edu.cn/swust/",
        "sjjx_home": "https://sjjx.dean.swust.edu.cn/aexp/stuIndex.jsp",
        "zhihuishu": "https://ai-smart-course-student-pro.zhihuishu.com/",
        "chaoxing_login": "https://passport2.chaoxing.com/login?fid=&newversion=true&refer=https%3A%2F%2Fi.chaoxing.com",
        "chaoxing_home": "https://i.chaoxing.com/base",
        "chaoxing_work": "https://mooc1-2.chaoxing.com/mooc-ans/work/stu-work",
        "chaoxing_courses": "https://mooc1-2.chaoxing.com/visit/courses/study",
        "duifene": "https://www.duifene.com/",
        "duifene_center": "https://www.duifene.com/_UserCenter/PC/CenterStudent.aspx",
        "duifene_work": "https://www.duifene.com/_HomeWork/PC/StudentHomeWork.aspx",
        "xuetangx": "https://www.xuetangx.com/",
        "xuetangx_courses": "https://www.xuetangx.com/my-courses/current",
        "xuetangx_learn": "https://www.xuetangx.com/learn/space/{sign}/{sign}/{cid}",
        "xuetangx_course": "https://www.xuetangx.com/course/{sign}/{cid}",
    },
    "jwxt": {"xnm": "2026", "xqm": "3", "kbzl": "xq"},
    "exports": {"dir": ""},
}


def load() -> dict:
    if not PATH.exists():
        return FALLBACK
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
    except Exception:
        return FALLBACK
    merged = json.loads(json.dumps(FALLBACK))
    for section, value in data.items():
        if isinstance(value, dict):
            merged.setdefault(section, {}).update(value)
        else:
            merged[section] = value
    return merged


def url(key: str) -> str:
    return load()["urls"].get(key) or FALLBACK["urls"][key]


def value(section: str, key: str, default=None):
    return (load().get(section) or {}).get(key, default)


def jwxt_params() -> dict:
    return dict(load().get("jwxt") or FALLBACK["jwxt"])


def export_dir() -> Path | None:
    raw = (load().get("exports") or {}).get("dir") or ""
    return Path(raw).expanduser() if raw else None
