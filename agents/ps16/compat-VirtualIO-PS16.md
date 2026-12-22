**简体中文** · [English](compat-VirtualIO-PS16.en.md)　 · 　[PS16 适配](compat-README.md) · [首页](../../README.md) · [MCP 与 Skill](../../docs/credits.zh.md)

# PS 16.0 虚拟 I/O 和 PLC

## 本机 MCP 工具

| 工具 | 输入和行为 |
| --- | --- |
| `plc_list_signals` | 可选 `name_filter`、`offset` 和 `limit`。返回当前 PLC 程序、Line Simulation 导入模式、数据类型、IEC 地址文本、原生字节和位、`address_state`、映射状态和信号 ID。`blocks_local_execution` 表示当前信号是否阻止本机仿真操作 |
| `plc_read_signal` | `signal_id`。仅从独立内部仿真模型读取原生 `TxPlcValue` |
| `plc_inspect_device` | `object_id`。查询资源 PLC 层面、Logic Behavior、引脚、参数、动作和已连接信号 |
| `plc_list_modules` | 空对象。读取原生 CEE 模块、条目及直接赋值的目标信号 ID |
| `plc_create_signal` | `name`、`signal_type`、`data_type` 和可选 `comment`。允许 `input`、`output`、`display` 及 `Bool`、`Byte`、`Word`、`DWord`、`Int`、`DInt`、`Real`、`LReal`。`input` 指从仿真设备送入 PLC，`output` 指从 PLC 发往仿真设备 |
| `plc_write_signal` | `signal_id`、`value`。写入本机原生信号，返回读回值和 `applied`。信号类型决定布尔值、整数和实数的参数格式 |
| `plc_delete_signal` | `signal_id`。删除未接引脚、无外部映射的普通信号。含 CEE 模块的工程需要先核查其表达式依赖 |
| `plc_create_device_logic` | `object_id`。创建资源本身的原生 Logic Behavior；支持能力由对象类型和 PS SDK 决定 |
| `plc_create_logic_pin` | `object_id`、`name` 和 `pin_type`。创建 `entry` 时指定 `data_type`。创建 `exit` 时指定 `source_pin` 和可选 `operator`，用 SDK 表达式执行 `copy` 或 BOOL `not` |
| `plc_map_signal` | `object_id`、`pin_type`、`pin_name`、`signal_id`、`connect`。按数据类型校验并核对调用后的连接状态 |
| `plc_create_module` | `name`。在本机 PLC 程序中创建原生 CEE 模块 |
| `plc_add_module_rule` | `module_id`、`source_signal_id`、`target_signal_id` 和可选 `operator`。追加 `copy` 或 BOOL `not` 直接赋值 |
| `plc_virtual_device_cycle` | `object_id`、`command_signal_id`、`feedback_signal_id`。MCP 执行一次本地扫描，读取 BOOL 输出命令，通过 SDK 写入并确认模型对象可见性，再将实际状态写入 BOOL 输入反馈 |

工具使用 `TxDocument.PlcProgramRootOrNull` 和 `TxPlcProgramRoot.CurrentPlcProgramOrNull` 访问已有的程序。安装的 16.0 SDK XML 未列出独立创建 PLC 程序根或当前 PLC 程序的公有入口。介质样例 `Ex8_solved.psz` 和 `TSB_LandingGear_Demo.psz` 的 PS 状态文件均包含 PLC 程序。工程载入后的可用性由 `plc_list_signals` 确认。

## 复验步骤

在允许写入的独立工程中，用以下参数创建两个本机信号。记下返回的 ID。

```json
{"name":"MCP_Command","signal_type":"output","data_type":"Bool"}
{"name":"MCP_Feedback","signal_type":"input","data_type":"Bool"}
```

1. 用 `plc_write_signal` 向命令信号写入 `true`，核对 `applied` 和 `value`。
2. 调用 `plc_virtual_device_cycle`，目标使用可独立显示或隐藏的测试对象，核对 `actual_visibility` 为 `All` 且 `feedback` 为 `true`。
3. 再次调用 `plc_read_signal` 独立核对反馈值。将命令改为 `false` 并重复本步骤，核对 `actual_visibility` 为 `None` 且 `feedback` 为 `false`。
4. 另建 `Real` 或 `LReal` 测试信号，检查小数写入和读取。向 BOOL 提交 `1` 或向 `Byte` 提交 `256`，核对参数拒绝。
5. 在支持 Logic Behavior 的测试资源上建立 BOOL 入口及原生 `copy` 出口，接入一对地址为空的内部信号，再用 `plc_inspect_device` 确认连线。写入连接前，检查目标资源及其上层资源使用的库原型位于本次独立工程目录。原生 CEE 逻辑配置的保存和重开应按连接 ID 和名称复核。运行值应单独检查，其生命周期由 SDK 控制。

`plc_virtual_device_cycle` 的 `engine` 返回 `mcp_local_cycle`。该工具由 MCP 驱动单步反馈，原生 CEE 模块运行、PLCSIM、SIMIT 和 OPC 的执行需要各自的运行证据。当前模块仅完成了本机 16.0 SDK 编译验证，实机结果以综合验收报告为准。

## 外部连接依据和边界

- 本机 `Tecnomatix.Engineering.xml` 公开 `ITxPlcSignal.OpcConnection` 和 `ExternalConnection` 映射元数据。前者在本机程序集已标记为弃用，工程仍可能存有旧映射。两者在只读结果中仅显示有无映射。地址检查使用 `TxPlcSignalAddress.GetAddress` 的原生字节和位。字节与位均为 `-1` 且 IEC 文本为空或仅有 `I`、`Q` 方向前缀时，状态为 `unset`。有效非负字节视为 `assigned`，其余已取得的组合标记为 `unknown`。已分配地址、地址不明及任一外部映射均阻止内部值读写和本地仿真写入。运行前还检查 Line Simulation 模式。
- PS 16.0 发行说明记录了与 SIMIT 10.2 的外部连接。安装目录含 `Plc\ProcessSimulateCoupling\README.txt`、`Siemens.PS.StreamCouplingCalls.dll`、`Siemens.Simit.CS.CSAPI.dll` 及 OPC UA 组件。README 描述 SIMIT 项目侧如何安装外部耦合。SDK XML 中的 `TxSIMITControlSystemGate` 位于 `PrivateImplementationDetails`，适配使用公开 SDK。 [Tecnomatix 16 发行说明](https://community.sw.siemens.com/s/article/Tecnomatix-16-What-is-new)
- 本机可见 SIMATIC S7-PLCSIM V5.4 SP8 的安装记录和目录。Process Simulate Commissioning 文档中的软件在环示例使用 **S7-PLCSIM Advanced**。Advanced 运行时、独立控制器项目、通信授权与仅回环的端点均未验收。当前 MCP 接口没有连接地址、提供程序启动、工业通信及下载入口。 [Siemens 虚拟调试说明](https://blogs.sw.siemens.com/partners/optimizing-complex-production-lines-before-they-are-built/)
