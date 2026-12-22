**简体中文** · [English](workflow.en.md)　 · 　[TIA V16 Skill](../../SKILL.md)

# 双电机顺控示例

本示例与 `D:\PLC\test_projects\PLC_Functional_Test_V16\PLC_Functional_Test_V16.ap16` 的实际验证一致。主块 Main (OB1) 每扫描先调用 LAD FB_Sequence (FB110)，实例为 DB_Sequence，再调用 SCL FC_Diagnostics；诊断写全局 DB_Diagnostics；`Functional_IO` 表映射 8 个输入和 2 个输出。

| 文件 | 说明 |
| --- | --- |
| `FB_Sequence.xml` | 实际导入成功的 V16 LAD 块 XML，SHA-256 `74BA6368AF221116A79A8FC72982B74BBC33024C19D8BF4FD19661425434BF78` |
| `Main.xml` | 实际导入成功的 V16 OB1 XML，SHA-256 `9CA3B340A1A68A9F07839A3A138FEE8F3C3B82E38180B4E9D0B90379DEAEFDF4` |
| `generate_lad.py` | 标准库，按 V16 命名空间生成两个 XML。指定新输出目录，可选延时秒数和批量 |
| `InstanceData.db` | 含 NON_RETAIN 声明的普通 FB 实例源，生成 `DB_Sequence`。原生 CTU 成员导出为 Retain，CPU 模式/掉电行为待测 |
| `DiagnosticData.db` / `Diagnostics.scl` | 全局诊断 DB（`DB_Diagnostics`）和发布逻辑（`FC_Diagnostics`，FC1，SCL） |
| `tags.csv` | `Functional_IO` 的精确地址 |
| `static_scan.py` | 从 LAD XML 连线做离线扫描断言，不执行 Siemens 指令 |
| `apply_example.py` | 分阶段调用稳定版 MCP；见脚本头 usage |
| `verify_export.py` | 核对重开工程的块、变量、调用接线、计时计数及 SCL 状态，输出 JSON |

两个 XML 的哈希与导入证据逐字一致：`D:\PLC\docs\plc-functional-v16-evidence\fb-rail.log`、`main.log`。

## 复现步骤

从空的专用 TIA 实例起步，优先使用 [完整 build-example 命令与回执](../../references/commands.md)。需要续跑某一步时使用下面的分阶段路径。

