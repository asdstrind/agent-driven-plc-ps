[简体中文](reproduce.md) · **English**　 · 　[Home](../README.en.md) · [Development](development.en.md) · [MCP & skills](credits.en.md) · [Gallery](gallery.en.md) · [Projects](../projects/README.en.md) · [Licensing](../LICENSING.en.md)

# Reproducing the checks

## 1 · Without vendor software

Download and extract the repository or clone it with access to the private project. Run from its root. Python 3.10+ and the standard library are sufficient. Use `--logs-only` to omit the field file checks.

```sh
python verify.py
```

| Check | Expected result |
| --- | --- |
| TIA · [Checksums](../projects/plc/extracted.sha256) | All 89 project files match |
| PS16 · [Field project](../projects/ps/Warehouse40_PLC.psz) | Hash, 316 entries and CRC pass |
| [Loopback recording](../evidence/loopback/recording.zip) | 8,082 samples, 32 jobs and 448 step records |
| [Five tables](../evidence/loopback) | Regenerated routes, positions, belts, events and I/O agree |
| [Local study](../src/ps16/Warehouse40.psz) | If present, matches the original run's model hash |

[verify.py](../verify.py) invokes the [original analyzer](../src/ps16/Check.py) in a temporary directory, then checks coverage in both directions for each slot and the ordered steps 0–13. The recording masks workstation paths, host identity and certificate fingerprints. Motion samples and events are preserved. Some timestamps reflect a non-current workstation clock. Use frame order and elapsed PS time. The [summary](../evidence/loopback/summary.json) records the 22× test input and event counts.

**View the replay** · Open the downloaded [replay.html](../replay.html#en) locally. It reads embedded extracts from `positions.csv` and `routes.csv` without making network requests. The simulated PLC and observed PS columns use different coordinate frames.

### Rebuild the two S02 clips

On Windows, use a .NET Framework 4.x compiler, Microsoft YaHei UI, Consolas and FFmpeg with libx264 on PATH. From the repository root, compile [OrderFilm.cs](../development/stage40/OrderFilm.cs) and choose a new output directory. The renderer reads six PS captures and `20-all/ps.tsv`. It holds the most recent sample on a 20 fps clock, plots the world coordinates of `YL_2` and shows PS joint values in millimetres. The right-hand icon has a fixed screen size. No collision calculation or PS session runs during rendering.

```powershell
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /out:OrderFilm.exe development\stage40\OrderFilm.cs
.\OrderFilm.exe .\s02-review
```

## 2 · Build the extension offline

Use Windows x64, PowerShell 7, the .NET Framework compiler and a licensed local PS16 SDK. The script expects the original installation path `C:\Program Files\Tecnomatix_16.0\eMPower`. Run from `src/ps16` with a new output folder.

```powershell
.\Build-Stage40.ps1 -Destination .\build-review
```

This compiles the seven source files and runs [TransferTest.cs](../src/ps16/tests/TransferTest.cs) against [fixture.tsv](../src/ps16/tests/fixture.tsv). It covers 12 negative picks, stale frames, conflicting directions, reversal, loaded aborts and changed orders. It neither opens PS nor connects to a PLC. Rebuilt DLL identities can differ from the original run.

## 3 · Native PS16 loopback environment

This section documents the original simulation environment. It is optional for trace verification. We recomputed the captured results and rebuilt the extension during packaging. We did not repeat the complete native PS run or operate the physical system.

| File | Purpose and requirements |
| --- | --- |
| [Warehouse40.psz](../src/ps16/Warehouse40.psz) | Local study, distinct from the field file |
| [PS16-Loopback-Connection.xlsx](../src/ps16/lab/PS16-Loopback-Connection.xlsx) | Local `WarehouseStage191UacLab` configuration for `127.0.0.1:4842` only |
| [protocol.py](../src/ps16/lab/protocol.py) · [demo.py](../src/ps16/lab/demo.py) · [server.py](../src/ps16/lab/server.py) | Generate 22 values, receive four actual PS diagnostics |
| [Prepare.ps1](../src/ps16/Prepare.ps1) | Creates a private working copy of the licensed runtime and loads the locally built extension from `src/Warehouse40.dll`. Allow space for a separate copy |
| [Start.ps1](../src/ps16/Start.ps1) · [Native.ps1](../src/ps16/Native.ps1) | Checks the study and endpoint, temporarily adjusts per-user PS simulation settings and attempts restoration on exit |

For a dedicated simulation workspace, place the rebuilt `Warehouse40.dll` in `src/ps16/src/`. The original launcher checks for CPython 3.13 x64. Install the [listed dependencies](../src/ps16/lab/requirements.txt) into `src/ps16/lab/deps` in an isolated environment. The recorded setup patched the session watchdog in [FreeOpcUa asyncua 1.1.8](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) to avoid awaiting its own task. Apply the [linked diff](../src/ps16/lab/asyncua-1.1.8.patch) relative to `lab/deps`. No third-party runtime is vendored. Import the loopback configuration in PS16, close other sessions and review the local endpoint guard. The recorded batch used `-Mode all -Factor 22` for the simulated input only.

## 4 · Check the PS16 MCP patch

The [warehouse runtime](../src/ps16/src) and the [MCP development bridge](../agents/ps16/ps16-mcp-compat.patch) are separate components. In Git Bash, from the project root, use a new directory for the upstream source. The last command checks applicability without changing the source.

```sh
git clone https://github.com/ShuiYinMaster/PDPS_TxTools.git ../PDPS_TxTools-review
git -C ../PDPS_TxTools-review switch --detach 8952c5dd9facf4dd538bcd610a0ef7f2c01b596a
git -C ../PDPS_TxTools-review apply --check - < agents/ps16/ps16-mcp-compat.patch
```

To apply, run `git apply` with the patch's absolute path from the upstream checkout. Check workspace paths in the [compatibility guide](../agents/ps16/compat-README.en.md). The [tool list](../agents/ps16/compat-TOOLS.en.md) and [virtual I/O notes](../agents/ps16/compat-VirtualIO-PS16.en.md) identify profile and persistence limits.

## 5 · PLC project review

The [project skill](../agents/tia-portal-v16/SKILL.en.md) and [native helpers](../agents/openness) retain V16 workstation conventions. Review `D:\PLC` and other local paths, the v3.3.0 Workbench location and TIA instance identity before inspecting a working copy. Native compilation, PLCSIM operation, PS loopback and field commissioning establish different things. This guide covers review and simulation only.
