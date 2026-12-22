[简体中文](gallery.md) · **English**　 · 　[Home](../README.en.md) · [Development](development.en.md) · [MCP & skills](credits.en.md) · [Projects](../projects/README.en.md) · [Reproduction](reproduce.en.md) · [Licensing](../LICENSING.en.md)

# Warehouse gallery

**36 stills · 7 GIFs · 7 MP4 files**

The gallery includes field recordings, engineering screenshots, PS captures and local loopback traces. GIFs are accelerated or step-based. The videos use H.264 and have no audio track. Click a title or preview and use **Download raw file** if the browser offers no player.

## On-site commissioning

| [Side view · 03:56](../media/field/side.mp4) | [Front view · 03:32](../media/field/front.mp4) |
| --- | --- |
| [![Horizontal travel](../media/field/side.gif)](../media/field/side.mp4) | [![Descent](../media/field/front.gif)](../media/field/front.mp4) |
| 00:07–00:47 · 8× | 02:35–03:15 · 8× |
| [![Model and rig](../media/field/side.jpg)](../media/field/side.jpg) | [![Front view](../media/field/front.jpg)](../media/field/front.jpg) |
| 02:55 · PS viewport | 01:40 · Rack and laptop |

In the landscape clip, compare the blue mast on the laptop at left with the crane travelling along the rail at right. In the portrait clip, watch the fork descend on the left side of the rack and compare it with the model below. Each clip has its own time base. Neither measures synchronization latency. The [order log](../evidence/loopback/routes.csv) comes from the local loopback.

## 01　Stage40 · Rack and axes

| [Retrieval · S02 → FF01](../media/stage40/retrieval.mp4) | [Storage · FF05 → S02](../media/stage40/storage.mp4) |
| --- | --- |
| [![S02 to FF01](../media/stage40/retrieval.gif)](../media/stage40/retrieval.mp4) | [![FF05 to S02](../media/stage40/storage.gif)](../media/stage40/storage.mp4) |

*The 2× GIFs link to two videos. Each pairs three native PS16 stills on the left with an animated trace of the recorded pallet center on the right. The joint readings below follow the trace. The first still previews step 05 until its timestamp.*

The clips cover steps 03–10 of jobs 1 and 2 in [20-all](../evidence/loopback/recording.zip). The 14.5 s retrieval uses 155 samples. The 15.8 s storage sequence uses 173. PS captures were taken at 25.55, 28.20 and 34.50 s for retrieval, then 49.55, 53.55 and 59.85 s for storage. Each video holds its last reading for an extra second. The right-hand icon shows position only. The trace cannot establish physical clearance. [Rendering source](../development/stage40/OrderFilm.cs)

![Initial cell](../media/stills/initial.png)

| Manual extension | Belt markers |
| --- | --- |
| ![Manual](../media/stills/manual-y5.png) | ![Belts](../media/stills/belts.png) |

| Order | 05 · Retract | 07 · Carry | 10 · Placed |
| --- | --- | --- | --- |
| S02 → FF01 | ![Retract](../media/stills/s02-pick.png) | ![Carry](../media/stills/s02-transfer.png) | ![Placed](../media/stills/s02-drop.png) |
| FF05 → S02 | ![Retract](../media/stills/s02-in-fork.png) | ![Carry](../media/stills/s02-in-travel.png) | ![Placed](../media/stills/s02-in.png) |
| S15 → FF01 | ![Retract](../media/stills/s15-out-fork.png) | ![Carry](../media/stills/s15-out-travel.png) | ![Placed](../media/stills/s15-out-placed.png) |
| FF05 → S15 | ![Retract](../media/stills/s15-in-fork.png) | ![Carry](../media/stills/s15-in.png) | ![Placed](../media/stills/s15-in-placed.png) |

These four sequences show the Stage40 local run, with 5 mm Y travel and a 15 mm Z lift.

[![Recorded order replay](../media/order-en.gif)](../replay.html#en)

## 02　Screens and conveyors

| Home | Final conveyor page |
| --- | --- |
| ![Home](../media/stills/hmi-home.jpg) | ![Conveyors](../media/stills/hmi-belts.jpg) |
| **Storage** | **Retrieval** |
| ![Storage](../media/stills/hmi-in.jpg) | ![Retrieval](../media/stills/hmi-out.jpg) |

[Manual](../media/stills/hmi-manual.jpg) · [Hardware](../media/stills/compile-hardware.jpg) · [PLC](../media/stills/compile-plc.jpg) · [Panel](../media/stills/compile-panel.jpg) · [WinCC](../media/stills/compile-wincc.jpg)

| 01 | 12 | 21 |
| --- | --- | --- |
| ![Belt 01](../media/stills/belts-01.png) | ![Belt 12](../media/stills/belts-12.png) | ![Belt 21](../media/stills/belts-21.png) |

[Measured marker and tray motion](../evidence/loopback/belts.csv)

## 03　Earlier full-stroke study

[![Teammate's S15 study](../media/s15-out.gif)](../media/s15-full.mp4)

This earlier teammate study aligns at about 184 mm and places at FF01 at about 178 mm. It makes contact geometry easier to see. These travel values apply to this film only.

| [Panorama](../media/stills/panorama.jpg) | [Overview](../media/stills/s15.jpg) |
| --- | --- |
| ![Panorama](../media/stills/panorama.jpg) | ![Overview](../media/stills/s15.jpg) |
| **Lift** | **Carry** |
| ![Grip](../media/stills/grip.jpg) | ![Carry](../media/stills/carry.jpg) |
| **Release** | **Return** |
| ![Release](../media/stills/release.jpg) | ![Return](../media/stills/return.jpg) |

[Fork withdrawal](../media/stills/withdraw.jpg)

| Film | Length |
| --- | ---: |
| [Complete film](../media/s15-full.mp4) | 02:09.7 |
| [Pick and place](../media/s15-handoff.mp4) | 01:18.9 |
| [Full Y stroke](../media/s15-stroke.mp4) | 00:53 |

## 04　Inventory scope

The December 21, 2026 inventory contained 195 curated image records with 191 distinct contents. Its 19 video files comprised two finished films, eight segments, four raw captures, three production intermediates and two teaching references. Three S15 videos remain from this set. We removed the early S05 film, segments, previews and cover because the load clipped through the model. Two new films and their GIFs use Stage40 captures and traces. Each of the two later field recordings contributes one still and one GIF.
