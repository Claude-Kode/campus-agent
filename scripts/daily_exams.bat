@echo off
chcp 65001 >nul
cd /d C:\code\campus-agent
"C:\Users\lzryy\AppData\Local\Programs\Python\Python314\Scripts\uv.exe" run python scripts\daily_exams.py >> data\out\daily.log 2>&1
