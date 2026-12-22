[简体中文](verification.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Offline acceptance and manual PLCSIM handover

Compilation receipts, reopening and static checks establish E1–E3. Simulation requires actual online readings observed by the operator or a controlled desktop session in PLCSIM.

## Evidence levels

| Level | Meaning | Evidence |
| --- | --- | --- |
| E1 · Native execution | An MCP or Openness receipt with `executed=true` or a native build with zero errors | `plc_workbench.py` with `compile`, `hardware`, `source`, `import-xml`, `tags`, `watch-create`, `watch-import`, `force-import` or `tables-export` |
| E2 · Reopen | In a new session compare path, blocks, declared tags, watch tables and exported XML | `plc_workbench.py readback`, `inventory.json`, `exported/*.xml` and `tables-export` |
| E3 · Static | V16 XSD fragments, a single power rail, `TON.ET` wiring and offline model assertions without Siemens instruction execution | `validate_lad.py` and `static_scan.py` |
| E4 · Simulation | Manual download to standard PLCSIM, RUN, simulated inputs and observed values | `handover_pack.py verify` with operator records and screenshots |
| E5 · Untested | Only an assembly signature or tool contract is available | Collect execution evidence before reporting use |

Label each result with its evidence level and file. A static pass cannot establish a simulation pass.

## Seven deliverables

After `compile`, `hardware` and `readback`, describe the project's I/O, DBs and logic in a project-specific specification using `templates/handover-spec.example.json` as a reference.

~~~powershell
python -B D:\PLC\skills\tia-portal-v16\scripts\handover_pack.py generate --spec <spec.json> --output-dir <new-directory>
~~~

1. **Complete AP16 project** in `test_projects\<Name>\<Name>.ap16` with `IsSimulationDuringBlockCompilationEnabled = true` verified after reopening.
2. **Build and reopening report** in `compile-report.md` using state, error and warning counts, blocks and tables from `software-compile.json`, `native-hardware.log` and `inventory.json`.
3. **I/O and tag map** in `io-and-tag-map.md` and `io-and-tag-map.csv`.
4. **Watch, force and SIM tables** in `WatchTable_<name>.xml`, `ForceTable.xml` and `sim-table.csv`. V16 tests covered `watch-create`, `watch-import`, `force-import` and `tables-export` with the approved `runtime/PortalOffline.exe`. Manual creation remains available when approval is unavailable.
5. **Test cases** in `test-cases.md` and `test-cases.json` with preconditions, transitions, expected outputs, observation windows and pass criteria.
6. **Manual simulation guide** in `manual-simulation-guide.md`. Check the PLCSIM virtual interface, exclude physical adapters, follow the virtual download and RUN steps, and use the watch, force or SIM tables. End forcing before going offline and placing the simulated CPU in STOP.
7. **Result templates** in `simulation-record-template.md` and `simulation-record-template.json`. Compare the filled version with `handover_pack.py verify --cases test-cases.json --results <filled.json>`.

## Offline acceptance

1. Use a separate unprotected project path under `D:\PLC\test_projects\`. Confirm `IsModified=false`, device, software path and simulation setting after reopening (E2).
2. Verify all expected tag tables, OB, FB, FC and DB blocks, OB1 connections and exported XML semantics (E1–E3). Validate every generated LAD block including timer wiring and the single power rail.
3. Check software `State=Success` and `ErrorCount=0` and hardware `Errors=0`. Record retained warnings such as the default protection-level warning (E1).
4. Deliver all seven items. Import native watch and force tables when authorized. State which runs occurred. Mark `simulation=not-run` as pending manual PLCSIM verification.

## Optional Codex simulation adapter

- `scripts/plcsim_sky.mjs` and `scripts/plcsim_plan.py` support the historical Codex `node_repl` and `@oai/sky` path with `list_windows`, `get_window`, `get_window_state`, `click`, `type_text` and `press_key`.
- The general skill uses manual handover for clients without this adapter, including Antigravity, DeepSeek Harness and OpenCode. It requires no additional GUI backend or custom simulation MCP.
- The workstation had standard S7-PLCSIM V16. Stable v3.3.0 exposed no simulation tools. The rc.3 `ListPlcSimAdvancedInstances` call lacked `Siemens.Simatic.Simulation.Runtime.Api.x64.dll`. The test scope excludes the Advanced SDK.
