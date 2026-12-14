"""把本周日程 / 课表 导出成 md + png.

默认主存档放 data/out/schedule/<周次_日期_日程>/, 图片额外复制一份到桌面.
"""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

from campus import agenda
from campus.config import DATA_DIR


def desktop_dir() -> Path:
    from campus import settings

    configured = settings.export_dir()
    if configured:
        configured.mkdir(parents=True, exist_ok=True)
        return configured
    home = Path.home()
    for candidate in (home / "Desktop", home / "OneDrive" / "Desktop"):
        if candidate.exists():
            return candidate
    target = home / "Desktop"
    target.mkdir(parents=True, exist_ok=True)
    return target


def archive_dir(name: str) -> Path:
    """一次生成一个文件夹: data/out/schedule/<name>/."""
    path = DATA_DIR / "out" / "schedule" / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def _copy_image_to_desktop(path: Path) -> Path:
    desk = desktop_dir()
    target = desk / path.name
    shutil.copy2(path, target)
    return target


def _shot_card(page, path: Path, jpeg: bool = False) -> None:
    """只截卡片区域加 36px 留白, 避免底部大片空白.

    注意 clip 不会超出视口, 所以先把视口高度拉到卡片高度, 再截.
    """
    box = page.evaluate(
        """() => {
          const el = document.querySelector('.card');
          const r = el.getBoundingClientRect();
          return {x: r.x, y: r.y, w: r.width, h: r.height};
        }"""
    )
    pad = 36
    width = page.viewport_size["width"] if page.viewport_size else 1200
    need = int(box["y"] + box["h"] + pad)
    if need > (page.viewport_size["height"] if page.viewport_size else 800):
        page.set_viewport_size({"width": width, "height": need})
        page.wait_for_timeout(200)

    clip = {
        "x": max(box["x"] - pad, 0),
        "y": max(box["y"] - pad, 0),
        "width": box["w"] + pad * 2,
        "height": box["h"] + pad * 2,
    }
    kwargs: dict = {"path": str(path), "clip": clip, "full_page": True}
    if jpeg:
        kwargs.update(type="jpeg", quality=92)
    page.screenshot(**kwargs)


def export_week(
    data: dict,
    anchor=None,
    out_dir: str | Path | None = None,
    copy_desktop: bool = True,
) -> tuple[Path, Path]:
    """写 本周日程.md / 本周日程.png. 默认存到归档文件夹并把图片复制到桌面."""
    anchor = anchor or date.today()
    if out_dir:
        out = Path(out_dir).expanduser()
        stem = "本周日程"
        archive = False
    else:
        week = agenda.week_number(data, anchor)
        monday, _ = agenda.week_bounds(anchor)
        stem = f"第{week}周_{monday:%m-%d}_日程" if week else f"日程_{anchor:%m-%d}"
        out = archive_dir(stem)
        archive = True
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / f"{stem}.md"
    png_path = out / f"{stem}.png"

    md_path.write_text(agenda.render_markdown(data, anchor), encoding="utf-8")

    html = agenda.render_html(data, anchor)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1000, "height": 800}, device_scale_factor=2)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(500)
        _shot_card(page, png_path)
        browser.close()

    if archive and copy_desktop:
        _copy_image_to_desktop(png_path)
    return md_path, png_path


def export_grid(
    theory: list[dict],
    labs: list[dict],
    out_dir: str | Path | None = None,
    title: str = "课表",
    stem: str = "课表",
    extras: list[dict] | None = None,
    pending: list[str] | None = None,
    layout: str = "v",
    dates: list[str] | None = None,
    archive_name: str | None = None,
    copy_desktop: bool = True,
) -> tuple[Path, Path]:
    """写 {stem}.md / {stem}.png, 返回两个路径.

    给了 archive_name 且没指定 out_dir 时, 存到 data/out/schedule/<archive_name>/,
    并把图片复制一份到桌面.
    """
    from campus import grid

    archive = False
    if out_dir:
        out = Path(out_dir).expanduser()
    elif archive_name:
        out = archive_dir(archive_name)
        archive = True
    else:
        out = desktop_dir()
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / f"{stem}.md"
    png_path = out / f"{stem}.png"

    if layout == "v":
        md_path.write_text(
            grid.render_markdown_vertical(theory, labs, title, extras, pending, dates),
            encoding="utf-8",
        )
        html = grid.render_html_vertical(theory, labs, title, extras, pending, dates)
        width = 820
    else:
        md_path.write_text(
            grid.render_markdown(theory, labs, title, extras, pending), encoding="utf-8"
        )
        html = grid.render_html(theory, labs, title, extras, pending)
        width = 1330

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": width, "height": 900}, device_scale_factor=2
        )
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(500)
        _shot_card(page, png_path)
        browser.close()

    if archive and copy_desktop:
        _copy_image_to_desktop(png_path)
    return md_path, png_path


def export_scores(
    rows: list[dict],
    fetched_at: str,
    out_dir: str | Path | None = None,
) -> tuple[Path, Path]:
    """写 成绩单.md / 成绩单.jpg, 返回两个路径."""
    from campus.collectors.jwxt import scores

    out = Path(out_dir).expanduser() if out_dir else desktop_dir()
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / "成绩单.md"
    jpg_path = out / "成绩单.jpg"

    md_path.write_text(scores.render_markdown(rows), encoding="utf-8")

    html = scores.render_html(rows, fetched_at)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1160, "height": 800}, device_scale_factor=2)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(500)
        _shot_card(page, jpg_path, jpeg=True)
        browser.close()

    return md_path, jpg_path


def export_courses(
    data: dict,
    out_dir: str | Path | None = None,
) -> tuple[Path, Path]:
    """写 课程总表.md / 课程总表.jpg, 返回两个路径."""
    from campus.collectors.jwxt import courses

    out = Path(out_dir).expanduser() if out_dir else desktop_dir()
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / "课程总表.md"
    jpg_path = out / "课程总表.jpg"

    md_path.write_text(courses.render_markdown(data), encoding="utf-8")

    html = courses.render_html(data)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(500)
        _shot_card(page, jpg_path, jpeg=True)
        browser.close()

    return md_path, jpg_path


def export_exams(
    week: str,
    exams: list[dict],
    fetched_at: str,
    out_dir: str | Path | None = None,
) -> tuple[Path, Path]:
    """写 考试安排.md / 考试安排.jpg, 返回两个路径."""
    from campus.collectors.jwxt import exams as exam_mod

    out = Path(out_dir).expanduser() if out_dir else desktop_dir()
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / "考试安排.md"
    jpg_path = out / "考试安排.jpg"

    md_path.write_text(exam_mod.render_markdown(week, exams, fetched_at), encoding="utf-8")

    html = exam_mod.render_exam_html(week, exams, fetched_at)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1180, "height": 800}, device_scale_factor=2)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(500)
        _shot_card(page, jpg_path, jpeg=True)
        browser.close()

    return md_path, jpg_path
