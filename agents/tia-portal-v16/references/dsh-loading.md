**简体中文** · [English](dsh-loading.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 多客户端 Skill 加载与共用规范

本机只维护**唯一 Skill 源目录**：`D:\PLC\skills\tia-portal-v16`。  
项目级统一入口 `D:\PLC\.agents\skills\tia-portal-v16` 为指向唯一源目录的 Windows Junction，任何客户端均不得在别处维护独立副本。从 `D:\PLC` 启动工作区或将 `cwd` 设为 `D:\PLC`。

## 四种客户端加载方式与当前验证等级

> 严格区分三类状态：**实际独立开发通过**（新工程全链路创建、编译、重开及交付物生成） vs **仅 Skill 发现通过** vs **未验证**。

| 客户端 | 项目级加载与使用方式 | 工具接入方式 | 当前实测状态 |
| --- | --- | --- | --- |
| **Codex** | 以 `D:\PLC` 为工作目录打开会话，用 `$tia-portal-v16` 触发。 | 可用自带 `config.toml` 中的 v3.3.0 MCP，也可直接执行 `scripts/plc_workbench.py` STDIO CLI；可选使用 `scripts/plcsim_sky.mjs`（需 `node_repl` + `@oai/sky`）。 | **实际独立开发通过**（`PLC_Skill_Independent_20261124`，含 Skill 发现与 readback 哈希核对） |
| **Antigravity** | 打开工作区 `D:\PLC`。项目级自定义入口为 `.agents/skills/tia-portal-v16/SKILL.md`；若当前会话内置 `<skills>` 列表未自动列出该工作区技能，直接读取 `D:\PLC\skills\tia-portal-v16\SKILL.md` 及配套脚本。 | 未配置内置 TIA MCP 时无需改全局配置，直接在终端调用 `scripts/plc_workbench.py` STDIO CLI 与 `scripts/handover_pack.py`。 | **实际独立开发通过**（`PLC_TankPump_V16` 离线工程全链路 + 7 项人工交付物生成；另完成统一 `PortalOffline.exe` 监视表/强制表往返及故障非重启恢复回归）；自动技能列表发现**未在当前会话证实** |
| **OpenCode** | 以 `D:\PLC` 为 `cwd`，选择 `tia-portal-v16` 或 `@tia-portal-v16`。 | 无内置 TIA MCP 时直接通过终端执行 `scripts/plc_workbench.py` STDIO CLI。 | **仅 Skill 发现通过**（`opencode debug skill --pure` 命中 Junction 下 `SKILL.md`）；**未验证**模型独立开发 |
| **DeepSeek Harness** | 以 `D:\PLC` 为 `cwd`，在技能目录选择 `tia-portal-v16`（base directory 为 `D:\PLC\.agents\skills\tia-portal-v16`）。 | 默认无 TIA MCP，直接通过终端执行 `scripts/plc_workbench.py` STDIO CLI。 | **实际独立开发通过**（`PLC_TrafficLight_DSH_V16` 全链路创建、CPU 组态、变量、FB/DB/OB1 导入、软硬件编译、保存重开读回与 7 类交付物生成，见 `D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\REPORT.md`） |

## 共用与无侵入原则

1. **同一份 Skill 源**：修改 Skill 只改 `D:\PLC\skills\tia-portal-v16\`，通过 Junction 自动对所有项目级客户端生效。所有客户端共用同一正式 Openness 运行时 `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`，避免因路径/哈希分散而反复触发 Openness 授权。
2. **不改其他客户端全局配置**：`plc_workbench.py`、`aew_rpc.py` 与 `stable_session.py` 直接以子进程 STDIO 拉起已安装的 `TiaMcpServer.exe`，避免因接入某一个客户端的 MCP 配置影响其他客户端。
3. **统一验证命令**：

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
Get-Item 'D:\PLC\.agents\skills\tia-portal-v16' | Select-Object LinkType, Target
python -B "$skill\scripts\skill_selfcheck.py" --project D:\PLC
~~~

刷新只读发现凭证（不启动模型会话）：

~~~powershell
$codexCmd = (Get-Command codex -ErrorAction SilentlyContinue).Source
python -B "$skill\scripts\check_codex_discovery.py" $codexCmd --project D:\PLC
opencode debug skill --pure
~~~
