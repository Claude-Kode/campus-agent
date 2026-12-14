@echo off
chcp 65001 >nul
title 本周日程
cd /d C:\code\campus-agent
"C:\Users\lzryy\AppData\Local\Programs\Python\Python314\Scripts\uv.exe" run campus cal week
echo.
"C:\Users\lzryy\AppData\Local\Programs\Python\Python314\Scripts\uv.exe" run campus cal export
echo.
pause >nul
