**简体中文** · [English](engineering.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 离线工程、硬件、变量、块与 LAD XML

适用稳定版 v3.3.0 + V16 原生 Openness（统一正式运行时 `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`）。实测证据来自 `D:\PLC\test_projects\PLC_Functional_Test_V16\`（`plc-functional-v16-evidence`）、`D:\PLC\test_projects\PLC_TankPump_V16\`（`plc-tankpump-v16-evidence` 与 `skill-maintenance-20261124-evidence`）及 `D:\PLC\test_projects\PLC_TrafficLight_DSH_V16\`（`PLC_TrafficLight_DSH_V16_evidence`）。

## 工程生命周期

1. 先确认目标是**独立**测试 AP16（本机约定只在 `D:\PLC\test_projects\` 下、不以 `AEW_V16_Acceptance_` 开头）。记录完整路径、Portal PID 和软件路径。
2. `CreateProject` 以已存在父目录 + 工程名预览，确认返回的完整 AP16 路径后执行；随后 `SaveProject`、`CloseProject`。实测回执见 `mcp-create.json`。
3. 打开：本会话自己开的工程用 `OpenProject`；已在 TIA 中打开的工程用 `AttachToOpenProject(projectName, expectedProjectFile)`。借用工程不能由本会话关闭（除非显式执行 `plc_workbench.py close` / `close --discard`）。
4. 重开读回：`GetProject` + `GetProjectTree` + `GetBlocks`/`GetBlockInfo`/`ReadPlcTags`/`GetPlcWatchTables`，核对路径、块类型、语言、编号和地址，再导出原生 XML。实测见 `reopen.log`、`stable-reopen\inventory.json`、`stable-reopen\exported\*.xml`。
5. 保存后确认 `IsModified=false`。不要在未保存时直接断开并遗忘工程状态。

## 硬件组态

- 稳定版 60 工具**没有**创建设备、插入 CPU 或硬件编译入口。这些走本机 V16 Openness `Siemens.Engineering.dll`（16.0.0.0），由 `runtime/PortalOffline.exe`（源码 `scripts/PortalOffline.cs`）执行：
  - 取目录：`project.HwUtilities.Find("ModuleInformationProvider")`（`ModuleInformationProvider`）；
  - 查订货号：`FindModuleTypes("<订货号前缀>")`，从返回的精确字符串选一个；
  - 插入：`project.Devices.CreateWithItem(exactTypeIdentifier, deviceName, cpuName)`；
  - 硬件编译：设备 `GetService<ICompilable>().Compile()`，读取 `State`/`ErrorCount`/`WarningCount` 和 `Messages`。
- 本机实测 CPU：`OrderNumber:6ES7 214-1AG40-0XB0/V4.4`（CPU 1214C DC/DC/DC）。目录同时列出 V4.0–V4.4，必须用 `Single` 精确匹配，不能模糊选。
- 编译仿真工程前设置 `project.IsSimulationDuringBlockCompilationEnabled = true`，保存后重开仍读回 `True`。
- 硬件编译警告不阻塞：本机 CPU 1214C 默认报 `Warning; Errors=0; Warnings=1`，唯一警告是“does not contain a configured protection level”。保留该默认设置，不要为消警告改保护配置。

## 变量表

- `CreatePlcTagTable(plc, group, name)` 建表，`CreatePlcTag(plc, table, name, dataType, address)` 建变量；地址用 Siemens 逻辑地址（`%I0.0`、`%Q0.0`、`%M100.0`）。两者都先预览再执行。
- `ReadPlcTags(plc, table)` 返回 `Name/DataType/Value`，`Value` 是逻辑地址而不是在线值。`plc` 用完整软件路径，`table` 用根组表名。

## 监视表、强制表与 PLCSIM SIM 表

- **Workbench MCP v3.3.0（及 rc.3）**：仅提供只读清单与导出工具 `GetPlcWatchTables`（rc.3 为 `ListPlcWatchTables`）与 `ExportPlcWatchTable`；实测 `GetPlcWatchTables` 元信息明确声明 `scope: ordinary PLC root/user-group watch-table paths only; force tables, entries and live values excluded`。MCP 不提供创建或导入监视表/强制表的入口。
- **V16 原生 Openness（已通过统一正式 `runtime/PortalOffline.exe` 实测闭环）**：
  - `WatchTables`（`PlcWatchTableComposition`）：实测 `watch-create`（`06i-watch-create`，`Created WatchTable: Watch_TankSim`）、`watch-import`（`09d-watch-import`，`Imported WatchTable: Watch_TankSim`，12 条目全部导入并保存）与 `tables-export`（`11-tables-export-after`，`WatchTables=1`）往返通过。
  - `ForceTables`（`PlcForceTableComposition`）：无 `Create(String)` 方法，但支持 `Import(FileInfo, ImportOptions.Override)` 与 `Export`。实测 `force-import`（`10b-force-import`，导入内置名称 `<Name>Force table</Name>`、条目 `%IB0:P` / `Hex` / `16#00`）与 `tables-export`（`11-tables-export-after`，`ForceTables=1`，导出保留 `MonitorTrigger=Permanent`）往返通过。
  - **V16 表 XML 关键规则（实测踩坑总结）**：
    1. `PlcWatchTableEntry` 对引用 DB 符号且无绝对地址的条目（例如 `"DB_TankStatus".PumpRunning`），若把空 `<Address></Address>` 和 `<DisplayFormat>` 写在 `<Name>` 之前，Openness 导入会在 `SetAttributes` 报 `The attribute '...WatchTableEntry.DisplayFormat' cannot be set ... because the assigned block is inconsistent`（证据：`09-watch-import\native-watch-import.log`）。正确顺序是**`<Name>` 在先、省略空 `<Address>`、`<DisplayFormat>` 在后**（`scripts/handover_pack.py` 已按此修复）。
    2. 强制表内置表名为 `Force table`，不能用 `ForceTables.Create(...)` 新建第二张表，需在 `<SW.WatchAndForceTables.PlcForceTable>` 中使用 `<Name>Force table</Name>` 并以 `ImportOptions.Override` 导入。
    3. `tables-export` 对每个表先试 `ExportOptions.WithDefaults`，如遇 `EngineeringException` 自动删残余文件并回退 `ExportOptions.None`。
- **SIM 表边界**：普通版 S7-PLCSIM V16 无离线生成 `.simtable` 文件的官方 API，`scripts/handover_pack.py` 会同步交付 `sim-table.csv` 与最简人工操作指南。

## 程序块：SCL、DB、UDT、FB、FC、OB

- 外部源导入：`ImportPlcExternalSource(softwarePath, groupPath="", filePath=<本地 .scl/.db/.udt/.awl>)`。V16 稳定入口只收根路径的 ASCII 文件；先预览，再带 `expectedProjectFile` 和 `PlanHash` 执行。回执里的 `SourceName` 是生成时要用的真实名字（可能与文件名不同），不要猜。
- 生成块：`GenerateBlocksFromExternalSource(softwarePath, externalSourceName=<实际SourceName>)`。它会**覆盖同名块**，执行前先查对象库存。生成不是编译，下一步必须 `CompileAndDiagnosePlc` 并读诊断。
- **普通 FB 的实例 DB 必须用外部 `.db` 源生成**（可用 `scripts/lad_builder.py` 的 `instance_db_source(db_name, fb_name)` 生成）：

  ```text
  DATA_BLOCK "DB_Sequence"
  { S7_Optimized_Access := 'TRUE' }
  VERSION : 0.1
  NON_RETAIN
  "FB_Sequence"
  BEGIN
  END_DATA_BLOCK
  ```

  V16 原生 `PlcBlockComposition.CreateInstanceDB` 在本机被拒绝：`The action "Create" can only create instance DBs from 'ProDiag'.`（证据 `native\finalize.log`）。虽有 `NON_RETAIN` 声明，V16 导出的 CTU 实例成员 Counter 仍标为 `Remanence="Retain"`；掉电保持行为需在线验证。
- 加载顺序按依赖：tags → 全局 DB → FB → 实例 DB → FC → OB，最后软件编译 + 硬件编译。

## V16 LAD SimaticML 规范与 `TON.ET` 接线要求

优先复用 `scripts/lad_builder.py` 或从同代 TIA V16 导出的等价块取模板，不要从 V21 降级翻译。

- 文档根 `Document`，`Engineering version="V16"`。块元素 `SW.Blocks.OB|FB|FC|GlobalDB|InstanceDB`，`ID="0"`；`AttributeList` 里 `AutoNumber`、`Interface/Sections`、`MemoryLayout`、`Name`、`Number`、`ProgrammingLanguage`。OB 另加 `SecondaryType="ProgramCycle"`。
- `Interface/Sections` 用 `xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v4"`；区段顺序 Input/Output/InOut/Static/Temp/Constant；系统数据类型（`TON_TIME`、`TOF_TIME`、`TP_TIME`、`CTU_INT`、`CTD_INT`）带 `Version="1.0"`。
- 网络 `SW.Blocks.CompileUnit` 内 `NetworkSource/FlgNet` 用 `xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"`；`Parts` 与 `Wires` 并列；网络标题 `Culture` 必须存在目标工程中（本机为 `zh-CN`）。
- **每个网络只能有一个电源线**：一个 `Wire` 内放一个 `Powerrail`，所有并联支路的首个触点用多个 `IdentCon`/`NameCon` 挂到同一个 rail Wire 上；多条支路汇入 `Part Name="O"`（`TemplateValue Name="Card" Type="Cardinality"`）。

### `TON` 定时器 `ET` 引脚强制接线规则（实测验证）

在 TIA Portal V16 中，XSD 校验（`SW.PlcBlocks.LADFBD_v4.xsd`）本身**不会**拦住未接线的 `TON.ET`，但原生 `ImportBlock` 会直接拒绝：
`Cannot create the 'SW.Blocks.CompileUnit' object ... The connection with the name 'ET' is not connected to the object with the UID '21'.`（证据：`D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\07-fb\failure.json`）。

**规则**：V16 `Part Name="TON"` 的 **`ET` 引脚必须在 `<Wires>` 中存在接线**：
1. **不用 `ET` 值时接 `<OpenCon />`**（已在 `PLC_TrafficLight_DSH_V16` 导入并通过编译重开，导出实证：`D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\15-readback\exported\FB_TrafficLight.xml`）：

```xml
<Part Name="TON" Version="1.0" UId="27">
  <Instance Scope="LocalVariable" UId="28">
    <Component Name="TimerGreen" />
  </Instance>
  <TemplateValue Name="time_type" Type="Type">Time</TemplateValue>
</Part>
...
<Wire UId="39">
  <NameCon UId="27" Name="ET" />
  <OpenCon UId="30" />
</Wire>
```

2. **需要输出经过时间时接 `Time` 类型变量（`<IdentCon />`）**（已在 `PLC_Functional_Test_V16` 导入并通过编译重开，导出实证：`D:\PLC\docs\plc-functional-v16-evidence\stable-reopen\exported\FB_Sequence.xml`）：

```xml
<Access Scope="LocalVariable" UId="25">
  <Symbol>
    <Component Name="DelayElapsed" />
  </Symbol>
</Access>
...
<Wire UId="39">
  <NameCon UId="28" Name="ET" />
  <IdentCon UId="25" />
</Wire>
```

- `scripts/validate_lad.py` 已新增静态检查：在 XSD 校验后强制检查每段至多 1 个 `<Powerrail />`，以及每个 `TON` 部件在 `<Wires>` 中必须存在已连接的 `ET` 引脚（接 `<IdentCon />`、`<NameCon />` 或 `<OpenCon />`）。

## 可复用 LAD XML 生成组件（`scripts/lad_builder.py`）

从双电机（`two-motor`）、储罐泵（`PLC_TankPump_V16`）与交通灯（`PLC_TrafficLight_DSH_V16`）提取的轻量纯标准库组件（**定位为常见 FB/OB 模式复用库，非通用 LAD 编译器**）：

- `Block(kind, name, number, interface, ob=False, culture="zh-CN")`：支持 `(section, members)` 列表或字典，`TON_TIME`/`CTU_INT` 等系统类型自动补 `Version="1.0"`；提供 `.network(title)`、`.rising_edge(signal, previous, pulse, ...)`、`.save(path)`。
- `Network`：提供 `.wire(...)`（自动维护单 `Powerrail`）、`.symbol(...)`、`.literal(...)`、`.part(...)`、`.contacts(...)`（支持 `"!Sig"` 取反）、`.branches(...)`（单支路或自动 `O` 并联）、`.rung(target, *branches)`、`.ton(instance, pt, in_branches, q_coil, et=None)`（**强制自动接线 `ET`，默认 `<OpenCon />`**）、`.ctu(instance, pv, cu_branches, r_branches, q_coil, cv=None)`、`.call(...)`。
- `instance_db_source(db_name, fb_name)`：生成标准非保持优化访问实例 DB `.db` 文本。
- `examples/two-motor/generate_lad.py` 已改用该模块重构并验证与基线 `FB_Sequence.xml`/`Main.xml` SHA-256 逐字节一致。

## 编译、诊断与安全恢复（无需重启 TIA）

1. 先保存或留可回退版本，再编译。`CompileAndDiagnosePlc(softwarePath)` 覆盖软件；硬件用原生 `ICompilable`。
2. `ImportBlock` / `source` 等通过 `plc_workbench.py` 执行的写操作失败后，脚本会自动尝试探测当前打开工程的 `IsModified`、已有块清单，并在安全前提下清理：
   - 若工程由本会话打开且 `IsModified == false`，自动 `CloseProject` + `Disconnect` 释放 Portal；
   - 若工程存在未保存更改（`IsModified == true`）或原会话因 `unknown outcome` 被宿主打断（如实测 `12-invalid-import\failure.json`），脚本会保留现场并写入 `projectState` 与 `recoveryGuidance`，**禁止通过杀进程/重启 TIA 解决**。
3. 标准安全恢复步骤（在同一个 TIA PID 上执行，每步使用新的 `--evidence` 目录）：
   - 运行 `plc_workbench.py status --project <ap16> --pid <pid> --device <dev> --evidence <new-dir>` 核对 `isOpenInPortal`、`isModified` 与实际块清单；
   - 若 `isModified == false`，运行 `plc_workbench.py close`；
   - 若 `isModified == true` 且不需要保留本次失败改动，运行 `plc_workbench.py close --discard --project <ap16> --pid <pid> --evidence <new-dir>` 安全丢弃未保存修改并关闭工程（实测 `14-close-discard` + `14b-status-recovered` 已在同一 PID `25040` 验证恢复至 `ProjectPath: null`）；
   - 若需继续修复，直接在同 PID 修正源文件后重跑 `import-xml`（必要时 `--overwrite`）并保存。
4. 验收还必须从**保存后重新打开**的工程通过 `readback` 读回 OB/FB/FC/DB 和变量，并对比关键调用连接（见 [verification](verification.md)）。
