[简体中文](commands.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Commands, common arguments and troubleshooting

The original PowerShell workspace was `D:\PLC` with Python 3.13+, x64 .NET Framework `csc.exe` and Workbench installed. These CLI commands use local STDIO without client configuration, Node or `@oai/sky`. They do not install software, alter licenses, start a virtual CPU or connect to physical controllers.

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
$workbench = "$skill\scripts\plc_workbench.py"
$evidence = 'D:\PLC\docs\my-plc-run'
python -B $workbench doctor --evidence "$evidence\doctor"
python -B $workbench catalog --evidence "$evidence\catalog"
python -B $workbench processes --evidence "$evidence\processes"
Get-Content "$evidence\processes\result.json"
~~~

- `doctor` checks TIA, Openness, PLCSIM, Workbench, the compiler, Python and optional Node. `officialNativeHelper` reports runtime presence, source and build consistency, `--capabilities` and read-only allowlist status. It checks the `Siemens TIA Openness` token group and `almservice`. `4/RUNNING` identifies a running service only. Default mode is `offline-engineering-and-manual-plcsim-handover`.
- `catalog` should return `3.3.0.0` and 60 tools.
- `processes` reports visible V16 Portal PIDs, projects and OS start times. If necessary, open a dedicated visible TIA V16 instance from the desktop or Start menu and check the PID again.

## Runtime and evidence

- Use `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe` and its `PortalOffline.build.json`. Binaries in `D:\PLC\docs` are historical evidence. Use `build-helper` when the source changes and the operator can review the new executable on the desktop.
- Each `--evidence` path must be new, under `D:\PLC` and outside `test_projects`. A retry needs another fresh name such as `09-watch-import-retry1`. The CLI refuses existing targets and reports the directory contents.

## Offline CLI

Except for `doctor`, `build-helper`, `catalog`, `processes` and `candidate`, supply `--project` as an independent `test_projects\<Name>\<Name>.ap16`, `--pid` and `--evidence`. Replace the `MotorPLC` default with the actual device, for example `--device TankPLC`. The software path follows `devices/<device>/<device>`. Native commands accept `--timeout` in seconds, default 180.

| Command | Inputs and result |
| --- | --- |
| `build-helper` | Build `scripts/PortalOffline.cs` into `runtime/PortalOffline.exe`, check `--capabilities` and write build metadata. The rebuilt file needs a new Openness review. |
| `status` | Check `--device` in the target PID without edits. Report project, `IsModified`, blocks and a recovery recommendation. |
| `create` | Preview a new AP16 path, create and save, check `GetProject`, then close. |
| `provision` | Check `--catalog-id`, insert `--device`, enable simulation compilation and save. |
| `tags` | Create `--table` for `--device` from `--file <tags.csv>` with `name,dataType,address`. Reject conflicts. |
| `import-xml` | Import SimaticML using `--device`, `--file <block.xml>`, `--group` and `--overwrite`. Save or write `failure.json` with state and recovery details. |
| `source` | Import an external `--file <.scl/.db/.udt/.awl>` for `--device`. Read `SourceName`, generate with the plan hash and save. |
| `compile` | Run `CompileAndDiagnosePlc` for `--device`, verify `ErrorCount == 0` and save. |
| `hardware` | Run native `ICompilable` for `--device`. Keep root status and nested messages. Document protection warnings. |
| `readback` | Reopen `--device` in a fresh session. Read tree, blocks, tags and watch tables and export XML into `exported/`. |
| `watch-create` | Create or confirm `--table <name>` on `--device` via Openness and save. |
| `watch-import` / `force-import` | Import `--file <table.xml>` for `--device` with `ImportOptions.Override` and save. The built-in force table usually has the name `Force table`. |
| `tables-export` | Export all watch and force tables on `--device` to `<evidence>\tables`. |
| `close` | Close a saved project in the selected PID. `--discard` explicitly drops unsaved changes. |
| `inspect` | Read a snapshot of the project, blocks, tag tables and tree. |
| `candidate` | Read rc.3 candidate signatures via `--query` using a separate STDIO host. |

## Ladder validation and handover

~~~powershell
$skill = 'D:\PLC\skills\tia-portal-v16'
python -B "$skill\scripts\validate_lad.py" path\to\FB_Control.xml path\to\Main.xml
python -B "$skill\scripts\handover_pack.py" generate --spec path\to\handover-spec.json --output-dir "$evidence\handover"
# After the operator completes simulation-record-template.json, compare the results.
python -B "$skill\scripts\handover_pack.py" verify --cases "$evidence\handover\test-cases.json" --results path\to\filled-results.json
~~~

- Reuse `Block`, `Network`, `rung`, `branches`, `ton`, `ctu`, `call`, `Block.rising_edge` and `instance_db_source` from `scripts/lad_builder.py`. See [engineering](engineering.en.md).
- `validate_lad.py` checks V16 `Interface/v4` and `FlgNet/v4` schemas, one `<Powerrail />` per network and every `TON.ET` connection via `<IdentCon />` or `<OpenCon />`.
- `build-example` builds the supplied two-motor example for MotorPLC and CPU 1214C V4.4.

## Troubleshooting

1. **Empty process list or service error 5.** A restricted session can lack visibility into TIA and services. Use the interactive user's ordinary non-administrator session.
2. **New helper times out with an empty native log.** Check `officialNativeHelper.whitelist.status` and the visible Openness access prompt `0033:000666` for the changed path or hash. The operator must review it before a retry with fresh evidence. Manual table creation remains available.
3. **An import fails with `IsModified=True`.** Inspect `projectState` and `recoveryGuidance` in `failure.json`, then run `status` on the same PID. Only when unsaved edits can be discarded, `plc_workbench.py close --discard --project ... --pid ... --evidence <new>` returns to an empty Portal instance.
4. **LAD import error.** Connect `TON.ET`, match `Culture` to the project language such as `zh-CN`, and keep a single power rail. Run `validate_lad.py` before import.
5. **Inconsistent block or DisplayFormat error.** For symbolic DB entries, put `<Name>` before `<DisplayFormat>` and omit empty `<Address>` elements. Use the current `handover_pack.py` generator.
6. **Ordinary FB instance DB failure.** The tested V16 `CreateInstanceDB` applies to ProDiag. For ordinary instances use an external `.db` with `lad_builder.instance_db_source` and `plc_workbench.py source`.
7. **Unknown outcome or disconnect.** Never replay an uncertain write. Reconcile via `status`, `inspect` or `readback` in a fresh session. `Disconnect` terminates the stable host.
8. **Optional simulation adapter.** The historical `plcsim_sky.mjs` and `plcsim_plan.py` path uses Codex `@oai/sky`. Clients without `node_repl` can skip it.
