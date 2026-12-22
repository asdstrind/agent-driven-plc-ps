[简体中文](README.md) · **English**　　[Development log](docs/development.en.md) · [MCP & skills](docs/credits.en.md) · [Gallery](docs/gallery.md) · [Field projects](projects/README.md) · [MIT license scope](LICENSING.md#license-scope)

# Fully agent-driven PLC and Process Simulate development

**How we used an agent to develop a 16-slot warehouse, from reading an existing engineering project to commissioning the physical cell and its digital twin.**

| [Horizontal travel · 03:56](media/field/side.mp4) | [Descent · 03:32](media/field/front.mp4) |
| --- | --- |
| [![PS on the left and the stacker crane travelling along the rail on the right](media/field/side.gif)](media/field/side.mp4) | [![The fork descends above a laptop displaying the PS model](media/field/front.gif)](media/field/front.mp4) |

*On-site commissioning at 8× speed. Click either preview for the full silent recording at normal speed. The [gallery](docs/gallery.md) has timestamps and simulation views.*

| Control | Digital twin | Interface | Local verification |
| --- | --- | --- | --- |
| TIA Portal V16 · S7-1500 · WinCC | Process Simulate 16.0 | OPC UA · 22 published values + 4 diagnostics | **32 / 32** routes · 8,082 samples |

“Fully agent-driven” describes the development workflow. Codex read the reference material, wrote code and configuration scripts, called MCP tools, inspected native projects, checked geometry and analyzed failed runs. People defined the process, checked physical directions, operated the equipment and accepted the result. At runtime, the PLC executes the control program and PS follows its signals. Motion does not require an LLM.

**The operator confirmed four functions on site** — manual control, automatic storage and retrieval, independent conveyors and synchronized operation of the physical cell and its twin. Both recordings show the machine and PS in the same frame so you can compare travel directions. The **32 / 32** result comes from the local loopback. No per-route field log was supplied.

## Watch a pallet change hands

| [Retrieve S05 → FF01](media/s05-retrieval.mp4) | [Store FF05 → S05](media/s05-storage.mp4) |
| --- | --- |
| [![Short-stroke retrieval preview](media/s05-out.gif)](media/s05-retrieval.mp4) | [![Short-stroke storage preview](media/s05-in.gif)](media/s05-storage.mp4) |

These accelerated GIFs show an early S05 demonstration. Watch the **[short-stroke film · 02:32](media/s05-short.mp4)**, [Y travel from 0 to 5 mm and back](media/axis-y.mp4), or the [fork close-up](media/handoff.mp4). The [S15 film · 02:10](media/s15-full.mp4) uses a teammate's earlier full-stroke model. The field version tracks Y **1∶1 over 0–5 mm**.

### Check the first Stage40 order

Follow the nine colored blocks on the S02 pallet in the local loopback to match each PLC step with the PS joint motion and pallet transfer.

| 03 · Pick | 06 · Transfer | 09 · Place |
| --- | --- | --- |
| ![The fork takes YL_2](media/stills/s02-pick.png) | ![YL_2 travels toward FF01](media/stills/s02-transfer.png) | ![YL_2 reaches FF01](media/stills/s02-drop.png) |

Open order 1 in [routes.csv](evidence/loopback/routes.csv) and steps 0–13 in [positions.csv](evidence/loopback/positions.csv). The pick occurs at X, Y, Z = 265, 5, 545 mm. Z rises to 560 mm and the fork retracts before the carriage travels. At FF01 the fork lowers 15 mm and releases `YL_2`. The 0.0002 mm placement discrepancy is a virtual measurement. It says nothing about machine precision.

[![Open the interactive offline order viewer](media/order-en.gif)](replay.html)

*The 14 recorded steps of order 1. [Download the offline viewer](replay.html) to inspect the other 31 orders.*

## From the first build to commissioning

| Milestone | Engineering question | Inspect |
| --- | --- | --- |
| Connect the tools | Can the agent import, compile and read back a small two-motor project? | [TIA skill](agents/tia-portal-v16/SKILL.md) · [Example](agents/tia-portal-v16/examples/two-motor) |
| Reconstruct the cell | How do the reference project, video and three positioning axes agree? | [Openness helpers](agents/openness) · [Station calibration](src/plc/16库位与两端标定.csv) |
| Adapt PS16 | Can we observe poses, move joints, test collisions and map signals? | [Compatibility patch](agents/ps16/ps16-mcp-compat.patch) · [Tool catalog](evidence/mcp/ps16.csv) |
| Stage37 | Why did enabling fail on site after a clean compile? | [Manual HMI generator](development/stage37/hmi37.py) |
| Stage38 | Do both directions reach the intended station at each of 16 slots? | [GRAPH generator](development/stage38/graph38.py) · [Route checks](development/stage38/check_routes38.py) |
| Stage39 | How do two belts run independently? Unmapped stopper controls were removed. | [Final belt logic](src/plc/S40_Belts.scl) |
| Stage40 | When should the twin attach and release a pallet while tracking actual positions? | [PLC publisher](src/plc/S40_Twin.scl) · [Virtual handoff](src/ps16/src/Transfer.cs) |

[**Read the full development story →**](docs/development.en.md) Follow the early collisions, failed field enable, short Y stroke and nine-block payload test.

| Manual axes · Stage37 | Storage · Stage38 |
| --- | --- |
| ![Manual screen](media/stills/hmi-manual.jpg) | ![Inbound screen](media/stills/hmi-in.jpg) |
| **Retrieval · Stage38** | **Two conveyors · Stage40** |
| ![Outbound screen](media/stills/hmi-out.jpg) | ![Final conveyor screen](media/stills/hmi-belts.jpg) |

## What we added

| Starting point | Project contribution |
| --- | --- |
| [Automation Engineering Workbench v3.3.0](https://github.com/asckye/automation-engineering-workbench/tree/v3.3.0) | The [`tia-portal-v16` project skill](agents/tia-portal-v16) with 11 scripts, six references, three templates and an example, plus five Openness utilities |
| [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a) | [`ps16-mcp-compat`](agents/ps16) host and bridge changes. Discovery grew from 5 to 71 tools across two local revisions. The routine read-only profile exposes 24. |
| Native PLC and PS execution | [26-signal contract](src/plc/PLC_PS_26点.csv), axis mapping, belts, virtual transfers, a local test server and trace verification |

[Attribution and call counts](docs/credits.en.md) separate the upstream assets, observed calls and project additions.

## Download and check

- **[Field PLC · Stage40_Twin.zip](projects/plc/Stage40_Twin.zip)**　Extract the complete archive and open `Stage40_Twin/Stage40_Twin.ap16`. The archive preserves 89 files and the project tree.
- **[Field PS · Warehouse40_PLC.psz](projects/ps/Warehouse40_PLC.psz)**　Download the original study. [Project notes and checksums](projects/README.md) also identify the separate loopback study.
- **[Interactive offline replay](replay.html)**　Download the HTML file and open it locally. Switch languages, choose a slot and direction, then scrub the recorded steps to compare simulated PLC positions and measured PS joints. No device connection.

Run this command from the repository root with Python 3.10 or newer. It verifies the two field artifacts and regenerates five tables from the [sanitized loopback traces](evidence/loopback/recording.zip). No Siemens software is needed for this check.

```sh
python verify.py
```

[Reproduction and build notes](docs/reproduce.md) · [More images, GIFs and videos](docs/gallery.md) · [Scope and attribution](docs/credits.en.md)

This is a private release candidate. The field artifacts contain device configuration. A qualified lab operator must review the cell and safety conditions before use. Course materials, teammate assets and site-specific data still need review before publication.

## License

The project's original code and documentation text use the [MIT License](LICENSE). Upstream MCP servers, skills and dependencies retain their own terms and credits. Native PLC and PS projects, teammate models, test data and media require separate permission. See [license scope](LICENSING.md#license-scope).
