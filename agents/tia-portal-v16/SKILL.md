---
name: tia-portal-v16
description: 在 D:\PLC 使用本机 TIA Portal V16、Workbench STDIO、Openness 和人工 S7-PLCSIM 交接开发、编译及验证离线 PLC 工程。不依赖 Codex 专属工具，交付可直接人工仿真的完整工程与 7 类交付物。
---

**简体中文** · [English](SKILL.en.md)　 · 　[命令速查](references/commands.md)

# TIA Portal V16

默认工作模式为**离线 PLC 工程开发与标准化人工 PLCSIM 仿真交接**。在 `D:\PLC` 使用独立 `test_projects\<工程名>\<工程名>.ap16` 与显式 Portal PID；保留既有验收工程、许可证与各客户端 MCP 配置。核心开发与交付链路不依赖任何客户端专属工具。

1. **环境与工程底座**：先运行 `scripts/plc_workbench.py` 的 `doctor`、`catalog`（核对 v3.3.0 / 60 工具）和 `processes`。需要空专用 Portal 实例时从开始菜单或桌面启动可见 TIA V16 并取其 PID。`create`、`tags`、`import-xml`、`source`、`compile`、`readback`、`status` 经直接 STDIO 调用 Workbench v3.3.0，无需修改客户端 MCP 配置；每次运行或重试的 `--evidence` 必须是全新不存在的目录。
2. **统一 Openness 运行时与原生表接口**：硬件组态、硬件 `ICompilable` 编译、工程安全关闭及监视表/强制表操作统一使用唯一正式运行时 `runtime/PortalOffline.exe`（由 `scripts/PortalOffline.cs` 经 `plc_workbench.py build-helper` 编译；历史目录 `.exe` 仅作证据保留）。正式运行时首次出现或重编后需在可见交互桌面由用户批准 `Openness 访问 (0033:000666)`（建议选「全部是」以写入 `Path`+哈希白名单）；`watch-create`、`watch-import`、`force-import` 与 `tables-export` 均已在本机 V16 实测通过（未批准时回退到最简人工建表步骤）。
3. **LAD 组件复用、静态检查与故障恢复**：编写新工程 LAD XML 时优先复用 `scripts/lad_builder.py`（轻量组件，非通用编译器）；`TON` 定时器 `ET` 引脚必须接线（不用时接 `<OpenCon />`）。导入前必须通过 `scripts/validate_lad.py`（V16 XSD + 单 `Powerrail` + `TON.ET` 接线校验）。若 `import-xml`/`source` 失败，先读 `failure.json` 中的 `projectState`，再用 `status` 与 `close` / `close --discard` 在同 PID 安全恢复，无需重启 TIA。完成后必须保存、关闭并用 `readback` 重开读回工程属性、块清单、标签声明及原生导出 XML。
4. **标准化人工仿真交付**：每个新工程完成后，用 `scripts/handover_pack.py generate` 与 `templates/` 生成 7 类交付物（可打开的 AP16、软硬件编译与重开报告、I/O 与内部变量映射表、监视/强制/SIM 表、工程测试用例、人工仿真指南、结果记录模板），供人工在 PLCSIM 执行后回传 `handover_pack.py verify` 核对。
5. **可选仿真能力与范围边界**：默认流程不启动 PLCSIM、不连接真实 PLC、不操作 ALM/许可证。`scripts/plcsim_sky.mjs` 为 **Codex 可选仿真能力**（依赖 Codex `node_repl` 与 `@oai/sky`），其它客户端默认走人工仿真交接。

- [本机命令、通用参数与排障](references/commands.md)
- [本机环境与 Openness 权限排查](references/environment.md)
- [稳定版 60 项工具索引](references/stable-mcp.md)
- [离线工程、Openness 与 LAD 规范](references/engineering.md)
- [离线验收与 7 项人工仿真交付](references/verification.md)
- [多客户端 Skill 加载与共用规范](references/dsh-loading.md)
- [双电机完整示例与复现流程](examples/two-motor/workflow.md)
- [交付配置示例](templates/handover-spec.example.json) · [人工指南模板](templates/manual-simulation-guide.md) · [记录模板](templates/simulation-record-template.md)
