**简体中文** · [English](verification.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 离线验收标准与标准化人工 PLCSIM 仿真交付

本文件定义本机通用 PLC Agent Skill 的默认验收与交付口径。只有直接观测的编译器回执、保存重开读回与导出校验才能记为离线通过（E1/E2/E3）；只有人工或受控桌面在真实 PLCSIM 中观测的在线读值才能记为仿真通过（E4）。

## 证据分级

| 级别 | 含义 | 获取方式 |
| --- | --- | --- |
| E1 原生执行 | MCP/Openness 回执 `executed=true` 或原生编译返回零错误计数 | `plc_workbench.py`（`compile`、`hardware`、`source`、`import-xml`、`tags`、`watch-create`、`watch-import`、`force-import`、`tables-export`） |
| E2 保存/重开读回 | 保存后关闭并另开会话重开，路径、块、变量声明、监视表与导出 XML 一致 | `plc_workbench.py readback`（`inventory.json`、`exported/*.xml`）与 `tables-export` |
| E3 静态检查 | V16 XSD 片段校验 + 单 `Powerrail` + `TON.ET` 接线校验（`validate_lad.py`）与离线模型断言；不执行 Siemens 指令 | `validate_lad.py`、`static_scan.py` |
| E4 虚拟运行 | 人工在普通版 S7-PLCSIM 下载、RUN、注值并回传监视结果 | `handover_pack.py verify` + 人工填写模板与截图 |
| E5 未验证 | 仅有程序集签名或工具契约，未在本机实测执行 | 如需调用需先实测留证 |

E3 永远不能升级为 E4。写报告时逐项标注证据级别与对应文件路径。

## 标准化 7 项人工仿真交付物

完成任何离线 PLC 工程并经 `compile`、`hardware`、`readback` 验证后，按工程具体 I/O、DB 与控制逻辑编写 `<spec.json>`（参考 `templates/handover-spec.example.json`），运行：

~~~powershell
python -B D:\PLC\skills\tia-portal-v16\scripts\handover_pack.py generate --spec <spec.json> --output-dir <交付目录>
~~~

脚本生成以下 7 类可直接交接人工仿真的完整材料（不得写死特定示例项目的变量或测试逻辑）：

1. **完整可打开的 AP16 工程**：独立 `test_projects\<工程名>\<工程名>.ap16`（已启用 `IsSimulationDuringBlockCompilationEnabled = true` 并通过重开读回）。
2. **软硬件编译及重开报告**：`compile-report.md`（从真实 `software-compile.json`、`native-hardware.log`、`inventory.json` 解析状态、错误/警告计数与块/表清单）。
3. **输入/输出与内部变量地址映射表**：`io-and-tag-map.md` 与 `io-and-tag-map.csv`。
4. **监视表、强制表与 SIM 表**：`WatchTable_<名称>.xml`、`ForceTable.xml`（已在 V16 实测可通过 `plc_workbench.py watch-create`/`watch-import`/`force-import`/`tables-export` 使用正式 `runtime/PortalOffline.exe` 原生写入工程并往返导出，未授权时可按表在 TIA 人工建表）与 PLCSIM `sim-table.csv`。
5. **工程专属测试用例**：`test-cases.md` 与 `test-cases.json`（覆盖前置条件、输入时序、预期输出、等待窗口及通过判据）。
6. **人工仿真操作指南**：`manual-simulation-guide.md`（涵盖启动仿真、核对 `PLCSIM` 虚拟接口、禁止物理网卡、下载与 `RUN`、强制表/监视表/SIM 表操作、安全退出：停止强制 → 转至离线 → CPU `STOP`）。
7. **仿真结果记录模板**：`simulation-record-template.md` 与 `simulation-record-template.json`（人工填写后可交回 Agent 运行 `handover_pack.py verify --cases test-cases.json --results <filled.json>` 自动核对）。

## 离线验收通过判据

一个独立开发的 V16 PLC 工程达到可交付人工仿真的标准，必须同时满足：
1. 独立 `AP16` 路径（位于 `D:\PLC\test_projects\` 下，非保护工程），`IsModified=false`，重开后设备、软件路径和 `IsSimulationDuringBlockCompilationEnabled=true` 一致（E2）。
2. 全部期望变量表与程序块（OB/FB/FC/DB）存在，OB1 调用接线与导出 XML 语义正确（E1/E2/E3），且所有新生成的 LAD XML 通过 `validate_lad.py`（含 `TON.ET` 与单电源线校验）。
3. 软件编译 `State=Success`、`ErrorCount=0`；硬件编译 `Errors=0`，保留的默认警告（如未配置保护级别）有记录说明（E1）。
4. 已生成上述 7 项人工仿真交付材料（推荐在已批准正式 `runtime/PortalOffline.exe` 时一并写入原生监视表与强制表），且无未声明的虚拟运行或真机连接（`simulation=not-run` 时明确标注待人工 PLCSIM 验证）。

## Codex 可选仿真能力（`plcsim_sky.mjs`）

- `scripts/plcsim_sky.mjs` 与 `scripts/plcsim_plan.py` 保留用于 **Codex `node_repl` + `@oai/sky` 可选桌面仿真路径**。
- 该适配器强依赖 Codex 专属的 `@oai/sky`（`list_windows`、`get_window`、`get_window_state`、`click`、`type_text`、`press_key`），**不作为通用 Skill 的默认要求**。不具备 `@oai/sky` 的客户端（如 Antigravity、DeepSeek Harness、OpenCode）一律走上文标准化人工 PLCSIM 交接流程，不得自行开发替代 GUI 后端或专用仿真 MCP。
- 已知技术边界：本机普通版 S7-PLCSIM V16 无 PLCSIM Advanced SDK（v3.3.0 无仿真工具；rc.3 调用 `ListPlcSimAdvancedInstances` 缺少 `Siemens.Simatic.Simulation.Runtime.Api.x64.dll`），不要重复探索 Advanced API。
