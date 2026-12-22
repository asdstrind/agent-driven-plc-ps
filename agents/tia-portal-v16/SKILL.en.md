[简体中文](SKILL.md) · **English**　 · 　[Commands](references/commands.en.md)

# TIA Portal V16

This is the English reading copy of the project skill. The client entry remains `SKILL.md`.

The default workflow develops PLC projects offline and hands them to an operator for S7-PLCSIM. The original workspace uses `D:\PLC` with a separate `test_projects\<project>\<project>.ap16` and an explicit Portal PID. Preserve accepted studies, licenses and existing client MCP settings. Core engineering and handover use client-independent scripts.

1. **Check the environment.** Run `doctor`, `catalog` and `processes` through `scripts/plc_workbench.py`. Verify Workbench v3.3.0 and 60 tools. If needed, open a dedicated, visible TIA V16 instance from the Start menu or desktop and record its PID. `create`, `tags`, `import-xml`, `source`, `compile`, `readback` and `status` use direct STDIO. Every run or retry needs a new `--evidence` directory.
2. **Use one Openness runtime.** Build `runtime/PortalOffline.exe` from `scripts/PortalOffline.cs` via `plc_workbench.py build-helper`. Use this binary for hardware configuration, hardware `ICompilable` builds, closing projects and working with watch and force tables. Historical binaries are evidence only. On first launch or after rebuilding, the operator reviews the visible Openness access prompt `0033:000666` and checks the executable path and hash. Local V16 tests covered `watch-create`, `watch-import`, `force-import` and `tables-export`. If access is unavailable, use the manual table instructions.
3. **Build and validate ladder logic.** Reuse the lightweight components in `scripts/lad_builder.py`. Wire `TON.ET`, including an explicit `<OpenCon />` for an unused output. Before import, run `scripts/validate_lad.py` for V16 XSD, one `Powerrail` and `TON.ET` connectivity. If `import-xml` or `source` fails, inspect `projectState` in `failure.json`. Use `status` and the appropriate close mode on the same PID. Save, close, then reopen with `readback` to inspect properties, blocks, tags and exported XML.
4. **Prepare seven handover items.** `scripts/handover_pack.py generate` and `templates/` provide the complete AP16 project, compile and reopen report, I/O map, watch/force/SIM tables, cases, manual guide and result template. The operator runs PLCSIM and sends back results for `handover_pack.py verify`.
5. **Keep simulation separate.** The default flow leaves PLCSIM, physical controllers, ALM and licenses alone. The optional `scripts/plcsim_sky.mjs` adapter uses Codex `node_repl` and `@oai/sky`. Other clients use manual handover.

- [Commands and troubleshooting](references/commands.en.md)
- [Environment and Openness access](references/environment.en.md)
- [60 stable tools](references/stable-mcp.en.md)
- [Offline engineering and LAD](references/engineering.en.md)
- [Verification and the seven deliverables](references/verification.en.md)
- [Client loading](references/dsh-loading.en.md)
- [Two-motor example](examples/two-motor/workflow.en.md)
- [Handover specification](templates/handover-spec.example.json) · [Manual guide](templates/manual-simulation-guide.en.md) · [Results template](templates/simulation-record-template.en.md)
