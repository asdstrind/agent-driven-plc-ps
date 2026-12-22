**简体中文** · [English](README.en.md)　　[开发全记录](docs/development.zh.md) · [MCP 与 Skill](docs/credits.zh.md) · [影像馆](docs/gallery.md) · [终版工程](projects/README.md) · [MIT 许可范围](LICENSING.md)

# 完全基于 Agent 的 PLC 与 Process Simulate 开发

**在一座 16 库位的立体仓库里，让 Agent 从读懂原工程，一路做到 PLC 编程、触摸屏、三维模型和虚实联调。**

| [横移 · 横屏 03:56](media/field/side.mp4) | [下降 · 竖屏 03:32](media/field/front.mp4) |
| --- | --- |
| [![屏幕在左，右侧为沿导轨横移的实体堆垛机](media/field/side.gif)](media/field/side.mp4) | [![上方是下降的货叉，下方是 PS 模型](media/field/front.gif)](media/field/front.mp4) |

*现场联调实拍，动图为 8 倍速。点击任一画面打开原速静音视频。[影像馆](docs/gallery.md) 收录了两个视角的时间点和仿真对照。*

| 控制 | 数字孪生 | 接口 | 本机复验 |
| --- | --- | --- | --- |
| TIA Portal V16 · S7-1500 · WinCC | Process Simulate 16.0 | OPC UA · 22 个发布量 + 4 个诊断量 | **32 / 32** 路线 · 8,082 个采样 |

这里的“完全基于 Agent”指开发过程。我们用 Codex 读资料、写程序和组态脚本、调用 MCP、比较原生工程、检查模型、分析失败，再把现场反馈带回下一轮。人负责确定工艺、判断实际方向、操作设备和验收。运行时，PLC 执行控制逻辑，PS 跟随信号，模型无需向大语言模型请求运动指令。

**操作者已在现场确认**手动控制、自动出入库、双传送带控制和虚实联调。两段实拍把设备与 PS 模型放在同一画面里，方便对照运动方向。**32 / 32** 来自本机回环，现场未提供逐路线记录。

## 先看货叉怎样完成一次交接

| [S05 出库 → FF01](media/s05-retrieval.mp4) | [FF05 入库 → S05](media/s05-storage.mp4) |
| --- | --- |
| [![短行程出库预览](media/s05-out.gif)](media/s05-retrieval.mp4) | [![短行程入库预览](media/s05-in.gif)](media/s05-storage.mp4) |

上面是早期 S05 的加速预览。看完整动作可以打开 **[短行程成片 · 02:32](media/s05-short.mp4)**、[Y 轴 0 → 5 → 0 mm](media/axis-y.mp4) 或 [抓放特写](media/handoff.mp4)。[另一部 S15 成片 · 02:10](media/s15-full.mp4) 用早期组员模型展示全行程。现场终版的 Y 轴仍按 **0–5 mm、1∶1** 跟随。

### 回到 Stage40，核对第一张工单

在本机回环中，跟着 S02 托盘上的九个色块，可以把 PLC 工单步号、PS 关节运动和托盘交接对应起来。

| 03 · 取盘 | 06 · 转运 | 09 · 放盘 |
| --- | --- | --- |
| ![S02 货叉接管 YL_2](media/stills/s02-pick.png) | ![YL_2 随货叉向 FF01 移动](media/stills/s02-transfer.png) | ![YL_2 到达 FF01](media/stills/s02-drop.png) |

打开 [routes.csv](evidence/loopback/routes.csv) 的第 1 单，再看 [positions.csv](evidence/loopback/positions.csv) 的第 0–13 步。取盘时 X、Y、Z 为 265、5、545 mm。抬升时 Z 到 560 mm，货叉缩回后才横移。到 FF01 下降 15 mm，`YL_2` 解除附着。记录里的 0.0002 mm 是虚拟落点偏差，不能据此推算真机精度。

[![点开离线回放，切换工单或步号](media/order-zh.gif)](replay.html)

*第 1 单的 14 个记录步位。[下载离线回放页](replay.html) 后可切换到其余 31 单。*

## 从第一次编译，到现场联调

