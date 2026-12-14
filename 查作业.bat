@echo off
chcp 65001 >nul
title 作业清单
cd /d C:\code\campus-agent
"C:\Users\lzryy\AppData\Local\Programs\Python\Python314\Scripts\uv.exe" run campus hw list
echo.
pause >nul
