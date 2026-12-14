# campus-agent

个人校园管理 agent: 采集教务、实践教学、U+、智慧树、学习通、对分易、学堂在线的数据,
生成课表、日程表、作业清单. 在项目目录下运行命令:

```powershell
uv run campus --help
```

## 常用命令

| 场景 | 命令 |
|---|---|
| 个人信息 | `uv run campus profile` |
| 校历 / 周次 | `uv run campus semester` |
| 本周日程 | `uv run campus cal week` |
| 某天日程 | `uv run campus cal day -d 2026-12-17` |
| 未来 N 天 | `uv run campus cal ls -n 14` |
| 加日程(一次性) | `uv run campus cal add 标题 --date 2026-12-17 --time 14:00-17:40 --place X` |
| 加日程(每周) | `uv run campus cal add 标题 --weekday 3 --weeks 1-16 --time 19:00-21:30` |
| 改日程 | `uv run campus cal edit <id> --time/--place/--title/--weeks` |
| 删日程 | `uv run campus cal rm <id>` |
| 停一次课 / 整门暂停 | `uv run campus cal skip <id> --week 16` / `--pause` / `--resume` / `--undo` |
| 导出本周日程 | `uv run campus cal export` |
| 生成课表 | `uv run campus kb --week 16` 或 `uv run campus kb` (整学期) |
| 作业清单 | `uv run campus hw list` |
| 考试 | `uv run campus exams` |
| 成绩 | `uv run campus scores` |
| 隧道/会话 | `uv run campus net status` |
| 全量刷新 | `uv run campus refresh` |

## 数据位置

- `vault/credentials.json`: 学号 / 手机 / 密码 (gitignore, 不在源码里)
- `config/app.json`: URL / 教务查询参数 / 导出目录
- `config/semester.json`: 学期与校历, 开学日 / 周数 / 作息 / 节假日都在这里
- `data/calendar.json`: 日程事实库, `events[]` 每条有 `id`. 课表/考试/手动事项都在这里
- `data/out/homework.md`: 作业清单
- `data/out/exams-latest.json`: 考试缓存
- `.auth/<平台>/`: 登录态
- 导出图: 桌面 `课表.png` / `第N周课表.png` / `本周日程.png` / `作业清单.md`

## 规则

- 写日程一律用 `campus cal ...` 命令, 不要直接改 `calendar.json` (保证 id 和格式)
- 读日程可直接读 `data/calendar.json` 或 `campus cal week`
- 作业只能抓题/讲思路/检查, 不代写不代交; `hw submit --yes` 必须用户明确确认
- 登录遇到滑块/扫码/验证码, 脚本只填表单, 人机校验由用户完成
- 图片模板: `assets/templates/kb-template.png` (竖版课表, 脚本 `scripts/make_template.py`)
- 排除名单 `EXCLUDED` 在 `campus/collectors/jwxt/timetable.py` 与 `campus/grid.py`

## GitHub

- 账号固定用 `Claude-Kode`
- 仓库: https://github.com/Claude-Kode/campus-agent (private)
- 推送前确认 `vault/` `data/` `.auth/` 没有被加入
- 本机需要代理: `HTTPS_PROXY=http://127.0.0.1:7877`

## 触发

- 固定查询: 桌面 bat 或定时任务, 0 token
- 口头增删改查: OpenCode 聊天, 由 `campus` skill 路由到上面命令
