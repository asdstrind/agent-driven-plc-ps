[简体中文](environment.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Workstation, MCP and session management

This is the observed V16 setup on 24 November 2026 in `D:\PLC`. Evidence paths refer to that workstation.

## Installed versions and paths

| Component | Path | Observed version |
| --- | --- | --- |
| TIA Portal V16 | `D:\PLC\Automation\Portal V16` with `Bin\Siemens.Automation.Portal.exe` | File and product 1600.0.3102.1, installation V16.00.00.00_31.02.00.01 |
| Openness V16 | `D:\PLC\Automation\Portal V16\PublicAPI\V16` | `Siemens.Engineering.dll` assembly 16.0.0.0, file 1600.0.3102.1. `Schemas` contains V16 XSDs. |
| Shared Openness runtime | `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe` with metadata `runtime\PortalOffline.build.json` | `2.0`, eight modes in `PortalOffline.cs` |
| Standard S7-PLCSIM V16 | `D:\PLC\Simulation\Automation\S7-PLCSIM V16\Bin\Siemens.Simatic.PlcSim.Compact.exe` | 1600.0.3100.1301 |
| Automation License Manager | Registered at `D:\PLC\Automation\Automation License Manager` with Windows service `C:\Program Files\Common Files\Siemens\sws\almsrv\almsrv64x.exe` | Installation 06.00.0501, service 600.501.201.5 |
| Stable MCP v3.3.0 | `D:\PLC\MCP\automation-engineering-workbench\TIA_MCP_Delivery_v3.3.0_20261003\runtime\v16\TiaMcpServer.exe` | 3.3.0.0, 60 tools |
| Candidate MCP v4.0.0-rc.3 | Same installation root, `TIA_MCP_Delivery_v4.0.0-rc.3_20261123\runtime\v16\TiaMcp.FoundationHost.exe` | 4.0.0-rc.3, 96 tools observed locally and 354 V16 inventory entries |
| Host | Windows 11 Home Chinese, 25H2, build 10.0.26200 (UBR 9974) | .NET Framework 4.8.09221, release 533509 |
| User | `<workspace-account>`, `Siemens TIA Openness` enabled in `whoami /groups` | Effective after signing in again on 24 November 2026 |

Baseline record at `D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`.

## MCP configuration

The original Codex configuration at `%USERPROFILE%\.codex\config.toml` was inspected read-only. The recorded entry follows.

```toml
[mcp_servers.automation_engineering_workbench_v16]
command = "D:\\PLC\\MCP\\automation-engineering-workbench\\TIA_MCP_Delivery_v3.3.0_20261003\\runtime\\v16\\TiaMcpServer.exe"
args = ["--release-key", "16", "--transport", "stdio", "--public-api", "D:\\PLC\\Automation\\Portal V16\\PublicAPI\\V16"]
cwd = "D:\\PLC"
startup_timeout_sec = 60
tool_timeout_sec = 180
```

- The client runs `command` with `args` in `D:\PLC` over STDIO. Initialize MCP before calling tools. The session ends with the process. The stable service opens no window and leaves TIA startup to the operator.
- Client MCP integration is optional. Codex used its native configuration. DeepSeek Harness and Antigravity can start the same local service with `scripts/plc_workbench.py` or `scripts/stable_session.py` without changing client configuration.
- An existing TIA process in the same Windows desktop session is required for attachment.
- The separate candidate starts with `TiaMcp.FoundationHost.exe --release-key 16 --tia-portal-location "D:\PLC\Automation\Portal V16"`. Its `ConnectPortal`, `FindTools`, `CallTool` and `DisconnectPortal` calls belong in a separate session.

## Connect, inspect and disconnect

1. Open a dedicated visible Portal V16 instance from the desktop or Start menu. Record the AP16 path, PID and software path.
2. After STDIO initialization run `ListPortalProcessProjects` or `plc_workbench.py processes`. Check `Processes[].ProcessId`, `ProjectPath` and `OsStartTimeUtc`. Target only the intended PID.
3. `Connect(processId)` attaches to an existing instance. For a project already open use `AttachToOpenProject(projectName, expectedProjectFile)`. Otherwise preview and then execute `OpenProject`. Verify project identity and software path with `GetProject` and `GetProjectTree`.
4. Preview using `dryRun=true`. Use `expectedProjectFile` and the returned `PlanHash` or `InventoryHash` for `dryRun=false, confirm=true`. Check `executed` and explicitly call `SaveProject` after edits.
5. Save a session-owned project before previewing and calling `CloseProject`. Closing a borrowed project requires an explicit `plc_workbench.py close`. Only use `close --discard` for disposable edits. `Disconnect` terminates the host. Enumerate and reconnect in a new session for subsequent calls.
6. When the previous native request has an unknown outcome, inspect the project, blocks and tags in a fresh session via `status`, `inspect` or `readback`. Resolve actual state before continuing or explicitly discarding edits.

## Windows Openness access and approval

- **Desktop and group.** The caller and TIA need the same interactive user session. Check `whoami /groups` for an enabled `Siemens TIA Openness` group. Restricted or isolated sessions reported `EngineeringSecurityException: Security error. The operation has timed out.` in `native\host.log`.
- **Application identity.** Approved callers appear under `HKLM\SOFTWARE\Siemens\Automation\Openness\16.0\Whitelist\<ExeName>\Entry*`. The entries match `Path`, `DateModified` and `FileHash` (Base64 SHA-256).
  - Compiling into every evidence directory or selecting different historical executables changed paths or hashes and repeatedly triggered Openness access prompt `0033:000666`.
  - Use the shared `D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe`. Avoid unnecessary rebuilds and `--native-exe` changes. Historical executables under `D:\PLC\docs\plc-functional-v16-evidence\` and `D:\PLC\docs\plc-tankpump-v16-evidence\` are retained as evidence.
  - A background instance may not show the desktop consent prompt. For first approval use a visible TIA instance opened by the operator.
  - Before approval, verify the path and SHA-256. The operator can accept once or approve the exact executable for future use in the official dialog. Never bypass the prompt or edit the registry manually. Use `plc_workbench.py doctor` to inspect `officialNativeHelper.whitelist.status` for `matched`, `not-matched` or `stale-hash`.
- **Stable responses.** `nativeAcceptance: unverified` and `serverCommit: never` are fixed declarations. Check the actual native response.

## Historical ALM and STEP 7 V16 license incident

On 24 November 2026 at 12:50, Windows event 1000 recorded almsrv64x.exe 600.501.201.5 exiting in Scpwin64.dll 1.0.0.12 with 0xc0000005. The service manager recorded stops at 12:50, 13:37 and 13:42. During the 16:07–17:04 retest, an unconfigured SIM-1200 in standalone Compact powered on. TIA still reported a missing STEP 7 V16 license when starting an integrated simulation. Two Automation directories held standard PLCSIM (`D:\PLC\Simulation\Automation`) and TIA/ALM (`D:\PLC\Automation`).

1. Offline development and handover do not start PLCSIM or alter ALM, service startup settings or `C:\AX NF ZZ`.
2. If PLCSIM reports a license error, the operator can inspect the local drive in the installed `almapp\almgui64x.exe` under View → Management → Local computer → C. Refer unresolved issues to the operator or Siemens support. Leave licenses unchanged.

Resumption evidence is under `D:\PLC\docs\plc-functional-v16-evidence\alm-resume`.

## Local evidence

- Deployment and acceptance · `D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`
- Simulation guide · `D:\PLC\docs\PLC_Functional_Test_V16_仿真指南.md`
- Capability limits · `D:\PLC\docs\PLC_Functional_Test_V16_能力边界.md`
- DeepSeek Harness run · `D:\PLC\docs\PLC_TrafficLight_DSH_V16_evidence\REPORT.md`
- Maintenance and retests · `D:\PLC\docs\skill-maintenance-20261124-evidence\`
- MCP schema · `D:\PLC\docs\workbench-v16-evidence\simulation-interface\tools.json` (60 tools, SHA-256 `11E74D79CE8CFDE2D0CE84167B9B4F30EB7EBB275193BC7EA3E5200C2D4BC1EF`)
