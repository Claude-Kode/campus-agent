# campus-agent

个人校园管理 agent: 把分散在教务、实践教学、U+、智慧树、学习通、对分易、学堂在线上的
课表 / 考试 / 成绩 / 作业 / 调课通知采集到本地, 生成日程表、课表图片、作业清单.

日常查询走固定命令, 不调 LLM, 0 token. 只有需要人机校验 (滑块 / 扫码) 时才弹窗口.

## 快速开始

```powershell
cd C:\code\campus-agent
uv sync
uv run playwright install chromium

uv run campus --help
```

桌面双击入口: `查询教务.bat` / `查日程.bat` / `查作业.bat`.

## 能干啥

| 领域 | 命令 | 说明 |
|---|---|---|
| 个人信息 | `campus profile` | 显示学号 / 手机 (脱敏) / 密码长度 |
| 校历 | `campus semester [--all]` | 学期起始 / 当前周次 / 节假日 / 校历事项 |
| 教务 | `campus exams` | 实时查考试安排 |
| 教务 | `campus scores [--all]` | 成绩 / 学分 / 加权平均 / 绩点 |
| 教务 | `campus courses` | 本学期课程总表 |
| 教务 | `campus refresh` | 检查并拉起 aTrust -> 续期 TGC -> 查考试 |
| 课表 | `campus kb [--week N] [--layout v\|h]` | 理论课 + 实验课合并课表, 导出 md + png |
| 日程 | `campus cal add/week/day/ls/rm/export/import` | 日程表读写, 支持每周重复与一次性 |
| 作业 | `campus hw list` | 五个平台未交作业汇总, 导出 `作业清单.md` |
| 作业 | `campus hw submit <url> --file X [--yes]` | U+ 附件作业提交 (默认 dry-run) |
| 平台 | `campus zhs / uplus / cx / dfn / xtx / sjjx` | 各平台登录与专用采集 |
| 网络 | `campus net status/up/ensure` | aTrust 隧道与教务会话检查 |
| 探测 | `campus probe run/list/show` | 抓包录制, 开发期用 |

## 平台覆盖

| 平台 | 采集内容 | 登录方式 | 备注 |
|---|---|---|---|
| 教务 (jwxt) | 课表 / 考试 / 成绩 / 课程总表 | CAS 钉钉扫码 + TGC | 需 aTrust 隧道 |
| 实践教学 (sjjx) | 实验课表 / 调停课通知 | CAS TGC 换票 | 需 aTrust 隧道 |
| U+ (EduPlus) | 作业 / 实验 | 学号 + 密码 | 需 aTrust 隧道 |
| 智慧树 | 作业 / 任务 | 学号 + 密码 + 滑块 | 滑块手动拖 |
| 学习通 | 待办作业 | 手机号 + 密码 | |
| 对分易 | 各课程作业 | 手机号 + 密码 | session 短, 采集时自动重登 |
| 学堂在线 | 课程 / 作业 / 考试 | 手机号 + 密码 + 滑块 | 系统 DPI 150% 需强制 scale=1 |

## 数据怎么存

```
.auth/<平台>/            登录态 (持久化浏览器 profile 或 storage_state)
vault/credentials.json   个人信息: 学号 / 手机 / 密码 (gitignore)
config/app.json          URL / 教务查询参数 / 导出目录
config/semester.json     学期与校历: 起始日 / 周数 / 作息 / 节假日
data/raw/<平台>/         抓包快照, 原始响应, 解析器改坏时的兜底
data/out/                解析后的缓存 (作业 json/md, 成绩, 课表导出等)
data/calendar.json       日程事实库 (唯一的日程数据源)
桌面/                    最终产物: 本周日程, 课表, 作业清单, 考试安排 ...
```

个人信息只存在 `vault/credentials.json`, 已被 `.gitignore` 排除. 读取统一走
`campus/credentials.py` 的 `credentials.get(平台)`, 支持环境变量覆盖. 查看用
`campus profile` (密码脱敏).

