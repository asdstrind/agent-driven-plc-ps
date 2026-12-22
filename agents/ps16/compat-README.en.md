[简体中文](compat-README.md) · **English**　 · 　[Home](../../README.en.md) · [MCP & skills](../../docs/credits.en.md)

# Process Simulate 16.0 MCP adaptation

Target environment: Tecnomatix Process Simulate 16.0 eMS Standalone with SDK `16.0.0.400`. The Windows x64 main-thread host reuses TxAgent tool registration, same-user named pipes and instance heartbeats. The separate stdio bridge uses the workspace Codex App Server configuration. The earlier tested installation was `1326ae2`.

## Build and install

These commands assume the original workspace at `D:\Technomatic` with the patched upstream checkout and its validation assets. Use `-Update` only on an installation of `1326ae2`. Omit it on first install. Build and launch as a regular user. Installation and rollback used an elevated PowerShell session.

```powershell
& .\PDPS_TxTools\compat\ps16\Build.ps1
& .\PDPS_TxTools\compat\ps16\Install-WorkspacePlugin.ps1 -Update
```

Outputs go to `build-ps16\host` and `build-ps16\bridge`. Close PS before an update. The installer matches the existing files against `validation\plugin-installation.json` and checks the JSON dependencies and XML registration before replacing the dedicated host DLL. The baseline from the first update lives in `build-ps16\previous-installation`.

## Read-only use and isolated editing

```powershell
& .\PDPS_TxTools\compat\ps16\Start-WorkspacePs.ps1
codex mcp get pdps_tx_tools --json
```

The original project configuration lives at `D:\Technomatic\.codex\config.toml`. Discover tools in a Codex conversation opened in that workspace. Connection diagnostics work before PS starts. Start a new conversation after PS is ready to refresh discovery.

`-NewRun` creates and locks `validation\runs\<run>`. Only a temporary App Server targeting the explicit PID enables editing. The everyday TOML keeps `--readonly`. Use `-ResumeRun <run> -OpenStudy <name.psz>` to reopen the same copy. The earlier `-TestStudy -TestEdit` test still covers `create_test_frame`.

```powershell
$run = & .\PDPS_TxTools\compat\ps16\Start-WorkspacePs.ps1 -NewRun -Json | ConvertFrom-Json
$codexExe = (Get-Content .\validation\codex-readonly.json -Raw | ConvertFrom-Json).codexExecutable
$sdkTools = '.\PDPS_TxTools\compat\ps16'
python "$sdkTools\stage_sample.py" .\validation\study\Ex8_solved.psz `
    (Join-Path $run.directory 'Ex8_solved-LibraryComponents') `
    (Join-Path $run.directory 'Relinked.psz')
python "$sdkTools\acceptance.py" --pid $run.pid --codex $codexExe `
    --plan "$sdkTools\acceptance-integrated.json" --output .\validation\integrated-retest.json
```

`$codexExe` is the native Codex executable. Give each plan its own run directory to avoid name collisions. `acceptance-scene.json` tests blank-study save and reload. `acceptance-persistence.json` attempts persistence with a robot and signals. `acceptance-mapping.json` takes integrated test evidence from the same run via `--seed` and checks local mapping. `acceptance-readonly.json` retests isolation with `--readonly`. The harness reuses `validation\codex_accept.py`. View a saved copy with `-ResumeRun <run> -OpenStudy <name.psz> -ReadOnly`. Historical passes and failures are retained in the original validation workspace.

## Operation sequence and SDK limits

- Call `study_status` and resolve IDs via `list_children` or `find_scene_objects`. Resolve them again after a study change. Retain the returned `xyz`, `rpy` and unit fields when reusing poses.
- Inspect robots with `list_robots` and `inspect_robot`. Compute a second target with `robot_forward_kinematics` and `joint_values`. Create a compound operation and a robot operation with `process_create_operation`, then add a Via with `process_create_waypoint`.
- `simulation_control` reports queueing. Check start, completion and errors using `simulation_status`. After export call `release` and wait for `state=idle`. Collision results cover the discrete samples reported.
- Check `study_status.modified_components` and `open_modeling_component_id` before saving. Save rejects components still in modeling mode or marked modified by the SDK. Resolve changes to components and prototypes in an isolated study before retrying.
- Use local signals without addresses or external mappings. Device logic metadata and one-step MCP feedback have separate interfaces and results. See [virtual I/O](compat-VirtualIO-PS16.en.md).

See the [tool reference](compat-TOOLS.en.md) for inputs, permissions and behavior. MCP `tools/list` provides the authoritative JSON Schema.

## Rollback and removal

With all PS instances closed, an administrator can use `Install-WorkspacePlugin.ps1 -Rollback` to restore the pre-update `1326ae2` host. `-Uninstall` checks deployed hashes before removing dedicated files. To retire the project service, remove its two `pdps_tx_tools` tables from `D:\Technomatic\.codex\config.toml` and reopen the project chat.
