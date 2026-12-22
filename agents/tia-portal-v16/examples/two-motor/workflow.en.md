[简体中文](workflow.md) · **English**　 · 　[TIA V16 Skill](../../SKILL.en.md)

# Two-motor sequencing example

Tested with `D:\PLC\test_projects\PLC_Functional_Test_V16\PLC_Functional_Test_V16.ap16`. Each scan runs FB_Sequence (LAD, FB110) in Main (OB1) with instance DB_Sequence, followed by FC_Diagnostics (SCL). Results go to DB_Diagnostics. `Functional_IO` maps eight inputs and two outputs.

| File | Purpose |
| --- | --- |
| `FB_Sequence.xml` | Imported V16 ladder block, SHA-256 `74BA6368AF221116A79A8FC72982B74BBC33024C19D8BF4FD19661425434BF78` |
| `Main.xml` | Imported V16 OB1, SHA-256 `9CA3B340A1A68A9F07839A3A138FEE8F3C3B82E38180B4E9D0B90379DEAEFDF4` |
| `generate_lad.py` | Generate both XML files with V16 namespaces in a new directory. Delay and batch size are optional. |
| `InstanceData.db` | NON_RETAIN instance source for `DB_Sequence`. The exported CTU member showed Retain. Mode changes and power loss need separate tests. |
| `DiagnosticData.db` / `Diagnostics.scl` | Global `DB_Diagnostics` and publishing logic `FC_Diagnostics` (SCL, FC1). |
| `tags.csv` | Exact addresses for `Functional_IO`. |
| `static_scan.py` | Check the offline scan model against LAD wiring without executing Siemens instructions. |
| `apply_example.py` | Invoke the stable MCP by phase. See usage in the file header. |
| `verify_export.py` | Check reopened blocks, tags, calls, timers, counters and SCL state. Output is JSON. |

Both XML hashes matched the imported files in `D:\PLC\docs\plc-functional-v16-evidence\fb-rail.log` and `main.log`.

## Reproduction

Start with a dedicated empty TIA instance. Prefer [the current build-example workflow](../../references/commands.en.md). The following transcript records the older phased test for review and recovery.

1. **Prepare a project.** Preview and execute `CreateProject` in a dedicated Portal, save the AP16 and call `CloseProject`. Use a new test project in `D:\PLC\test_projects\`. Original receipt at `D:\PLC\docs\plc-functional-v16-evidence\mcp-create.json`.
2. **Insert the CPU.** The original run compiled `scripts/PortalOffline.cs` and used provision with the exact order number. `$project` denotes the new AP16 path, `$portalPid` the dedicated process and `$evidence` the evidence directory. Current work uses the shared runtime described in the command reference.

   ```powershell
   $skill = 'D:\PLC\skills\tia-portal-v16'
   $api = 'D:\PLC\Automation\Portal V16\PublicAPI\V16'
   $evidence = 'D:\PLC\docs\plc-functional-v16-evidence'
   $exe = "$evidence\native\PortalOffline.exe"
   & 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /platform:x64 "/out:$exe" "/reference:$api\Siemens.Engineering.dll" "$skill\scripts\PortalOffline.cs"
   & $exe provision $project $portalPid MotorPLC 'OrderNumber:6ES7 214-1AG40-0XB0/V4.4'
   ```

   The workstation inserted CPU 1214C DC/DC/DC V4.4 and enabled simulation compilation. See `native\provision.log`.
3. **Load the program.** Use tags → data → fb → instance → diag → main → compile. The original trial attempted FB first and repeated it after adjusting the XML. On failure, inspect existing objects with `inspect` before resuming the affected phase.

   ```powershell
   # Reuse $skill, $exe, $project, $portalPid and $evidence from the preceding example.
   foreach ($phase in 'tags', 'data', 'fb', 'instance', 'diag', 'main', 'compile') {
       python "$skill\examples\two-motor\apply_example.py" $phase $project $portalPid "$evidence\stable-$phase"
       if ($LASTEXITCODE -ne 0) { throw "$phase failed. Check the MCP transcript." }
   }
   & $exe hardware $project $portalPid MotorPLC
   ```

   Evidence includes `tags.log`, `data.log`, `fb.log` (culture error), `fb-zh.log` (power rail error), `fb-rail.log` (success), `instance.log`, `diag.log`, `main.log` and `compile.log`. Hardware compilation returned `Warning; Errors=0; Warnings=1`. The sole warning concerned the protection level. See `native\hardware.log`.
4. **Reopen and verify.** Save and close the test project. Use `readback` to read blocks, tags and calls and export five native XML files to a new directory. See `reopen.log`, `stable-reopen\inventory.json` and `stable-reopen\exported\*.xml`.
5. **Static checks**

   ```powershell
   python "$skill\scripts\validate_lad.py" "$skill\examples\two-motor\FB_Sequence.xml" "$skill\examples\two-motor\Main.xml"
   python "$skill\examples\two-motor\static_scan.py"
   ```

   `lad-xsd.log` covers the FB interface and 11 networks, plus the Main interface and two networks. `static-scan.log` records four offline model passes. These are structural tests.
6. **Standard PLCSIM.** The local guide at `D:/PLC/docs/PLC_Functional_Test_V16_仿真指南.md` and [verification notes](../../references/verification.en.md) describe the virtual download, RUN, simulated input cases and diagnostic monitoring.

## Runtime records

Screenshots stayed in the original evidence directory `D:\PLC\docs\plc-functional-v16-evidence\`.

- Download and RUN · `virtual-download-result.jpg` recorded zero errors and warnings. `virtual-cpu-run.jpg` showed PLCSIM `MotorPLC [CPU 1214C DC/DC/DC]` in RUN at virtual IP 192.168.0.1.
- Initial state · `virtual-t01-idle.jpg` showed the connection to the virtual MotorPLC with StateCode=0 and Count=0 in DB_Diagnostics.
- Case records · `virtual-t02-start-input.jpg` (`%IB0:P` = `16#01`), `virtual-t02-latched.jpg` (StateCode=10 and Running=TRUE), `virtual-t03-03s.jpg`, `virtual-t04-feedback-lost.jpg`, `virtual-t09-held-high.jpg`, `virtual-t10-count-4.jpg`, `virtual-t10-count-5.jpg`, `virtual-t11-blocked-input.jpg`, `virtual-t11-blocked.jpg` and `virtual-t11-reset.jpg`.
- T05–T08, T12 and T13 still needed simulation. Restart after a full-batch reset was T11. T06 covers restart after stop.
- ALM was running after its crash, but retesting TIA-integrated startup still gave a missing STEP 7 V16 license message. See [environment](../../references/environment.en.md) and `D:/PLC/docs/PLC_Functional_Test_V16_测试报告.md`.

## Notes

- Check output from `generate_lad.py` against the hashes above. Review XML differences, then run `validate_lad.py` and `ImportBlock` without overwriting earlier evidence.
- `apply_example.py` and `PortalOffline.cs` target a separate test AP16 and an existing TIA process. They leave TIA and PLCSIM startup to the operator and make no physical connection.
- A runtime pass requires compilation, reopening, virtual download, RUN and observed online readings. An offline model pass covers structure only.