1. **准备工程**：在专用 Portal 中用稳定版 `CreateProject`（预览后执行）创建并保存 AP16，再 `CloseProject`。目标路径限 `D:\PLC\test_projects\`，不要复用验收工程。实测回执：`D:\PLC\docs\plc-functional-v16-evidence\mcp-create.json`。
2. **插入 CPU**：编译 `scripts/PortalOffline.cs` 后以 provision 模式按已核对订货号插入设备。示例（`$project` 为新 AP16 完整路径，`$portalPid` 为专用 TIA 进程实际 PID，`$evidence` 为本阶段证据目录）：

   ```powershell
   $skill = 'D:\PLC\skills\tia-portal-v16'
   $api = 'D:\PLC\Automation\Portal V16\PublicAPI\V16'
   $evidence = 'D:\PLC\docs\plc-functional-v16-evidence'
   $exe = "$evidence\native\PortalOffline.exe"
   & 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /platform:x64 "/out:$exe" "/reference:$api\Siemens.Engineering.dll" "$skill\scripts\PortalOffline.cs"
   & $exe provision $project $portalPid MotorPLC 'OrderNumber:6ES7 214-1AG40-0XB0/V4.4'
   ```

   本机已实测同一命令插入 CPU 1214C DC/DC/DC V4.4 并启用仿真编译（证据 `native\provision.log`）。
3. **加载程序**：一个可行的依赖顺序是 tags → data → fb → instance → diag → main → compile；本次实录略有交错（先试 fb、再 tags/data，修好 XML 后重新导入）。中途失败先跑 `inspect` 读回，按已存在对象从失败阶段恢复，不要整工程重来。

   ```powershell
   # 沿用上一步的 $skill/$exe/$project/$portalPid/$evidence
   foreach ($phase in 'tags', 'data', 'fb', 'instance', 'diag', 'main', 'compile') {
       python "$skill\examples\two-motor\apply_example.py" $phase $project $portalPid "$evidence\stable-$phase"
       if ($LASTEXITCODE -ne 0) { throw "$phase failed. Check the MCP transcript." }
   }
   & $exe hardware $project $portalPid MotorPLC
   ```

   实测阶段证据：`tags.log`、`data.log`、`fb.log`（文化失败）→`fb-zh.log`（电源线失败）→`fb-rail.log`（成功）、`instance.log`、`diag.log`、`main.log`、`compile.log`。硬件编译实测 `Warning; Errors=0; Warnings=1`（唯一警告是未配置保护级别，证据 `native\hardware.log`）。
4. **重开读回**：保存后关闭本次打开的测试项目，用 `readback` 阶段重开并读回块、变量和调用，再导出五个块的原生 XML 到新证据目录。实测：`reopen.log`、`stable-reopen\inventory.json`、`stable-reopen\exported\*.xml`。
5. **静态检查**：

   ```powershell
   python "$skill\scripts\validate_lad.py" "$skill\examples\two-motor\FB_Sequence.xml" "$skill\examples\two-motor\Main.xml"
   python "$skill\examples\two-motor\static_scan.py"
   ```

   实测输出见 `lad-xsd.log`（FB 1+11 段、Main 1+2 段通过）和 `static-scan.log`（4 组 PASS，最后一行为 “Offline graph model only...”，不能当仿真结果）。
6. **普通版仿真**：按 仿真指南（本机记录 `D:/PLC/docs/PLC_Functional_Test_V16_仿真指南.md`） 和 [verification](../../references/verification.md) 执行启动仿真、下载、RUN、强制输入和 DB 监视。运行时证据见下节。

## 运行期测试记录

截图不复制进技能目录，统一引用 `D:\PLC\docs\plc-functional-v16-evidence\` 中的原始文件：

- 下载与 RUN：`virtual-download-result.jpg`（“下载到设备已顺利完成”，0 错误/0 警告）、`virtual-cpu-run.jpg`（PLCSIM `MotorPLC [CPU 1214C DC/DC/DC]` RUN，IP 192.168.0.1）。
- 在线确认与初始状态：`virtual-t01-idle.jpg`（TIA 状态栏“已通过地址 IP=192.168.0.1 连接到 MotorPLC”，DB_Diagnostics 监视值 StateCode=0、Count=0）。
- 用例截图（实际存在）：`virtual-t02-start-input.jpg`（强制表 `%IB0:P` = `16#01`）、`virtual-t02-latched.jpg`（StateCode=10、Running=TRUE）、`virtual-t03-03s.jpg`、`virtual-t04-feedback-lost.jpg`、`virtual-t09-held-high.jpg`、`virtual-t10-count-4.jpg`、`virtual-t10-count-5.jpg`、`virtual-t11-blocked-input.jpg`、`virtual-t11-blocked.jpg`、`virtual-t11-reset.jpg`。
- T05、T06、T07、T08、T12、T13 仍待实际仿真。批满复位后重启属于 T11，不能代替停止后的 T06。
- ALM 崩溃后服务已运行，但精确复测 TIA 集成启动仍报缺少 STEP 7 V16 许可证。见 [环境排查](../../references/environment.md) 和 功能验收（本机记录 `D:/PLC/docs/PLC_Functional_Test_V16_测试报告.md`）。

## 复现注意

- `generate_lad.py` 重新生成后应与上表哈希一致；若不一致，先 diff XML 再用 `validate_lad.py` 和 `ImportBlock` 验证，不要直接覆盖已有证据。
- `apply_example.py`、`PortalOffline.cs` 只操作独立测试 AP16 和已存在的 TIA 进程；不启动 TIA/PLCSIM，不连接真实 PLC。
- 只有通过编译、重开读回、虚拟下载/RUN 和在线变量观测的用例才算通过；离线模型 PASS 只是结构检查。
