[中文首页](../README.md) · [English home](../README.en.md) · [下载回放页 / Offline replay](../replay.html)

# 仓储影像馆 · Warehouse gallery

**37 张静帧 · 8 个 GIF · 12 个 MP4**  
**37 stills · 8 GIFs · 12 MP4 files**

这里收录现场实拍、工程截图、PS 视口和本机回环记录。GIF 加速或逐步显示。MP4 是静音 H.264 浏览副本，保留原片时间轴和画面文字。点击动图或片名打开视频文件页。若浏览器没有内联播放器，可选择 **Download raw file**。

The gallery includes field recordings, engineering screenshots, PS captures and local loopback traces. GIFs are accelerated or step-based. The silent H.264 copies keep the original timeline and on-screen text. Click a title or preview and use **Download raw file** if the browser offers no player.

## 现场联调实拍 / On-site commissioning

| [横屏 · Side view · 03:56](../media/field/side.mp4) | [竖屏 · Front view · 03:32](../media/field/front.mp4) |
| --- | --- |
| [![横移 / Horizontal travel](../media/field/side.gif)](../media/field/side.mp4) | [![下降 / Descent](../media/field/front.gif)](../media/field/front.mp4) |
| 00:07–00:47 · 8× | 02:35–03:15 · 8× |
| [![现场 PS 模型和实体 / Model and rig](../media/field/side.jpg)](../media/field/side.jpg) | [![正面全景 / Front view](../media/field/front.jpg)](../media/field/front.jpg) |
| 02:55 · PS 视口 / PS viewport | 01:40 · 货架与电脑 / Rack and laptop |

横屏片里，先看左侧屏幕上的蓝色立柱，再看右侧设备沿底部导轨横移。竖屏片里，沿货架左侧观察货叉下降，对照下方电脑里的模型。两段各自计时，不能用它们测量同步时延。逐单数据来自[本机回环](../evidence/loopback/routes.csv)。

In the landscape clip, compare the blue mast on the laptop at left with the crane travelling along the rail at right. In the portrait clip, watch the fork descend on the left side of the rack and compare it with the model below. Each clip has its own time base. Neither measures synchronization latency. The [order log](../evidence/loopback/routes.csv) comes from the local loopback.

## 01　Stage40 · 货架与三轴 / Rack and axes

![Stage40 初始仓储单元 / Initial cell](../media/stills/initial.png)

| 手动 Y 伸出 5 mm / Manual extension | 双带运行标线 / Belt markers |
| --- | --- |
| ![Manual](../media/stills/manual-y5.png) | ![Belts](../media/stills/belts.png) |

| 工单 / Order | 取盘 / Pick | 转运 / Carry | 放盘 / Place |
| --- | --- | --- | --- |
| S02 → FF01 | ![Pick](../media/stills/s02-pick.png) | ![Carry](../media/stills/s02-transfer.png) | ![Place](../media/stills/s02-drop.png) |
| FF05 → S02 | ![Pick](../media/stills/s02-in-fork.png) | ![Carry](../media/stills/s02-in-travel.png) | ![Place](../media/stills/s02-in.png) |
| S15 → FF01 | ![Pick](../media/stills/s15-out-fork.png) | ![Carry](../media/stills/s15-out-travel.png) | ![Place](../media/stills/s15-out-placed.png) |
| FF05 → S15 | ![Pick](../media/stills/s15-in-fork.png) | ![Carry](../media/stills/s15-in.png) | ![Place](../media/stills/s15-in-placed.png) |

这四组均来自 Stage40 的本机测试。Y 最大 5 mm，Z 取放 15 mm。  
These four sequences show the Stage40 local run, with 5 mm Y travel and a 15 mm Z lift.

| 中文工单回放 | English order replay |
| --- | --- |
| [![中文回放](../media/order-zh.gif)](../replay.html) | [![Recorded steps](../media/order-en.gif)](../replay.html) |

## 02　WinCC 与传送带 / Screens and conveyors

| 首页 / Home | 最终双带页 / Final conveyor page |
| --- | --- |
| ![Home](../media/stills/hmi-home.jpg) | ![Conveyors](../media/stills/hmi-belts.jpg) |
| **入库 / Storage** | **出库 / Retrieval** |
| ![Storage](../media/stills/hmi-in.jpg) | ![Retrieval](../media/stills/hmi-out.jpg) |

