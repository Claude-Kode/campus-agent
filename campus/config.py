"""全局路径与常量.

只放路径, 不放业务. 所有目录都在需要时创建, 避免 import 副作用.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DB_DIR = DATA_DIR / "db"

# 每个平台一个持久化浏览器 profile, 登录态跨次复用
AUTH_DIR = ROOT / ".auth"

VAULT_DIR = ROOT / "vault"


def ensure_dirs() -> None:
    for path in (DATA_DIR, RAW_DIR, DB_DIR, AUTH_DIR, VAULT_DIR):
        path.mkdir(parents=True, exist_ok=True)
