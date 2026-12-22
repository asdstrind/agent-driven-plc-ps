[中文首页](../README.md) · [English home](../README.en.md) · [工程版本 / Versions](../projects/README.md)

# 复验与构建 · Reproducing the checks

## 1　无需厂商软件 / Without vendor software

下载仓库并解压，或克隆私有仓库。在根目录运行以下命令。默认使用 Python 3.10+ 标准库。若只取了复验所需的记录和源码，可以加 `--logs-only` 跳过对两份现场文件的检查。

Download and extract the repository or clone it with access to the private project. Run from its root. Python 3.10+ and the standard library are sufficient. Use `--logs-only` to omit the field file checks.

```sh
python verify.py
```

| 检查 / Check | 预期结果 / Expected |
| --- | --- |
| TIA · [校验表](../projects/plc/extracted.sha256) | 89 个工程文件逐一匹配 / All 89 project files match |
| PS16 · [现场工程](../projects/ps/Warehouse40_PLC.psz) | SHA-256、316 个归档条目、CRC 通过 / Hash, 316 entries and CRC pass |
| [回环记录](../evidence/loopback/recording.zip) | 8,082 个采样、32 单、448 个步位 / 8,082 samples, 32 jobs and 448 step records |
| [5 张表](../evidence/loopback) | 重新生成的工单、步位、双带、事件、I/O 表相符 / Regenerated routes, positions, belts, events and I/O agree |
| [回环模型](../src/ps16/Warehouse40.psz) | 若文件存在，核对原测试记录中的哈希 / If present, matches the original run's model hash |

[verify.py](../verify.py) 在临时目录里调用当时的 [Check.py](../src/ps16/Check.py)，再独立检查每个库位都有一进一出及 0–13 的连续步号。保存到仓库的记录隐藏了工作目录、本机标识和证书指纹。未改动运动样本和事件。日志日期受当时工作站时钟影响，按帧和 PS 相对时间复核。查看 [summary.json](../evidence/loopback/summary.json) 可以直接核对 22 倍输入和事件数。

The wrapper invokes the original analyzer in a temporary directory, then checks coverage in both directions for each slot and the ordered steps 0–13. The recording masks workstation paths, host identity and certificate fingerprints. Motion samples and events are preserved. Some timestamps reflect a non-current workstation clock. Use frame order and elapsed PS time. The [summary](../evidence/loopback/summary.json) records the 22× test input and event counts.

**只看动画 / View the replay**　直接用浏览器打开下载的 [replay.html](../replay.html)。回放内嵌 `positions.csv` 和 `routes.csv` 的摘录，无外部请求。浏览器只切换、显示记录。页面中的 PLC 一栏为模拟值，PS 一栏为实测关节值，两者坐标系不同。Open the downloaded HTML locally. Its data are embedded extracts of the two tables. It has no network dependency. The simulated PLC and observed PS columns use different coordinate frames.

## 2　离线构建扩展 / Build the extension offline

Windows x64、PowerShell 7、.NET Framework C# 编译器及本机已授权安装的 PS16 SDK。脚本按原工作站位置寻找 `C:\Program Files\Tecnomatix_16.0\eMPower`。在 `src/ps16` 下运行，输出目录须尚不存在。

Use Windows x64, PowerShell 7, the .NET Framework compiler and a licensed local PS16 SDK. The script expects the installation path above. Run from `src/ps16` with a new output folder.

```powershell
.\Build-Stage40.ps1 -Destination .\build-review
```

脚本编译 7 个 C# 文件并执行 [TransferTest.cs](../src/ps16/tests/TransferTest.cs) 和 [fixture.tsv](../src/ps16/tests/fixture.tsv)。测试覆盖 12 个负例、过期帧、冲突方向、反转、带载中止与换单。它不启动 PS 或连接 PLC。不同构建的 DLL 标识可能变化，不能强求新 DLL 哈希与历史记录相同。

This compiles the seven source files and runs the geometry fixture. It covers 12 negative picks, stale frames, conflicting directions, reversal, loaded aborts and changed orders. It neither opens PS nor connects to a PLC. Rebuilt DLL identities can differ from the original run.

## 3　PS16 原生回环的环境 / Native PS16 loopback environment

此节记录原生演示的复现条件，离线验收不需要执行它。原工作站的回环记录已经复算。此次整理未重新启动完整 PS 会话，也未重新联机现场设备。

This section documents the original simulation environment. It is optional for trace verification. We recomputed the captured results and rebuilt the extension during packaging. We did not repeat the complete native PS run or operate the physical system.

