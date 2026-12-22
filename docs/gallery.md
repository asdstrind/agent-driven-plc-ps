**简体中文** · [English](gallery.en.md)　 · 　[首页](../README.md) · [开发全记录](development.zh.md) · [MCP 与 Skill](credits.zh.md) · [终版工程](../projects/README.md) · [复验与构建](reproduce.md) · [许可范围](../LICENSING.md)

# 仓储影像馆

**36 张静帧 · 7 个 GIF · 7 个 MP4**  

这里收录现场实拍、工程截图、PS 视口和本机回环记录。GIF 加速或逐步显示。MP4 均为静音 H.264 视频。点击动图或片名打开视频文件页。若浏览器没有内联播放器，可选择 **Download raw file**。

## 现场联调实拍

| [横屏 · 03:56](../media/field/side.mp4) | [竖屏 · 03:32](../media/field/front.mp4) |
| --- | --- |
| [![横移](../media/field/side.gif)](../media/field/side.mp4) | [![下降](../media/field/front.gif)](../media/field/front.mp4) |
| 00:07–00:47 · 8× | 02:35–03:15 · 8× |
| [![现场 PS 模型和实体](../media/field/side.jpg)](../media/field/side.jpg) | [![正面全景](../media/field/front.jpg)](../media/field/front.jpg) |
| 02:55 · PS 视口 | 01:40 · 货架与电脑 |

横屏片里，先看左侧屏幕上的蓝色立柱，再看右侧设备沿底部导轨横移。竖屏片里，沿货架左侧观察货叉下降，对照下方电脑里的模型。两段各自计时，不能用它们测量同步时延。逐单数据来自[本机回环](../evidence/loopback/routes.csv)。

## 01　Stage40 · 货架与三轴

| [出库 · S02 → FF01](../media/stage40/retrieval.mp4) | [入库 · FF05 → S02](../media/stage40/storage.mp4) |
| --- | --- |
| [![S02 至 FF01](../media/stage40/retrieval.gif)](../media/stage40/retrieval.mp4) | [![FF05 至 S02](../media/stage40/storage.gif)](../media/stage40/storage.mp4) |

*动图为 2 倍速，点击查看短片。左侧是 PS16 原生截图，右侧按采样回放托盘底心轨迹，下方显示同时刻的关节读数。开头先预览第 05 步缩叉后的画面。*

两片取自 [20-all](../evidence/loopback/recording.zip) 第 1、2 单的第 03–10 步。出库 14.5 秒，采用 155 个采样，截图时刻为 25.55、28.20、34.50 秒。入库 15.8 秒，采用 173 个采样，截图时刻为 49.55、53.55、59.85 秒。末帧额外停留 1 秒。右侧图标只表示托盘位置，不能据此判断机械间隙。[短片生成源码](../development/stage40/OrderFilm.cs)

![Stage40 初始仓储单元](../media/stills/initial.png)

| 手动 Y 伸出 5 mm | 双带运行标线 |
| --- | --- |
| ![Manual](../media/stills/manual-y5.png) | ![Belts](../media/stills/belts.png) |

| 工单 | 05 · 带盘缩叉 | 07 · 转运 | 10 · 已放盘 |
| --- | --- | --- | --- |
| S02 → FF01 | ![缩叉](../media/stills/s02-pick.png) | ![转运](../media/stills/s02-transfer.png) | ![放盘后](../media/stills/s02-drop.png) |
| FF05 → S02 | ![缩叉](../media/stills/s02-in-fork.png) | ![转运](../media/stills/s02-in-travel.png) | ![放盘后](../media/stills/s02-in.png) |
| S15 → FF01 | ![缩叉](../media/stills/s15-out-fork.png) | ![转运](../media/stills/s15-out-travel.png) | ![放盘后](../media/stills/s15-out-placed.png) |
| FF05 → S15 | ![缩叉](../media/stills/s15-in-fork.png) | ![转运](../media/stills/s15-in.png) | ![放盘后](../media/stills/s15-in-placed.png) |

这四组均来自 Stage40 的本机测试。Y 最大 5 mm，Z 取放 15 mm。

[![工单数据回放](../media/order-zh.gif)](../replay.html)

## 02　WinCC 与传送带

| 首页 | 最终双带页 |
| --- | --- |
| ![Home](../media/stills/hmi-home.jpg) | ![Conveyors](../media/stills/hmi-belts.jpg) |
| **入库** | **出库** |
| ![Storage](../media/stills/hmi-in.jpg) | ![Retrieval](../media/stills/hmi-out.jpg) |

[手动画面](../media/stills/hmi-manual.jpg) · [硬件](../media/stills/compile-hardware.jpg) · [PLC](../media/stills/compile-plc.jpg) · [面板](../media/stills/compile-panel.jpg) · [WinCC](../media/stills/compile-wincc.jpg)

| 01 | 12 | 21 |
| --- | --- | --- |
| ![Belt 01](../media/stills/belts-01.png) | ![Belt 12](../media/stills/belts-12.png) | ![Belt 21](../media/stills/belts-21.png) |

[双带标线与托盘位移](../evidence/loopback/belts.csv)

## 03　S15 全行程

[![S15 组员模型](../media/s15-out.gif)](../media/s15-full.mp4)

这里的 S15 是早期组员模型。货架对中约 184 mm，FF01 放盘约 178 mm。它把货叉和接触面的相对位置拍得更清楚。Stage40 并未沿用这组伸叉参数。

| [全景](../media/stills/panorama.jpg) | [俯视](../media/stills/s15.jpg) |
| --- | --- |
| ![Panorama](../media/stills/panorama.jpg) | ![Overview](../media/stills/s15.jpg) |
| **托举** | **转运** |
| ![Grip](../media/stills/grip.jpg) | ![Carry](../media/stills/carry.jpg) |
| **释放** | **入库** |
| ![Release](../media/stills/release.jpg) | ![Return](../media/stills/return.jpg) |

[空叉缩回](../media/stills/withdraw.jpg)

| 片名 | 时长 |
| --- | ---: |
| [主片](../media/s15-full.mp4) | 02:09.7 |
| [抓放特写](../media/s15-handoff.mp4) | 01:18.9 |
| [全行程](../media/s15-stroke.mp4) | 00:53 |

## 04　收录范围

2026 年 12 月 21 日的本机盘点选入 195 条图片记录，按文件内容去重后是 191 份。19 个视频文件含 2 部主片、8 段分镜、4 个视口原录、3 个制作过程文件与 2 份教学参考。当前保留 3 份早期 S15 浏览副本。早期 S05 演示存在物料穿模，相关合辑、分镜、动图和封面均已撤下。另从 Stage40 的截图与日志生成两段工单短片和两个 GIF。后续补充的两段现场录像各有一张静帧和一个 GIF。
