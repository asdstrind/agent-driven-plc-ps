[简体中文](dsh-loading.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Loading one skill across clients

The original workstation keeps one source at `D:\PLC\skills\tia-portal-v16`.
The project entry `D:\PLC\.agents\skills\tia-portal-v16` is a Windows junction to that directory. Start the workspace in `D:\PLC` and edit the shared source only.

## Four clients and their evidence

> A complete run covers project creation, compilation, reopening and handover generation. Discovery alone proves only that the client can locate the skill.

| Client | Project entry | Tool access | Observed result |
| --- | --- | --- | --- |
| **Codex** | Invoke `$tia-portal-v16` in the workspace. | Configured v3.3.0 MCP or direct `scripts/plc_workbench.py` STDIO. Optional `scripts/plcsim_sky.mjs` requires `node_repl` and `@oai/sky`. | **Complete run** on `PLC_Skill_Independent_20261124`, including discovery and readback hashes. |
| **Antigravity** | Open the workspace. If the built-in list omits the skill, read the shared `SKILL.md` and scripts directly. | Use `plc_workbench.py` and `handover_pack.py` in the terminal without global changes. | **Complete run** on `PLC_TankPump_V16` with all seven deliverables. Watch and force tables round-tripped, and recovery worked without restarting. Automatic discovery remained unconfirmed. |
| **OpenCode** | Select `tia-portal-v16` or `@tia-portal-v16`. | Direct STDIO CLI. | **Discovery only** via `opencode debug skill --pure` at the junction. Independent development remains untested. |
| **DeepSeek Harness** | Select `tia-portal-v16` from the project directory. | Direct STDIO CLI. | **Complete run** on `PLC_TrafficLight_DSH_V16`, including CPU, tags, FB/DB/OB1, software and hardware builds, reopening and all seven deliverables. The original report is `D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\REPORT.md`. |

## Shared setup

1. Edit only the source directory. The junction exposes the same `runtime\PortalOffline.exe` to all clients and avoids multiple path/hash approvals.
2. `plc_workbench.py`, `aew_rpc.py` and `stable_session.py` start the installed `TiaMcpServer.exe` as a STDIO subprocess. They leave other client configurations alone.
3. Check the junction and run the shared validation commands.

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
Get-Item 'D:\PLC\.agents\skills\tia-portal-v16' | Select-Object LinkType, Target
python -B "$skill\scripts\skill_selfcheck.py" --project D:\PLC
~~~

Refresh read-only discovery records without starting a model session.

~~~powershell
$codexCmd = (Get-Command codex -ErrorAction SilentlyContinue).Source
python -B "$skill\scripts\check_codex_discovery.py" $codexCmd --project D:\PLC
opencode debug skill --pure
~~~
