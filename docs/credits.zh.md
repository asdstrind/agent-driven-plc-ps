**简体中文** · [English](credits.en.md)　 · 　[首页](../README.md) · [开发全记录](development.zh.md) · [影像馆](gallery.md) · [终版工程](../projects/README.md) · [复验与构建](reproduce.md) · [许可范围](../LICENSING.md)

# MCP、Skill 与本项目的改动

项目用了两套 MCP 工具体系。PLC 侧把上游工具组织为一个项目级 Skill，PS 侧在既有项目上做 16.0 版本适配和工具扩展。还原工程与运行联调时写的程序单独归到案例代码。下表按实际来源标注，感谢原作者与提供既有工程、模型和实验条件的老师、同学。

## 从哪里开始

| 上游 | 版本及作者 | 使用范围 |
| --- | --- | --- |
| [Automation Engineering Workbench](https://github.com/asckye/automation-engineering-workbench/tree/v3.3.0) | asckye 仓库，原 TIA Portal Openness MCP。稳定包 v3.3.0 的 [MIT 声明](../agents/tia-portal-v16/UPSTREAM-LICENSE) 署名 bulaofen0036-coder | TIA V16 的 MCP 服务，工程连接、程序块、标签和编译。60 项稳定工具由上游提供 |
| [tiaportal-mcp](https://github.com/asckye/automation-engineering-workbench/blob/v3.3.0/tools/tiaportal-mcp/skill/SKILL.md) | 同一发行包提供的 Skill | 版本相关调用方法和示例的参考。与我们的 `tia-portal-v16` 分开计数 |
| [Siemens TIA Portal AI Extensions](https://github.com/siemens/tia-portal-ai-extensions/tree/b5c7041648dc10f9225ef082306ade6c335b8771/openness_development/skills) | Siemens，`b5c7041`，随包的 UPSTREAM.json 标注 MIT | 稳定包在 `reference/siemens-openness/skills` 收录 32 份参考定义。包内存在只能说明可查阅，无法证明每份都单独加载或执行过 |
| [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a) | ShuiYinMaster，版权署名 SHUIYIN，[MIT](../agents/ps16/LICENSE) 和 [NOTICE](../agents/ps16/NOTICE.md) | 复用 TxAgent、工具注册、命名管道与 MCP 桥接基础 |
| [opcua-asyncio](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) | FreeOpcUa 项目，asyncua 1.1.8 | 本机 UA 测试服务的库依赖。对超时会话清理的一个局部修改见 [复验说明](reproduce.md) |

Codex 作为开发客户端参与资料阅读、程序与测试生成、工具调用和排错。TIA Portal、Openness、PLCSIM、WinCC 与 Tecnomatix Process Simulate 及其 SDK 属于各自厂商。厂商安装介质、SDK、许可文件和模型服务密钥均未随本仓库分发。

## 我们在 PLC 侧增加了什么

[`tia-portal-v16`](../agents/tia-portal-v16/SKILL.md) 以工程身份确认、离线编译与仿真交接为核心。它包含 11 个脚本、6 份参考文档、3 个模板和 1 套双电机示例。工作区目录联接指向同一份内容，只计一次。另有 5 个 C# 工具，和 Skill 分目录存放。

| 本项目入口 | 解决的问题 |
| --- | --- |
| [plc_workbench.py](../agents/tia-portal-v16/scripts/plc_workbench.py)、[aew_rpc.py](../agents/tia-portal-v16/scripts/aew_rpc.py)、[stable_session.py](../agents/tia-portal-v16/scripts/stable_session.py) | 统一 STDIO 调用、PID 与路径确认、标签、导入、编译与回读 |
| [lad_builder.py](../agents/tia-portal-v16/scripts/lad_builder.py)、[validate_lad.py](../agents/tia-portal-v16/scripts/validate_lad.py) | 生成可复用 LAD 片段，先检查结构和接口 |
| [PortalOffline.cs](../agents/tia-portal-v16/scripts/PortalOffline.cs)、[Openness 工具](../agents/openness) | 对接原生硬件与监视表、强制表导入导出，检查组态、运动轴和版本接口 |
| [交付打包](../agents/tia-portal-v16/scripts/handover_pack.py)、[联仿计划](../agents/tia-portal-v16/scripts/plcsim_plan.py)、[模板](../agents/tia-portal-v16/templates/manual-simulation-guide.md) | 把需要人工执行的步骤、预期值和留证方式交给操作者 |
| [自检](../agents/tia-portal-v16/scripts/skill_selfcheck.py)、[发现检查](../agents/tia-portal-v16/scripts/check_codex_discovery.py) | 核对依赖和工具可见性。`plcsim_sky.mjs` 是可选客户端适配 |

历史脚本包含原工作站的目录约定与中文对象名。仓库摘选 [Stage37–40 开发脚本](../development)，便于追溯生成与检查细节。部分脚本依赖早期阶段的本机中间文件，不能从空目录一键重建全部四十个阶段。

## 我们在 PS 侧增加了什么

[适配说明](../agents/ps16/compat-README.md) · [71 项工具与权限](../agents/ps16/compat-TOOLS.zh-CN.md) · [虚拟 I/O](../agents/ps16/compat-VirtualIO-PS16.md)

[兼容补丁](../agents/ps16/ps16-mcp-compat.patch) 针对上游 `8952c5d`。早期本地基线 `1326ae2` 可发现 5 项，4 项默认只读。扩展版本 `0a946e5` 可发现 71 项，24 项在日常只读配置中开放，其余 47 项由独立编辑配置提供。**66 是两个本地 PS16 目录的差值**。仓储项目未发现另一份独立 PS Skill。

| 模块 | 工具数 | 只读 | 仓储日志里的例子 |
| --- | ---: | ---: | --- |
| P0 工程与连接 | 9 | 4 | `study_status` |
| P1 场景 | 19 | 6 | `get_object_pose`、`get_object_geometry` |
| P2 机器人 | 11 | 4 | `robot_forward_kinematics`、`set_robot_joints` |
| P3 工艺与路径 | 11 | 2 | 这批仓储日志未出现 |
| P4 仿真与碰撞 | 8 | 4 | `collision_check` |
| P5 虚拟 I/O | 13 | 4 | `plc_map_signal`、`plc_list_signals` |
| **合计** | **71** | **24** | [完整目录](../evidence/mcp/ps16.csv) |

本地差异涉及 31 个文件。补丁收录 26 个实现、构建、测试和说明文件，排除 5 份包含工作站信息的验收 JSON。涉及 `compat/ps16` 的宿主、命令、虚拟 I/O、测试，以及 `Agent/Core` 与 `McpBridge` 的审计、会话、注册和桥接修改。[应用方法](reproduce.md) 提供基点与检查命令。

已验证空白工程保存、另存与重开、样例机器人运动学、双点路径、碰撞读取、信号映射与虚拟反馈。综合样例重定位后被 SDK 标记为含未持久化组件，保存保护拒绝写入。这项保存重开未通过完整验证，不能由 71 项可见性推出全目录验收通过。

## 实际请求与工具目录

| 保留的开发日志 | 方法种类 | 请求行数 |
| --- | ---: | ---: |
| [PLC 稳定版](../evidence/mcp/tia-v16.csv)，300 份 | 20 | 1,221 |
| 其中 Stage37–40，66 份 | 15 | 303 |
| [PS16](../evidence/mcp/ps16.csv)，Stage16–19 的 28 份 | 20 | 1,396 |
| [PLC 候选版](../evidence/mcp/tia-candidate.csv)，8 份，单列 | 8 | 85 |

按 `tools/call` 请求行计数，包含重试、错误和拒绝。PLC 后四阶段分别记录 52、121、69、61 次。PS 的 20 种方法中，17 种属于只读目录，另外三种是 `set_robot_joints`、`plc_create_logic_pin` 和 `plc_map_signal`。候选版 v4.0.0-rc.3 的 96 项工具与稳定版有重叠，另有 8 次 `CreateDevice` 返回未知工具，未计入该行。只发布聚合表，保留零次项目以便区分可见与实际请求。

## 运行代码和发布边界

[PLC 发布程序](../src/plc)、[PS 扩展与回环](../src/ps16)、[离线记录复核](../verify.py) 和 [工单回放](../replay.html) 属于本案例的实现。它们没有注册成新的 MCP 方法。标准版工具依赖与本项目增量分别保留。

本项目的原创代码和文档文字采用 [MIT 许可证](../LICENSE)。上游组件保留原许可与署名。原生工程、课程资料、组员模型、实验数据和影像的使用范围见[许可范围说明](../LICENSING.md)。私有工程可能保留设备标识、网络参数与作者信息。公开前应从审核过的文件创建发布副本，同时审核历史提交和相关构建记录。