| 开发节点 | 这一步解决的具体问题 | 工程证据 |
| --- | --- | --- |
| 工具接通 | 双电机小工程跑完导入、编译、回读，再换成仓储硬件 | [TIA Skill](agents/tia-portal-v16/SKILL.md) · [双电机例子](agents/tia-portal-v16/examples/two-motor) |
| 还原设备 | 比对教师工程与视频，恢复三轴连续定位，逐一确认坐标方向 | [Openness 辅助程序](agents/openness) · [工位标定](src/plc/16库位与两端标定.csv) |
| PS16 适配 | 读场景、设关节、查碰撞、验证信号，分开记录“跑完”和“通过” | [兼容补丁](agents/ps16/ps16-mcp-compat.patch) · [工具目录](evidence/mcp/ps16.csv) |
| Stage37 | 解决编译成功却无法使能的问题，恢复六向点动、置零与读数 | [手动页生成](development/stage37/hmi37.py) |
| Stage38 | 把进出库拆成站点和步序，核对 16 个库位的双向路线 | [GRAPH 生成](development/stage38/graph38.py) · [路线检查](development/stage38/check_routes38.py) |
| Stage39 | FF01、FF05 独立正反停，最终移除没有对应物理地址的挡块控件 | [双带逻辑](src/plc/S40_Belts.scl) |
| Stage40 | 用实际位置驱动 PS 原生关节，以工单、步号和位置共同决定交接 | [PLC 发布量](src/plc/S40_Twin.scl) · [托盘交接](src/ps16/src/Transfer.cs) |

[**按开发顺序读完整案例 →**](docs/development.zh.md)　包括早期碰撞、现场使能失败、Y 轴短行程争议，以及如何复核九色块有没有随盘漂移。

| 手动调轴 · Stage37 | 自动入库 · Stage38 |
| --- | --- |
| ![手动页](media/stills/hmi-manual.jpg) | ![入库页](media/stills/hmi-in.jpg) |
| **自动出库 · Stage38** | **双传送带 · Stage40** |
| ![出库页](media/stills/hmi-out.jpg) | ![最终传送带页](media/stills/hmi-belts.jpg) |

## 哪些工具是我们做的

| 基础 | 本项目增加的内容 |
| --- | --- |
| [Automation Engineering Workbench v3.3.0](https://github.com/asckye/automation-engineering-workbench/tree/v3.3.0) | [`tia-portal-v16`](agents/tia-portal-v16) 项目级 Skill，配套 11 个脚本、6 份参考文档、3 个模板、1 套示例，另有 5 个 Openness 辅助程序 |
| [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a) | [`ps16-mcp-compat`](agents/ps16) 兼容层与桥接改动。本地两版可发现工具从 5 项增至 71 项，其中 24 项用于日常只读配置 |
| PLC 与 PS 原生运行环境 | [26 点契约](src/plc/PLC_PS_26点.csv)、三轴映射、双带、虚拟取放、回环服务器、逐单复核工具 |

[完整归属、上游 Skill 链接和请求统计](docs/credits.zh.md) 中单列了上游参考资料、实际调用日志与本地扩展。没有把上游的工具数算作本项目的新增数量。

## 下载与复核

- **[PLC 现场终版 · Stage40_Twin.zip](projects/plc/Stage40_Twin.zip)**　完整解压后，入口为 `Stage40_Twin/Stage40_Twin.ap16`。压缩包保留 89 个文件和目录结构。
- **[PS 现场终版 · Warehouse40_PLC.psz](projects/ps/Warehouse40_PLC.psz)**　原文件，可直接下载。[版本说明与校验值](projects/README.md) 也列出了单独的本机回环模型。
- **[离线交互回放](replay.html)**　下载后用浏览器打开，选库位、切换方向、拖动步号，比较模拟 PLC 实位和 PS 实测关节。页面只读，不连接设备。

克隆仓库后，在根目录运行以下命令。只需要 Python 3.10 或更新版本，无需安装西门子软件。它会校验两份现场工程，再从 [脱敏的回环记录](evidence/loopback/recording.zip) 重新生成并比较 5 张表。

```sh
python verify.py
```

[本机复验与构建](docs/reproduce.md) · [更多图片、动图与视频](docs/gallery.md) · [工程与材料使用范围](docs/credits.zh.md)

本仓库目前为私有整理版。现场工程含设备组态，使用前需由实验室负责人核对实际设备和安全条件。公开发布前还需确认课程材料、组员模型和现场信息的使用范围。

## 许可证

本项目的原创代码与文档文字采用 [MIT 许可证](LICENSE)。上游 MCP、Skill 和依赖保留各自的许可和署名。原生 PLC 与 PS 工程、组员模型、实验数据和影像需另行确认授权。详见[许可范围](LICENSING.md)。
