[简体中文](README.md) · **English**　 · 　[Development](docs/development.en.md) · [MCP & skills](docs/credits.en.md) · [Gallery](docs/gallery.en.md) · [Projects](projects/README.en.md) · [Reproduction](docs/reproduce.en.md) · [Licensing](LICENSING.en.md)

# Fully agent-driven PLC and Process Simulate development

**How we used an agent to develop a 16-slot warehouse, from reading an existing engineering project to commissioning the physical cell and its digital twin.**

| [Horizontal travel · 03:56](media/field/side.mp4) | [Descent · 03:32](media/field/front.mp4) |
| --- | --- |
| [![PS on the left and the stacker crane travelling along the rail on the right](media/field/side.gif)](media/field/side.mp4) | [![The fork descends above a laptop displaying the PS model](media/field/front.gif)](media/field/front.mp4) |

*On-site commissioning at 8× speed. Click either preview for the full silent recording at normal speed. The [gallery](docs/gallery.en.md) has timestamps and simulation views.*

| Control | Digital twin | Interface | Local verification |
| --- | --- | --- | --- |
| TIA Portal V16 · S7-1500 · WinCC | Process Simulate 16.0 | OPC UA · 22 published values + 4 diagnostics | **32 / 32** routes · 8,082 samples |

“Fully agent-driven” describes the development workflow. Codex read the reference material, wrote code and configuration scripts, called MCP tools, inspected native projects, checked geometry and analyzed failed runs. People defined the process, checked physical directions, operated the equipment and accepted the result. At runtime, the PLC executes the control program and PS follows its signals. Motion does not require an LLM.

**The operator confirmed four functions on site** — manual control, automatic storage and retrieval, independent conveyors and synchronized operation of the physical cell and its twin. Both recordings show the machine and PS in the same frame so you can compare travel directions. The **32 / 32** result comes from the local loopback. No per-route field log was supplied.

## Follow a loaded pallet

Follow the nine colored blocks on `YL_2` from S02 to FF01. A separate order takes the same pallet from FF05 back to S02. Both runs come from the Stage40 local loopback. The Y axis tracks **0–5 mm at 1∶1** and the lift is **15 mm**.

| [Retrieval · S02 → FF01](media/stage40/retrieval.mp4) | [Storage · FF05 → S02](media/stage40/storage.mp4) |
| --- | --- |
| [![S02 to FF01](media/stage40/retrieval.gif)](media/stage40/retrieval.mp4) | [![FF05 to S02](media/stage40/storage.gif)](media/stage40/storage.mp4) |

*The 2× GIFs link to two videos. Each pairs three native PS16 stills on the left with an animated trace of the recorded pallet center on the right. The joint readings below follow the trace. The first still previews step 05 until its timestamp.*

### Match each capture to the recorded event

PS picked the pallet at step 3 and released it at step 9. The [native stills](docs/gallery.en.md) show steps 5, 7 and 10. Check the [event log](evidence/loopback/events.csv) and [raw samples](evidence/loopback/recording.zip) separately.

Open order 1 in [routes.csv](evidence/loopback/routes.csv) and steps 0–13 in [positions.csv](evidence/loopback/positions.csv). The pick occurs at X, Y, Z = 265, 5, 545 mm. Z rises to 560 mm and the fork retracts before the carriage travels. At FF01 the fork lowers 15 mm and releases `YL_2`. The 0.0002 mm placement discrepancy is a virtual measurement. It says nothing about machine precision.

[![Open the interactive offline order viewer](media/order-en.gif)](replay.html#en)

*The 14 recorded steps of order 1. [Download the offline viewer](replay.html#en) to inspect the other 31 orders.*

## From the first build to commissioning

| Milestone | Engineering question | Inspect |
| --- | --- | --- |
| Connect the tools | Can the agent import, compile and read back a small two-motor project? | [TIA skill](agents/tia-portal-v16/SKILL.en.md) · [Example](agents/tia-portal-v16/examples/two-motor/workflow.en.md) |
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
| [Automation Engineering Workbench v3.3.0](https://github.com/asckye/automation-engineering-workbench/tree/v3.3.0) | The [`tia-portal-v16` project skill](agents/tia-portal-v16/SKILL.en.md) with 11 scripts, six references, three templates and an example, plus five Openness utilities |
| [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a) | [`ps16-mcp-compat`](agents/ps16/compat-README.en.md) host and bridge changes. Discovery grew from 5 to 71 tools across two local revisions. The routine read-only profile exposes 24. |
| Native PLC and PS execution | [26-signal contract](src/plc/PLC_PS_26点.csv), axis mapping, belts, virtual transfers, a local test server and trace verification |

[Attribution and call counts](docs/credits.en.md) separate the upstream assets, observed calls and project additions.

## Download and check

- **[Field PLC · Stage40_Twin.zip](projects/plc/Stage40_Twin.zip)**　Extract the complete archive and open `Stage40_Twin/Stage40_Twin.ap16`. The archive preserves 89 files and the project tree.
- **[Field PS · Warehouse40_PLC.psz](projects/ps/Warehouse40_PLC.psz)**　Download the original study. [Project notes and checksums](projects/README.en.md) also identify the separate loopback study.
- **[Interactive offline replay](replay.html#en)**　Download the HTML file and open it locally. Switch languages, choose a slot and direction, then scrub the recorded steps to compare simulated PLC positions and measured PS joints. No device connection.

Run this command from the repository root with Python 3.10 or newer. It verifies the two field artifacts and regenerates five tables from the [sanitized loopback traces](evidence/loopback/recording.zip). No Siemens software is needed for this check.

```sh
python verify.py
```

[Reproduction and build notes](docs/reproduce.en.md) · [More images, GIFs and videos](docs/gallery.en.md) · [Scope and attribution](docs/credits.en.md)

This repository supports study and offline verification. The field projects contain device configurations. A qualified lab operator must review the cell and safety conditions before use. Check permissions separately before redistributing native projects, course materials, teammate models or site footage.

## License

The project's original code and documentation text use the [MIT License](LICENSE). Upstream MCP servers, skills and dependencies retain their own terms and credits. Native PLC and PS projects, teammate models, test data and media require separate permission. See [license scope](LICENSING.en.md).
