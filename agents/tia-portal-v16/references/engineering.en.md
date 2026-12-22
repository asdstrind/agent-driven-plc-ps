[简体中文](engineering.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Offline engineering, hardware, tags, blocks and ladder XML

These procedures cover stable v3.3.0 and V16 Openness via `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`. Original evidence came from `D:\PLC\test_projects\PLC_Functional_Test_V16\` (`plc-functional-v16-evidence`), `D:\PLC\test_projects\PLC_TankPump_V16\` (`plc-tankpump-v16-evidence` and `skill-maintenance-20261124-evidence`) and `D:\PLC\test_projects\PLC_TrafficLight_DSH_V16\` (`PLC_TrafficLight_DSH_V16_evidence`).

## Project lifecycle

1. Select an independent AP16 under `D:\PLC\test_projects\` outside the protected `AEW_V16_Acceptance_` series. Record its full path, Portal PID and software path.
2. Preview `CreateProject` with an existing parent and the project name. Confirm the planned path, create, then call `SaveProject` and `CloseProject`. See `mcp-create.json`.
3. Use `OpenProject` for a session-owned project or `AttachToOpenProject(projectName, expectedProjectFile)` for one already open. A borrowed project stays open when the session ends. The separate `plc_workbench.py close` and `close --discard` commands require an explicit close decision.
4. Reopen and inspect `GetProject`, `GetProjectTree`, `GetBlocks`, `GetBlockInfo`, `ReadPlcTags` and `GetPlcWatchTables`. Match paths, block kinds, languages, tag addresses and exported XML against `reopen.log`, `stable-reopen\inventory.json` and `stable-reopen\exported\*.xml`.
5. Confirm `IsModified=false` after saving. Resolve pending edits before disconnecting.

## Hardware

- The stable catalog has no device creation, CPU insertion or hardware compilation calls. The workstation uses `Siemens.Engineering.dll` 16.0.0.0 through `runtime/PortalOffline.exe` built from `scripts/PortalOffline.cs`.
  - Get the `ModuleInformationProvider` catalog via `project.HwUtilities.Find("ModuleInformationProvider")`.
  - Query `FindModuleTypes("<order number prefix>")` and select one exact returned identifier.
  - Insert with `project.Devices.CreateWithItem(exactTypeIdentifier, deviceName, cpuName)`.
  - Call `GetService<ICompilable>().Compile()` on the device and inspect `State`, `ErrorCount`, `WarningCount` and `Messages`.
- The tested CPU 1214C DC/DC/DC was `OrderNumber:6ES7 214-1AG40-0XB0/V4.4`. Versions V4.0–V4.4 were present. Use `Single` with an exact match.
- Set `project.IsSimulationDuringBlockCompilationEnabled = true` before compiling a simulation project. Save, reopen and verify `True`.
- The original CPU 1214C hardware compile reported `Warning; Errors=0; Warnings=1`. Document the existing protection-level warning. Keep the protection settings unchanged.

## Tag tables

- Preview `CreatePlcTagTable(plc, group, name)` and `CreatePlcTag(plc, table, name, dataType, address)` before execution. Use Siemens logical addresses such as `%I0.0`, `%Q0.0` and `%M100.0`.
- `ReadPlcTags(plc, table)` returns `Name/DataType/Value`. `Value` is a logical address. Supply the full software path for `plc` and a root table name for `table`.

## Watch, force and SIM tables

- **Workbench MCP.** The stable version offers `GetPlcWatchTables` and `ExportPlcWatchTable`. rc.3 uses `ListPlcWatchTables` for listing. Observed scope was `scope: ordinary PLC root/user-group watch-table paths only; force tables, entries and live values excluded`. Table creation and import require another interface.
- **Tested V16 Openness operations** through `runtime/PortalOffline.exe`
  - `WatchTables` (`PlcWatchTableComposition`) passed `watch-create`, `watch-import` and `tables-export`. The saved `Watch_TankSim` contained 12 entries. See `06i-watch-create`, `09d-watch-import` and `11-tables-export-after`.
  - `ForceTables` (`PlcForceTableComposition`) lacks `Create(String)` but supports `Import(FileInfo, ImportOptions.Override)` and `Export`. `force-import` in `10b-force-import` used `<Name>Force table</Name>` with `%IB0:P`, `Hex` and `16#00`. `tables-export` in `11-tables-export-after` returned `ForceTables=1` and preserved `MonitorTrigger=Permanent`.
  - **V16 table XML findings**
    1. For a `PlcWatchTableEntry` symbolic DB entry such as `"DB_TankStatus".PumpRunning`, placing `<Address></Address>` and `<DisplayFormat>` before `<Name>` triggers `SetAttributes` with `The attribute '...WatchTableEntry.DisplayFormat' cannot be set ... because the assigned block is inconsistent`. See `09-watch-import\native-watch-import.log`. Put `<Name>` first, omit empty `<Address>` and follow with `<DisplayFormat>` as implemented in `scripts/handover_pack.py`.
    2. Use the existing `Force table` name inside `<SW.WatchAndForceTables.PlcForceTable>` and `ImportOptions.Override`. A second table cannot be created with `ForceTables.Create(...)`.
    3. `tables-export` tries `ExportOptions.WithDefaults` for each table. On `EngineeringException` it removes the partial output and retries with `ExportOptions.None`.
- **SIM tables.** The standard V16 setup had no official offline `.simtable` writer. `scripts/handover_pack.py` supplies `sim-table.csv` and a manual guide.

## SCL, DB, UDT, FB, FC and OB

- Import via `ImportPlcExternalSource(softwarePath, groupPath="", filePath=<local .scl/.db/.udt/.awl>)`. The stable V16 path accepts ASCII files at the root. Preview, then use `expectedProjectFile` and `PlanHash`. Use the returned `SourceName` for generation, even if it differs from the file name.
- `GenerateBlocksFromExternalSource(softwarePath, externalSourceName=<returned SourceName>)` can overwrite same-named blocks. Inspect inventory before executing. Then run `CompileAndDiagnosePlc` and read diagnostics.
- Generate ordinary FB instances from an external `.db`, for example with `scripts/lad_builder.py` and `instance_db_source(db_name, fb_name)`.

  ```text
  DATA_BLOCK "DB_Sequence"
  { S7_Optimized_Access := 'TRUE' }
  VERSION : 0.1
  NON_RETAIN
  "FB_Sequence"
  BEGIN
  END_DATA_BLOCK
  ```

  V16 rejected `PlcBlockComposition.CreateInstanceDB` with `The action "Create" can only create instance DBs from 'ProDiag'.` in `native\finalize.log`. The export still marked the CTU Counter member `Remanence="Retain"` despite `NON_RETAIN`. Power-cycle retention requires separate observation.
- Load in dependency order, starting with tags, then global DB, FB, instance DB, FC and OB. Compile software and hardware separately.

## V16 LAD SimaticML and timer connections

Reuse `scripts/lad_builder.py` or a matching TIA V16 export. Avoid backporting V21 XML.

- Start with `Document` and `Engineering version="V16"`. Use `SW.Blocks.OB|FB|FC|GlobalDB|InstanceDB` and `ID="0"`. Include `AutoNumber`, `Interface/Sections`, `MemoryLayout`, `Name`, `Number` and `ProgrammingLanguage` in `AttributeList`. Add `SecondaryType="ProgramCycle"` for OB.
- `Interface/Sections` uses `xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v4"`. Order the sections Input, Output, InOut, Static, Temp and Constant. Types `TON_TIME`, `TOF_TIME`, `TP_TIME`, `CTU_INT` and `CTD_INT` need `Version="1.0"`.
- In `SW.Blocks.CompileUnit`, use `xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"` for `NetworkSource/FlgNet`. Keep `Parts` and `Wires` as siblings. The network title `Culture` must exist in the target languages, here `zh-CN`.
- Use a single `Powerrail` in one `Wire` per network. Connect parallel branch starts using `IdentCon` or `NameCon` on the same rail. Merge branches with `Part Name="O"` and `TemplateValue Name="Card" Type="Cardinality"` for cardinality.

### Connect the TON elapsed-time pin

The schema `SW.PlcBlocks.LADFBD_v4.xsd` accepts an unwired `TON.ET`. The native importer rejected it with the following message.
`Cannot create the 'SW.Blocks.CompileUnit' object ... The connection with the name 'ET' is not connected to the object with the UID '21'.` (see `D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\07-fb\failure.json`).

For `Part Name="TON"`, wire `ET` in `<Wires>`.
1. Connect unused `ET` to `<OpenCon />`. The `PLC_TrafficLight_DSH_V16` example passed import, compile and reopen. Its export was `D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\15-readback\exported\FB_TrafficLight.xml`.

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

2. To expose elapsed time, wire a `Time` variable with `<IdentCon />`. The `PLC_Functional_Test_V16` example passed import, compile and reopen. See `D:\PLC\docs\plc-functional-v16-evidence\stable-reopen\exported\FB_Sequence.xml`.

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

- `scripts/validate_lad.py` checks schemas, at most one `<Powerrail />` per network and a connected `TON.ET` in `<Wires>` via `<IdentCon />`, `<NameCon />` or `<OpenCon />`.

## Reusable components in `scripts/lad_builder.py`

The two-motor, tank-pump and traffic-light studies contributed standard-library helpers for common FB and OB patterns.

- `Block(kind, name, number, interface, ob=False, culture="zh-CN")` accepts a list of `(section, members)` pairs or a dictionary. It adds `Version="1.0"` to types including `TON_TIME` and `CTU_INT` and exposes `.network(title)`, `.rising_edge(signal, previous, pulse, ...)` and `.save(path)`.
- `Network` includes `.wire(...)` for one `Powerrail`, `.symbol(...)`, `.literal(...)`, `.part(...)`, `.contacts(...)` with `"!Sig"` inversion, `.branches(...)` with automatic `O` joins, `.rung(target, *branches)`, `.ton(instance, pt, in_branches, q_coil, et=None)` with automatic `ET` wiring to `<OpenCon />` by default, `.ctu(instance, pv, cu_branches, r_branches, q_coil, cv=None)` and `.call(...)`.
- `instance_db_source(db_name, fb_name)` generates a non-retentive optimized-access instance DB as `.db` text.
- `examples/two-motor/generate_lad.py` reproduced the reference `FB_Sequence.xml` and `Main.xml` byte for byte by SHA-256.

## Build, diagnostics and recovery in the same TIA instance

1. Save or retain a rollback copy before compiling. Use `CompileAndDiagnosePlc(softwarePath)` for software and native `ICompilable` for hardware.
2. On a failed write, `plc_workbench.py` checks `IsModified` and block inventory.
   - For an unchanged session-owned project it calls `CloseProject` and `Disconnect`.
   - For unsaved changes or an `unknown outcome` it preserves the session and writes `projectState` and `recoveryGuidance`. Avoid terminating TIA.
3. Stay on the same PID and choose fresh `--evidence` for every step.
   - Run `plc_workbench.py status --project <ap16> --pid <pid> --device <dev> --evidence <new-dir>` to check `isOpenInPortal`, `isModified` and current blocks.
   - For `isModified == false` use `plc_workbench.py close`.
   - Only if unsaved changes can be discarded, use `plc_workbench.py close --discard --project <ap16> --pid <pid> --evidence <new-dir>`. The recovery checks `14-close-discard` and `14b-status-recovered` observed `ProjectPath: null` on PID `25040`.
   - Otherwise correct the source, rerun `import-xml` with `--overwrite` only if required, and save.
4. Run `readback` on a freshly reopened saved project. Verify OB, FB, FC, DB, tags and key call connections. See [verification](verification.en.md).