| 文件 / File | 作用与前提 / Purpose |
| --- | --- |
| [Warehouse40.psz](../src/ps16/Warehouse40.psz) | 本机测试场景，与现场版分开 / Local study, distinct from the field file |
| [PS16-Loopback-Connection.xlsx](../src/ps16/lab/PS16-Loopback-Connection.xlsx) | PS16 的 `WarehouseStage191UacLab` 回环配置，只有 `127.0.0.1:4842` / Loopback-only configuration |
| [protocol.py](../src/ps16/lab/protocol.py) · [demo.py](../src/ps16/lab/demo.py) · [server.py](../src/ps16/lab/server.py) | 生成 22 个模拟输入，另 4 个量由外部 PS 客户端回写 / Generate 22 values, receive four actual PS diagnostics |
| [Prepare.ps1](../src/ps16/Prepare.ps1) | 将已安装的运行环境复制到本地工作目录，加载 `src/Warehouse40.dll`，需要额外磁盘空间 / Creates a private working copy of the licensed runtime and loads the locally built extension |
| [Start.ps1](../src/ps16/Start.ps1) · [Native.ps1](../src/ps16/Native.ps1) | 启动器核对模型与回环地址，临时调整当前用户的 PS 仿真选项，并在结束时尝试恢复 / Checks the study and endpoint, temporarily adjusts per-user PS simulation settings and attempts restoration on exit |

在独立仿真工作区，先完成上节构建，把输出的 `Warehouse40.dll` 放到 `src/ps16/src/`。原启动器检查 CPython 3.13 x64。用独立环境将 [依赖](../src/ps16/lab/requirements.txt) 装到 `src/ps16/lab/deps`。实际使用的 [FreeOpcUa asyncua 1.1.8](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) 在空闲会话清理时增加了当前任务检查，防止 watchdog 等待自身。[本地差异](../src/ps16/lab/asyncua-1.1.8.patch) 以 `lab/deps` 为基准，不分发依赖包本体。通过 PS16 导入上表的本机回环配置，关闭其他 PS 会话，再核对 `Start.ps1` 的只允许本机连接条件。原批次使用 `-Mode all -Factor 22`。该倍率只针对本机模拟输入。

For a dedicated simulation workspace, place the rebuilt `Warehouse40.dll` in `src/ps16/src/`. The original launcher checks for CPython 3.13 x64. Install the listed dependencies into `src/ps16/lab/deps` in an isolated environment. The recorded setup patched the session watchdog in FreeOpcUa asyncua 1.1.8 to avoid awaiting its own task. Apply the linked diff relative to `lab/deps`. No third-party runtime is vendored. Import the loopback configuration in PS16, close other sessions and review the local endpoint guard. The recorded batch used `-Mode all -Factor 22` for the simulated input only.

## 4　独立检查 PS16 MCP 补丁 / Check the PS16 MCP patch

[仓储运行扩展](../src/ps16/src) 与 [MCP 适配补丁](../agents/ps16/ps16-mcp-compat.patch) 用途不同。后者面向 Agent 开发工具。下面的 Git Bash 命令在新目录取上游基点，仅检查补丁能否应用。

The warehouse runtime and the MCP development bridge are separate components. In Git Bash, from the project root, use a new directory for the upstream source. The last command checks applicability without changing the source.

```sh
git clone https://github.com/ShuiYinMaster/PDPS_TxTools.git ../PDPS_TxTools-review
git -C ../PDPS_TxTools-review switch --detach 8952c5dd9facf4dd538bcd610a0ef7f2c01b596a
git -C ../PDPS_TxTools-review apply --check - < agents/ps16/ps16-mcp-compat.patch
```

若需应用，在上游检出目录内对补丁的绝对路径运行 `git apply`。将 [适配说明](../agents/ps16/compat-README.md) 中的工作站路径与本机配置一一核对。用 [工具目录](../agents/ps16/compat-TOOLS.zh-CN.md) 区分只读与编辑配置，另见 [虚拟 I/O 限制](../agents/ps16/compat-VirtualIO-PS16.md)。

To apply, run `git apply` with the patch's absolute path from the upstream checkout. Check workspace paths in the [compatibility guide](../agents/ps16/compat-README.md). The [tool list](../agents/ps16/compat-TOOLS.zh-CN.md) and [virtual I/O notes](../agents/ps16/compat-VirtualIO-PS16.md) identify profile and persistence limits.

## 5　PLC 工程审阅 / PLC project review

[项目级 Skill](../agents/tia-portal-v16/SKILL.md) 和 [原生辅助程序](../agents/openness) 保留 V16 工作站的文件布局约定。检查 `D:\PLC`、Workbench v3.3.0 路径与 TIA 实例标识后，在工作副本中核对对象。原生项目、PLCSIM 界面验证、PS 回环和现场操作是独立的证据范围。这里没有给出面向现场设备的自动部署步骤。

The [project skill](../agents/tia-portal-v16/SKILL.md) and [native helpers](../agents/openness) retain V16 workstation conventions. Review local paths, the v3.3.0 Workbench location and TIA instance identity before inspecting a working copy. Native compilation, PLCSIM operation, PS loopback and field commissioning establish different things. This guide covers review and simulation only.
