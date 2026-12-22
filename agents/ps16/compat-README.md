**简体中文** · [English](compat-README.en.md)　 · 　[首页](../../README.md) · [MCP 与 Skill](../../docs/credits.zh.md)

# Process Simulate 16.0 MCP 适配

本目录以 Tecnomatix Process Simulate 16.0 eMS Standalone 和 SDK `16.0.0.400` 为目标。Windows x64 主线程宿主复用 TxAgent 的工具注册、同用户命名管道与实例心跳。独立 stdio bridge 使用工作区现有的 Codex App Server 配置。已验收旧版基点为 `1326ae2`。

## 构建与安装

在 `D:\Technomatic` 运行下列命令。`-Update` 适用于已安装 `1326ae2` 的机器。首次安装省去 `-Update`。安装与回滚使用管理员 PowerShell，构建和启动使用普通用户。

```powershell
& .\PDPS_TxTools\compat\ps16\Build.ps1
& .\PDPS_TxTools\compat\ps16\Install-WorkspacePlugin.ps1 -Update
```

构建输出位于 `build-ps16\host` 和 `build-ps16\bridge`。更新前关闭 PS，脚本校验已安装文件与 `validation\plugin-installation.json` 一致，再替换专用宿主 DLL。首次更新保存的基线位于 `build-ps16\previous-installation`。程序确认已有相同的 JSON 依赖和 XML 注册后继续。

## 日常只读和独立编辑

```powershell
& .\PDPS_TxTools\compat\ps16\Start-WorkspacePs.ps1
codex mcp get pdps_tx_tools --json
```

项目配置在 `D:\Technomatic\.codex\config.toml`。工具发现使用此目录下的 Codex 聊天。PS 尚未启动时连接诊断可用，PS 就绪后可在新聊天重新发现工具。

独立编辑通过 `-NewRun` 创建并锁定 `validation\runs\<run>`。在明确传入 PID 的临时 App Server 中启用编辑，日常 TOML 仍带 `--readonly`。`-ResumeRun <run> -OpenStudy <name.psz>` 可重新装载同一独立工程。旧的 `-TestStudy -TestEdit` 流程仍用于验收 `create_test_frame`。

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

`$codexExe` 指向本机 Codex 原生可执行文件。每份计划使用新目录，防止重复名称和文件冲突。`acceptance-scene.json` 验证空白工程保存和重载，`acceptance-persistence.json` 尝试含机器人与信号的工程持久化，`acceptance-mapping.json` 通过 `--seed` 接收同一运行中的综合验收证据并复核本机映射。`acceptance-readonly.json` 通过 `--readonly` 复测隔离。复测入口复用工作区原有的 `validation\codex_accept.py`。运行 `-ResumeRun <run> -OpenStudy <name.psz> -ReadOnly` 可只读查看保存的工程。报告中的历史失败及成功记录都保留在 `validation`。

## 操作顺序和 SDK 限制

- 读取 `study_status` 后用 `list_children` 或 `find_scene_objects` 获取当前工程对象 ID。工程切换后重新查 ID。沿用来源对象的 `xyz`、`rpy` 与单位字段时可直接传递返回的位姿。
- 机器人运动学使用 `list_robots`、`inspect_robot` 和 `robot_forward_kinematics`。可以在 `robot_forward_kinematics` 的 `joint_values` 中计算第二个目标。用 `process_create_operation` 建复合工序和机器人工序，再用 `process_create_waypoint` 插入 Via。
- `simulation_control` 先返回排队结果。用 `simulation_status` 确认开始、完成和错误。导出后调用 `release`，等待 `state=idle`。碰撞报告说明其离散采样范围。
- `study_status.modified_components` 与 `open_modeling_component_id` 提供保存前诊断。PSZ 保存会拒绝仍处于建模状态或被原生 SDK 标记为已修改的组件。需要保存这些改动时，可在隔离工程中处理组件和原型，再复验工程保存。
- PLC 工具使用无地址且无外部映射的本机信号。设备逻辑元数据与 MCP 单步虚拟反馈分别有独立接口及结果。[PLC 工具与兼容性](compat-VirtualIO-PS16.md)

工具参数以 MCP `tools/list` 的 JSON Schema 为准。工具清单包含参数名称、权限和功能说明。[工具清单](compat-TOOLS.zh-CN.md)

## 卸载与回滚

关闭所有 PS 实例后，以管理员运行 `Install-WorkspacePlugin.ps1 -Rollback` 恢复首次更新前的 `1326ae2` 宿主。`-Uninstall` 按已部署哈希验证并移除专用文件。完全停用项目服务时，从 `D:\Technomatic\.codex\config.toml` 移除 `pdps_tx_tools` 的两个表，再重新打开该项目的 Codex 聊天。