[手动画面 / Manual](../media/stills/hmi-manual.jpg) · [硬件 / Hardware](../media/stills/compile-hardware.jpg) · [PLC](../media/stills/compile-plc.jpg) · [面板 / Panel](../media/stills/compile-panel.jpg) · [WinCC](../media/stills/compile-wincc.jpg)

| 01 | 12 | 21 |
| --- | --- | --- |
| ![Belt 01](../media/stills/belts-01.png) | ![Belt 12](../media/stills/belts-12.png) | ![Belt 21](../media/stills/belts-21.png) |

[双带标线与托盘位移 / Measured marker and tray motion](../evidence/loopback/belts.csv)

## 03　S05 短行程 / Early short-stroke study

[![S05 短行程片 / Short-stroke film](../media/stills/s05.jpg)](../media/s05-short.mp4)

| 出库 / Retrieval | 入库 / Storage |
| --- | --- |
| [![S05 to FF01](../media/s05-out.gif)](../media/s05-retrieval.mp4) | [![FF05 to S05](../media/s05-in.gif)](../media/s05-storage.mp4) |

[![货叉交接 / Fork close-up](../media/fork.gif)](../media/handoff.mp4)

| 片名 / Film | 时长 / Length | 观察重点 / Focus |
| --- | ---: | --- |
| [主片 / Complete film](../media/s05-short.mp4) | 02:32 | 0 → 5 → 0 mm |
| [全景 / Cell overview](../media/overview.mp4) | 00:14 | 货架、堆垛机、双带 / Rack, crane, belts |
| [Y 轴 / Y axis](../media/axis-y.mp4) | 00:23 | 小行程与实时读数 / Short stroke and readout |
| [自动出库 / Retrieval](../media/s05-retrieval.mp4) | 00:32 | S05 → FF01 |
| [自动入库 / Storage](../media/s05-storage.mp4) | 00:32 | FF05 → S05 |
| [抓放 / Fork close-up](../media/handoff.mp4) | 00:20 | 附着与释放 / Attach and release |
| [早期异常演示 / Early gating trial](../media/early-gating.mp4) | 00:17 | 旧版断线与抑制逻辑，仅作演进记录 / Historical behavior only |

## 04　S15 全行程 / Earlier full-stroke study

[![S15 组员模型 / Teammate's S15 study](../media/s15-out.gif)](../media/s15-full.mp4)

这里的 S15 是早期组员模型。货架对中约 184 mm，FF01 放盘约 178 mm。它把货叉和接触面的相对位置拍得更清楚。Stage40 并未沿用这组伸叉参数。  
This earlier teammate study aligns at about 184 mm and places at FF01 at about 178 mm. It makes contact geometry easier to see. These travel values apply to this film only.

| [全景 / Panorama](../media/stills/panorama.jpg) | [俯视 / Overview](../media/stills/s15.jpg) |
| --- | --- |
| ![Panorama](../media/stills/panorama.jpg) | ![Overview](../media/stills/s15.jpg) |
| **托举 / Lift** | **转运 / Carry** |
| ![Grip](../media/stills/grip.jpg) | ![Carry](../media/stills/carry.jpg) |
| **释放 / Release** | **入库 / Return** |
| ![Release](../media/stills/release.jpg) | ![Return](../media/stills/return.jpg) |

[空叉缩回 / Fork withdrawal](../media/stills/withdraw.jpg)

| 片名 / Film | 时长 / Length |
| --- | ---: |
| [主片 / Complete film](../media/s15-full.mp4) | 02:09.7 |
| [抓放特写 / Pick and place](../media/s15-handoff.mp4) | 01:18.9 |
| [全行程 / Full Y stroke](../media/s15-stroke.mp4) | 00:53 |

## 05　收录范围 / Inventory scope

2026 年 12 月 21 日的本机盘点选入 195 条图片记录，按文件内容去重后是 191 份。19 个视频文件含 2 部主片、8 段分镜、4 个视口原录、3 个制作过程文件与 2 份教学参考。本仓库保存了 10 个成片或分镜浏览副本。两部主片与分镜内容有重叠。原始录屏、成千上万张逐帧素材和教学参考视频留在原工程内。两段后续补充的现场录像另计，各抽取一张静帧和一个 GIF。

The December 21, 2026 inventory contained 195 curated image records with 191 distinct contents. Its 19 video files comprised two finished films, eight segments, four raw captures, three production intermediates and two teaching references. The ten viewing copies here include overlapping material. Raw footage, frame sequences and teaching references remain with the original projects. The two on-site recordings were added separately after that inventory. Each contributes one still and one GIF.
