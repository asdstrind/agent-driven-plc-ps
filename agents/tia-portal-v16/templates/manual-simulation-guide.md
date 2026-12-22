**简体中文** · [English](manual-simulation-guide.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 人工 S7-PLCSIM V16 仿真操作指南（模板）

> 本模板由 `scripts/handover_pack.py` 根据具体工程配置和变量映射自动填充生成。禁止连接真实 PLC 或使用物理网卡。

## 1. 工程与虚拟目标核对

- 工程文件：`<工程绝对路径.ap16>`
- 设备与 CPU：`<设备名>` / `<CPU 型号与订货号>`
- 虚拟接口：仅限本机 `PLCSIM` / `PLCSIM S7-1200`（默认虚拟 IP `<虚拟 IP>`）
- 工程属性要求：已在 TIA Portal 启用“块编译时支持仿真”（`IsSimulationDuringBlockCompilationEnabled = true`）

## 2. 启动仿真、下载与进入 RUN

1. 在 TIA Portal V16 中打开上述 `.ap16` 工程，切换到项目视图。
2. 在项目树选中目标 CPU 设备，点击工具栏或右键菜单「启动仿真」。如提示“将禁用所有其它的在线接口”，确认继续。
3. 等待普通版 S7-PLCSIM V16 Compact 启动后，在 TIA「扩展下载到设备」对话框核对目标为 `PLCSIM` 虚拟接口。**如出现物理网卡或真实 CPU，立即取消。**
4. 在下载预览确认“将在仿真 PLC 上执行加载操作”后点击「装载」；确认下载结果 0 错误、0 警告。
5. 在 S7-PLCSIM Compact 面板点击「RUN」，确认 RUN/STOP 指示灯呈绿色且标题显示目标设备名称。
6. 在 TIA Portal 点击「转至在线」，确认状态栏显示已连接到该虚拟 CPU。

## 3. 监视表、强制表与 PLCSIM SIM 表操作

- **在线监视表**：在 TIA 项目树「监控与强制表」打开已交付的监视表（如自动导入失败则按交付包中的 `io-and-tag-map.csv` 核对并手动加入监视项），开启「全部监视」读取实际值与诊断 DB。
- **输入注入方式 A（TIA 强制表 `%IB0:P`）**：打开「监控与强制表 → 强制表」，填入外设输入地址（例如 `%IB0:P`、显示格式 `十六进制`），输入按字节十六进制值并点击「全部强制」；变更输入时修改强制值再次点击「全部强制」，并在「替换强制」弹窗核对目标设备后点「是」（不要先停止强制，以免跨步保持高位时输入瞬间回落 0）。
- **输入注入方式 B（PLCSIM SIM 表）**：如使用普通版 S7-PLCSIM 项目视图的 SIM 表，按交付包中的 `sim-table.csv` 添加符号/地址并在「Modify Value」列逐行设置布尔/数值输入。

## 4. 逐用例执行与回传

按交付的 `test-cases.md` 顺序执行：
1. 每次修改输入后，至少等待 1 个扫描周期（人工操作建议停顿 >= 0.2 s；涉及定时器延时用例按用例规定的等待窗口读值）。
2. 将实际观察到的输出、诊断 DB 值和截图路径填入 `simulation-record-template.md` / `simulation-record-template.json`。
3. 如需机器核对，把填好的 JSON 交给 Agent 运行 `python -B scripts/handover_pack.py verify --cases test-cases.json --results <已填写结果.json>`。

## 5. 安全退出

1. 如使用了 TIA 强制表：将强制值置回 `16#00` 后点击「停止强制」，确认强制标记 `F` 消失。
2. 在 TIA Portal 点击「转至离线」。
3. 在 S7-PLCSIM Compact 点击「STOP」，确认进入停止状态后再关闭 PLCSIM（不保存意外修改的离线工程除非明确需要）。