URL、教务查询参数、导出目录只存在 `config/app.json`, 代码通过 `campus/settings.py`
读取, 缺失时用内置兜底.

`config/semester.json` 是学期信息的唯一来源, 代码不再硬编码开学日或节次时间.
换学期只改这个文件:

```json
{
  "current": "2026-2027-1",
  "periods": {"1": ["08:00", "08:45"]},
  "exam_slots": [["08:00", "09:40"]],
  "semesters": [
    {
      "id": "2026-2027-1",
      "name": "2026-2027 学年第一学期",
      "start": "2026-08-31",
      "weeks": 20,
      "end": "2027-01-17",
      "holidays": [{"date": "2026-10-01", "name": "国庆节"}],
      "workdays": [{"date": "2026-10-10", "name": "国庆调休上班"}],
      "notes": [{"date": "2026-09-04", "name": "开学典礼"}]
    }
  ]
}
```

`data/calendar.json` 结构:

```json
{
  "version": 1,
  "semester_start": "2026-08-31",
  "events": [
    {
      "id": 1,
      "title": "算法分析与设计",
      "kind": "class",
      "weekday": 1,
      "weeks": [1, 2, 3],
      "start": "10:00",
      "end": "11:40",
      "place": "东11B403",
      "teacher": "杨春明",
      "source": "jwxt"
    },
    {
      "id": 25,
      "title": "数据结构综合设计 答辩",
      "kind": "event",
      "date": "2026-12-17",
      "start": "14:00",
      "end": "17:40",
      "source": "manual"
    }
  ]
}
```

- 每周重复的课用 `weekday + weeks`, 一次性的用 `date`
- `source`: `jwxt` (教务导入, 可被覆盖) / `jwxt-exam` (考试) / `manual` (手动)
- 周次由 `semester_start` 推算

## 业务逻辑

1. **采集**: 各平台 collector 拿原始数据, 优先实时, 隧道断或会话失效时退回 `data/raw` 快照
2. **解析**: 统一成 dict 列表 (课程 / 考试 / 作业)
3. **落库**: 课表与考试写入 `calendar.json`, 作业写 `data/out/homework.md`
4. **渲染**: `agenda.py` 按周展开日程; `grid.py` 合并理论课与实验课; `exporter.py` 截图导出 png
5. **查询**: `campus cal week` / `campus report` 只读本地缓存, 不发网络请求

课表生成 (`campus kb`): 教务 `getXskbByParam` 取理论课, 实践教学首页表格取实验项目,
合并成网格. 竖版左侧时间/课程名, 右侧地点, 下方教师.

排除规则: `timetable.EXCLUDED` 与 `grid.EXCLUDED` 里的课程 (已挂科/不上的课) 不导入也不渲染.

## 目录结构

```
campus/
  cli.py              所有子命令
  config.py           路径常量
  agenda.py           日程表读写、周次、md/html 渲染
  grid.py             课表合并与横/竖版渲染
  homework.py         跨平台作业汇总
  exporter.py         md/png 导出
  net.py              aTrust 隧道 / 教务会话检查
  auth/               各平台登录
  collectors/         jwxt / swust_sjjx / uplus / zhihuishu / chaoxing / duifene / xuetangx
  probe/              抓包录制
  core/ db/           预留
data/                 见上
scripts/              一次性探测与定时脚本 (daily_exams.py 等)
docs/feasibility.md   可行性验证记录
```

## 约束

- 采集只做采集, 不调 LLM
- 原始响应落盘, 改解析器不用重新登录
- 登录态按平台隔离
- 查询与采集分离, 查询不发网络请求
- 不代拖滑块、不猜凭据、不代写作业

## 当前已知限制

- aTrust 隧道断时教务 / U+ / sjjx 不可用
- 智慧树登录态已过期, 需要 `campus zhs login`
- 学堂在线《大学物理实验》为试学, 后续作业需学币兑换
- 评教列表接口返回空, 未接入
