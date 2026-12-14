"""正式采集器.

命名约定: 一个平台一个子包, 每个子包自带 probe 快照的解析器与字段映射.

目录骨架 (验证通过后再填):

    collectors/
      base.py        采集器基类: 会话管理, 幂等落库, 失败上报
      jwxt/          教务系统        -> RawSnapshot + 课表/考试
      chaoxing/      学习通
      zhihuishu/     智慧树 / 知到
      xuetangx/      学堂在线
      duifenyi/      对分易
      uplus/         U+

约定: 采集器只产出 RawSnapshot, 解析器单独一层, 两者不混在一个文件里.
"""
