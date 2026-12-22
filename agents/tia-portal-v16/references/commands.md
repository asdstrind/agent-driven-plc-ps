**简体中文** · [English](commands.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 本机命令、通用参数与排障

在 PowerShell 中从 `D:\PLC` 运行。需要本机 Python 3.13+、.NET Framework x64 `csc.exe` 和已部署的 Workbench。所有 CLI 均通过 STDIO 直连本地服务，不依赖聊天记录或客户端内置 MCP 配置，也不依赖 Node / `@oai/sky`。脚本不会安装软件、修改许可证、启动虚拟 CPU 或连接真实 PLC。

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
$workbench = "$skill\scripts\plc_workbench.py"
$evidence = 'D:\PLC\docs\my-plc-run'
python -B $workbench doctor --evidence "$evidence\doctor"
python -B $workbench catalog --evidence "$evidence\catalog"
python -B $workbench processes --evidence "$evidence\processes"
Get-Content "$evidence\processes\result.json"
~~~

- `doctor` 检查 TIA、Openness、PLCSIM、Workbench、csc、Python、可选 Node、`officialNativeHelper`（正式 `runtime\PortalOffline.exe` 存在性、源码/构建元数据一致性、`--capabilities` 及只读 Openness 白名单匹配状态）、`Siemens TIA Openness` 令牌组和 `almservice` 状态（`4/RUNNING` 仅代表服务进程状态，不代表许可证可用性），并输出 `defaultMode: offline-engineering-and-manual-plcsim-handover`。
- `catalog` 应返回 `3.3.0.0` 和 60 项工具。
- `processes` 返回本机可见 V16 Portal 的 PID、项目路径和 OS 启动时间。若无空实例，请从 Windows 开始菜单或桌面快捷方式启动一份可见的空 TIA Portal V16，再查 PID（不要从无窗口后台任务拉起）。

## 统一正式运行时与 `--evidence` 约定

- **唯一正式 Openness 运行时**：`D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`（构建元数据 `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.build.json`）。所有原生命令默认调用该路径，不再临时编译进证据目录；位于 `D:\PLC\docs\` 下的历史 `.exe` 仅作为过往验收证据保留，不再作为默认运行时。仅在维护修改了 `scripts/PortalOffline.cs` 且准备重新在桌面授权时，才运行 `build-helper`。
- **`--evidence` 严格新建目录规则**：`--evidence` 必须指向 `D:\PLC` 下、`test_projects` 之外**尚不存在的全新目录**。每次执行或重试（即使上一步失败）都必须更换新目录名（例如 `09-watch-import-retry1`）；若目标目录或文件已存在，`plc_workbench.py` 会直接报错退出并列出已有条目，绝不覆盖历史证据。

## 通用离线开发命令（适用于任意 PLC 工程）

除 `doctor`、`build-helper`、`catalog`、`processes` 和 `candidate` 外，均须提供 `--project`（独立 `test_projects\<Name>\<Name>.ap16`）、`--pid` 和 `--evidence`。默认 `--device MotorPLC`，新工程请显式指定自己的设备名（例如 `--device TankPLC`），软件路径约定为 `devices/<device>/<device>`。原生命令支持 `--timeout <秒>`（默认 180 秒）。

| 命令 | 参数和作用 |
| --- | --- |
| `build-helper` | 编译 `scripts/PortalOffline.cs` 到 `runtime/PortalOffline.exe` 并校验 `--capabilities` 与写入 `runtime/PortalOffline.build.json`（重建后需在桌面重新批准一次 Openness）。 |
| `status` | `--device`。只读检查目标 `--pid` 是否打开目标工程、`IsModified` 与当前块列表，并给出 `ready` / `close-saved` / `inspect-then-close-discard-or-fix` 恢复建议。 |
| `create` | 计划 AP16 路径。预览并创建、保存、读回 `GetProject` 后关闭。 |
| `provision` | `--device`、`--catalog-id`。检查精确硬件订货号、插入 CPU、启用仿真编译并保存。 |
| `tags` | `--device`、`--table`、`--file <tags.csv>`。建表并导入 CSV（`name,dataType,address`），冲突则拒绝并保存。 |
| `import-xml` | `--device`、`--file <block.xml>`、`--group`、`--overwrite`。导入 V16 SimaticML 块并保存；失败时写入 `failure.json`（含 `projectState` 与恢复命令）。 |
| `source` | `--device`、`--file <.scl/.db/.udt/.awl>`。导入外部源、读回原生 `SourceName`、带计划哈希生成块并保存。 |
| `compile` | `--device`。调用 `CompileAndDiagnosePlc` 编译软件，确认 `ErrorCount == 0` 并保存。 |
| `hardware` | `--device`。调用原生 `ICompilable` 编译硬件，保留根状态与嵌套消息（0 错误时允许保护级别警告）。 |
| `readback` | `--device`。新会话重开已保存工程，采集树、块信息、标签声明、监视表清单并导出全部块 XML 到 `exported/`。 |
| `watch-create` | `--device`、`--table <name>`。通过 Openness 创建或确认监视表并保存。 |
| `watch-import` / `force-import` | `--device`、`--file <table.xml>`。通过 Openness 导入监视表或强制表 XML（`ImportOptions.Override`）并保存；Built-in 强制表名称通常为 `Force table`。 |
| `tables-export` | `--device`。通过 Openness 导出全部监视表与强制表 XML 到 `<evidence>\tables`。 |
| `close` | 显式关闭已在目标 PID 打开且已保存的工程；加 `--discard` 可安全关闭并丢弃未保存修改（`IsModified=True`），无需重启 TIA。 |
| `inspect` | 只读快照工程、块、标签表和项目树。 |
| `candidate` | `--query`。在独立 STDIO 启动 rc.3 候选版只读查询工具签名。 |

## LAD 组件、静态校验与标准化人工仿真交付命令

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
python -B "$skill\scripts\validate_lad.py" path\to\FB_Control.xml path\to\Main.xml
python -B "$skill\scripts\handover_pack.py" generate --spec path\to\handover-spec.json --output-dir "$evidence\handover"
# 人工填写 simulation-record-template.json 后交回核对：
python -B "$skill\scripts\handover_pack.py" verify --cases "$evidence\handover\test-cases.json" --results path\to\filled-results.json
~~~

- **可复用 LAD XML 组件**：新工程编写生成脚本时可从 `scripts/lad_builder.py` 导入 `Block`、`Network`（含 `rung`、`branches`、`ton`、`ctu`、`call`）、`Block.rising_edge` 与 `instance_db_source`（详见 [engineering](engineering.md)）。
- **`validate_lad.py` 静态校验**：校验 V16 `Interface/v4` 与 `FlgNet/v4` XSD、每段至多一个 `<Powerrail />`，以及每个 `TON` 的 `ET` 引脚必须接线（`<IdentCon />` 或 `<OpenCon />`）。
- `build-example` 为随附双电机参考示例的一键离线构建入口（绑定 `MotorPLC` / CPU 1214C V4.4）。

## 常见错误与排障

1. **沙箱 `processes` 为空或 `sc.exe` 返回 5**：受限沙箱/Low Integrity 无法枚举同桌面会话的 TIA 进程或查询服务。切换到当前交互用户的 Medium Integrity 非管理员会话运行命令；不要用管理员权限强行提权。
2. **新编译 `PortalOffline.exe` 超时且 `native-*.log` 为空**：TIA Portal 仅对首次出现或 `Path`+哈希变化的可执行文件弹出一次 `Openness 访问 (0033:000666)` 授权框（且需从开始菜单/桌面启动的可见 TIA 窗口）。先确认 `doctor` 输出中的 `officialNativeHelper.whitelist.status`，在用户于桌面点选「全部是」后再用新 `--evidence` 重试；未批准时可回退至最简人工建表。
3. **`import-xml` / `source` 失败后工程仍打开（`IsModified=True`）**：不要直接杀进程重启 TIA。先查看 `failure.json` 中的 `projectState` 和 `recoveryGuidance`，运行 `plc_workbench.py status` 确认状态；若未保存修改无需保留，执行 `plc_workbench.py close --discard --project ... --pid ... --evidence <新目录>` 即可安全退回到空 Portal 状态。
4. **LAD 导入 `ET`、文化或电源线错误**：`TON` 未接 `ET` 会报 `The connection with the name 'ET' is not connected`；工程语言为 `zh-CN` 时 `Culture` 必须为 `zh-CN`；每段只能有一个 `<Powerrail />`。导入前务必先运行 `scripts/validate_lad.py`。
5. **监视表导入报 `DisplayFormat cannot be set ... because the assigned block is inconsistent`**：DB 符号条目（无 `<Address>`）必须把 `<Name>` 放在 `<DisplayFormat>` 之前且省略空 `<Address>`；使用最新版 `handover_pack.py` 生成即可避免。
6. **普通 FB 实例 DB 报错**：V16 Openness 原生 `CreateInstanceDB` 仅支持 ProDiag；普通 FB 实例 DB 必须用外部 `.db` 源（可用 `lad_builder.instance_db_source` 生成）配合 `plc_workbench.py source` 生成。
7. **`unknown outcome` 或 `Disconnect`**：出现 `unknown outcome` 时禁止重放写操作，改用新会话 `status`/`inspect`/`readback` 核对现场；稳定版宿主在 `Disconnect` 后即退出，每个独立命令行阶段都应启动新会话。
8. **可选 Codex 仿真适配器**：`scripts/plcsim_sky.mjs` 与 `scripts/plcsim_plan.py` 仅作历史/Codex `@oai/sky` 可选路径保留；无 `node_repl` 的客户端无需调用。
