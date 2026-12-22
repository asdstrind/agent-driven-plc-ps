**简体中文** · [English](environment.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 本机环境、MCP 接入与会话

本文件记录 2026-11-24 在 D:\PLC 实测的 V16 环境。证据路径均为本机绝对路径。

## 路径与版本

| 组件 | 位置 | 版本（只读核对） |
| --- | --- | --- |
| TIA Portal V16 | `D:\PLC\Automation\Portal V16`，主程序 `Bin\Siemens.Automation.Portal.exe` | 文件/产品 1600.0.3102.1；安装登记 V16.00.00.00_31.02.00.01 |
| Openness V16 | `D:\PLC\Automation\Portal V16\PublicAPI\V16` | `Siemens.Engineering.dll` 程序集 16.0.0.0，文件 1600.0.3102.1；`Schemas` 为 V16 XSD |
| 正式 Openness 运行时 | `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`（构建元数据 `runtime\PortalOffline.build.json`） | `2.0`（8 模式全集，见 `PortalOffline.cs`） |
| 普通版 S7-PLCSIM V16 | `D:\PLC\Simulation\Automation\S7-PLCSIM V16\Bin\Siemens.Simatic.PlcSim.Compact.exe` | 文件 1600.0.3100.1301 |
| Automation License Manager | 安装登记 `D:\PLC\Automation\Automation License Manager`，Windows 服务程序 `C:\Program Files\Common Files\Siemens\sws\almsrv\almsrv64x.exe` | 安装登记 06.00.0501；事件记录服务程序 600.501.201.5 |
| 稳定版 MCP v3.3.0 | `D:\PLC\MCP\automation-engineering-workbench\TIA_MCP_Delivery_v3.3.0_20261003\runtime\v16\TiaMcpServer.exe` | 3.3.0.0，60 个工具 |
| 候选版 MCP v4.0.0-rc.3 | 同安装根 `TIA_MCP_Delivery_v4.0.0-rc.3_20261123\runtime\v16\TiaMcp.FoundationHost.exe` | 4.0.0-rc.3，本机曾列出 96 个工具、V16 总清单 354 项 |
| 主机运行时 | Windows 11 中文家庭版，DisplayVersion 25H2，build 10.0.26200（UBR 9974） | .NET Framework 4.8.09221，Release 533509 |
| 当前用户 | `<workspace-account>`，`whoami /groups` 中 `Siemens TIA Openness` 为 Enabled | 2026-11-24 重新登录后生效 |

基线记录见 `D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`。

## MCP 接入配置

Codex 的只读配置在 `%USERPROFILE%\.codex\config.toml`，不要修改。当前条目逐字如下：

```toml
[mcp_servers.automation_engineering_workbench_v16]
command = "D:\\PLC\\MCP\\automation-engineering-workbench\\TIA_MCP_Delivery_v3.3.0_20261003\\runtime\\v16\\TiaMcpServer.exe"
args = ["--release-key", "16", "--transport", "stdio", "--public-api", "D:\\PLC\\Automation\\Portal V16\\PublicAPI\\V16"]
cwd = "D:\\PLC"
startup_timeout_sec = 60
tool_timeout_sec = 180
```

- 启动方式：由客户端以上面的 `command` + `args` 启动 STDIO 子进程（工作目录 `D:\PLC`），MCP 初始化成功后才可调用工具；进程退出即会话结束。稳定版服务本身不显示窗口，也不启动 TIA。
- MCP 是**可选**接入。Codex 用原生配置；其他 Agent（包括 DeepSeek Harness、Antigravity）直接调用 `scripts/plc_workbench.py` / `scripts/stable_session.py` 的 STDIO 客户端拉起同一服务，不要求修改各客户端全局配置。
- 服务只导出工具契约，不启动 TIA。必须先有同 Windows 桌面会话里的 TIA 进程，MCP 只能附着。
- 候选版独立启动参数：`TiaMcp.FoundationHost.exe --release-key 16 --tia-portal-location "D:\PLC\Automation\Portal V16"`。使用自身的 `ConnectPortal`、`FindTools`、`CallTool`、`DisconnectPortal`，不与稳定版会话混用。

## 启动、连接、断开与会话管理

1. 在从开始菜单或桌面启动的可见空 TIA Portal V16 实例准备就绪后，记录目标 AP16 完整路径、Portal PID 和软件路径。
2. STDIO 客户端初始化后先 `ListPortalProcessProjects`（或 `plc_workbench.py processes`）。核对 `Processes[].ProcessId`、`ProjectPath` 和 `OsStartTimeUtc`，只连接预期的 PID。
3. `Connect(processId)` 附着现有进程。若工程已在 TIA 中打开，用 `AttachToOpenProject(projectName, expectedProjectFile)`；否则先 `OpenProject` 预览再执行。`GetProject`/`GetProjectTree` 读回工程身份和软件路径。
4. 写操作：预览（`dryRun=true`）→ 带 `expectedProjectFile` 和响应的 `PlanHash`/`InventoryHash` → `dryRun=false, confirm=true`；检查回执的 `executed`。工程修改后显式 `SaveProject`。
5. 收尾：本会话打开的工程在保存后可 `CloseProject`（默认先预览）；借用的工程用 `plc_workbench.py close`（或故障丢弃恢复 `close --discard`）关闭。`Disconnect` 结束工作会话，**该宿主进入终止态**，后续调用需新宿主/新 MCP 会话重新枚举连接。
6. 出现 “previous native request has an unknown outcome” 时不要重试猜测；用新会话 `status` / `inspect` / `readback` 核对工程、块和变量清单，确认上次结果后再继续或用 `close --discard` 安全回收。

## Windows Openness 权限与白名单机制（防重复触发）

- **用户组与桌面会话**：TIA 和调用者必须在同用户的交互桌面会话。`whoami /groups` 核对 `Siemens TIA Openness` 为 Enabled；Low Integrity 沙箱或隔离会话会报 `EngineeringSecurityException: Security error. The operation has timed out.`（证据：`native\host.log`）。
- **Openness 16.0 白名单精确匹配路径与哈希**：TIA Portal V16 将已批准的调用方登记在 `HKLM\SOFTWARE\Siemens\Automation\Openness\16.0\Whitelist\<ExeName>\Entry*`，每条记录同时校验 **`Path`**（完整可执行文件路径）、**`DateModified`** 与 **`FileHash`**（SHA-256 Base64）。
  - **为什么过去反复触发授权**：若每次编译到不同 `--evidence` 目录，或不同客户端/任务选用 `D:\PLC\docs\` 下不同历史版本 `.exe`，都会因 `Path` 或 `FileHash` 变化而重新弹出 `Openness 访问 (0033:000666)` 阻塞。
  - **统一做法**：所有 Agent 一律默认使用唯一正式运行时 `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`（不要在非必要时重编或切换 `--native-exe`）。位于 `D:\PLC\docs\plc-functional-v16-evidence\` 与 `D:\PLC\docs\plc-tankpump-v16-evidence\` 下的历史 `.exe` 仅作历史验收证据保留，不再作为默认运行时。
  - **可见桌面窗口前提**：从代理后台任务启动的 TIA 实例可能无法在用户桌面弹出交互授权框；需要触发首次 Openness 授权时，应由用户从开始菜单或桌面启动可见的空 TIA Portal V16。
  - **人工审批与只读诊断**：弹出 `Openness 访问 (0033:000666)` 时，向用户核对调用路径与 SHA-256 后由用户选择 **「全部是 (Yes to all)」**（推荐，写入白名单后同路径+同哈希不再重复弹窗）或「是」。**严禁**绕过弹窗或手工篡改注册表白名单。执行前可先跑 `plc_workbench.py doctor` 只读查看 `officialNativeHelper.whitelist.status`（`matched` / `not-matched` / `stale-hash`）。
- **稳定版回执约定**：稳定版明确声明 `nativeAcceptance: unverified`、“serverCommit: never”。原生拒绝以实际回执为准，不以工具说明推断。

## ALM 与 STEP 7 V16 许可证故障（历史记录）

2026-11-24 12:50，Windows 事件 1000 记录 almsrv64x.exe 600.501.201.5 在 Scpwin64.dll 1.0.0.12 内以 0xc0000005 退出。服务管理器记录 12:50、13:37、13:42 的意外停止。16:07–17:04 复测显示独立 Compact 的未组态 SIM-1200 能上电，但从 TIA 对工程启动仿真仍报「无法找到 STEP 7 V16 许可证」。本机有两个同名 `Automation` 目录（`D:\PLC\Simulation\Automation` 与 `D:\PLC\Automation`），分别用于普通版 S7-PLCSIM V16 与 TIA Portal/ALM。

1. 默认离线工程维护与交接不启动 PLCSIM，也不修改 ALM、服务启动项或 `C:\AX NF ZZ`。
2. 人工在 PLCSIM 执行仿真时如遇到许可证弹窗，先通过已安装的 `almapp\almgui64x.exe` 按 **View → Management → 本机 → C:** 核查许可状态，必要时联系用户或 Siemens 官方支持，不由 Agent 自行处置许可证。

续做证据见 D:\PLC\docs\plc-functional-v16-evidence\alm-resume。

## 证据与参考

- 部署与验收：`D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`
- 仿真指南：`D:\PLC\docs\PLC_Functional_Test_V16_仿真指南.md`
- 能力边界：`D:\PLC\docs\PLC_Functional_Test_V16_能力边界.md`
- DeepSeek Harness 独立验收报告：`D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\REPORT.md`
- 本次针对性维护与实测证据：`D:\PLC\docs\skill-maintenance-20261124-evidence\`
- MCP 工具 schema：`D:\PLC\docs\workbench-v16-evidence\simulation-interface\tools.json`（60 项，SHA-256 `11E74D79CE8CFDE2D0CE84167B9B4F30EB7EBB275193BC7EA3E5200C2D4BC1EF`）
