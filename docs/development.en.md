[简体中文](development.zh.md) · **English**　 · 　[Home](../README.en.md) · [MCP & skills](credits.en.md) · [Gallery](gallery.en.md) · [Projects](../projects/README.en.md) · [Reproduction](reproduce.en.md) · [Licensing](../LICENSING.en.md)

# Following a pallet from the first build to commissioning

The first run that finished all 32 trajectories also reported interference on all 32. Later a PLC build compiled cleanly and still failed to enable on site. Those two failures changed how we worked with the agent. We began asking for the identity of the open project, the state it observed, the first failing step and the evidence that would settle the next test.

This account groups related milestones from the project records. Some simulation files carry a workstation date that differs from the development date. Stage numbers, order IDs and frame sequence establish the order of events. Task descriptions are retrospective summaries.

## 01　Get an agent-generated program into TIA

On November 24 we started with a two-motor example on a CPU 1214C. The warehouse retained its own S7-1500 configuration. The first access problem was mundane. Group membership had changed but the current user session still lacked the Openness permission. Signing in again and retrying the same project isolated the cause.

The [two-motor example](../agents/tia-portal-v16/examples/two-motor/workflow.en.md) became the first repeatable procedure. In a separate copy the agent prepared tags, generated LAD XML and SCL, imported blocks, compiled, exported and inspected them. Checking the power rail and TON timer ET pins caught structural errors before import. [PortalOffline.cs](../agents/tia-portal-v16/scripts/PortalOffline.cs) provided native operations for watch and force tables. The handover included steps and expected values for a human running PLCSIM.

| Question | Agent action | Evidence to look for |
| --- | --- | --- |
| Which copy will change? | Match Portal process ID, name and path | One intended project |
| Is the input valid for V16? | Validate XML and network structure | Validation output and import files |
| What did TIA accept? | Read the block list, tags and diagnostics | Native objects, warnings and errors |
| Did the edit persist? | Save, reopen and export | Matching tags and block contents |
| What does the equipment do? | Hand off to the operator for simulation and field checks | Observed response, failure conditions and corrections |

## 02　Reconstruct what the machine actually does

In late November we compared the instructor's project, device documentation, operation videos and HMI screens. The warehouse used a CPU 1511T, KTP700 Basic, V90 PN drives and a three-axis stacker crane. The MCP server could inspect the project tree and blocks. [HwConfig.cs](../agents/openness/HwConfig.cs) and [MotionConfig.cs](../agents/openness/MotionConfig.cs) helped inspect the device configuration and technology objects.

| PLC hardware | PLC software |
| --- | --- |
| ![Hardware build](../media/stills/compile-hardware.jpg) | ![PLC software build](../media/stills/compile-plc.jpg) |
| **Panel hardware** | **WinCC rebuild** |
| ![HMI hardware](../media/stills/compile-panel.jpg) | ![WinCC](../media/stills/compile-wincc.jpg) |

*These later Stage40 screenshots show the four separate checks we retained.*

The early December video showed the fork in two positions, in and out. An early interpretation treated Y as a two-state actuator. The operator clarified that Y was continuously positioned and the experiment deliberately limited travel to 5 mm. By Stage15 all three axes used absolute positioning. Positive X goes right, positive Y extends the fork and positive Z moves up. The final pick and place lift was 15 mm.

Multiplying the Y signal would have made the fork appear to reach deeper while misrepresenting its travel. We kept `TargetPosY := PlcPosY` and handled the visual gap explicitly in the virtual transfer. Compare the [Stage40 manual extension capture](../media/stills/manual-y5.png) with the [earlier full-stroke S15 model](../media/s15-full.mp4).

## 03　Read, move and reopen a PS16 study

The PS16 work started from [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a). A read-only profile identified the intended instance and study. A separate profile enabled controlled editing. We kept three checks distinct. Discovery established which methods the bridge exposed. Reading a pose demonstrated a live session. Saving, reopening and finding the same objects established persistence.

| Stage | Work | What we learned |
| --- | --- | --- |
| 16 | Reopen a standalone PSZ and inventory its scene | 20 components, 221 descendants, 39 frames and 18 early PLC signals |
| 17–18 | Test the 5 mm extension and CP_7 attachment, motion and release | Material identity and transforms could be checked separately from I/O |
| 19, 19.1, 19.2 | Try an 11-signal UA interface and isolate a TIA failure and external-connection issues | The first attempt left the end-to-end connection incomplete |
| 20, 20.1 | Record all paths, then repeat with strict checks | All 32 contained interference. Initial collisions blocked 16, occupancy checks rejected the other 16 |
| 21–22 | Isolate the conveyors and verify local readback | 789 samples in the belt trial. Earlier gating and reconnection behavior still had limits |
| 23–28 | Preserve a baseline and separate geometry, PLC and communications tests | Test calibration, contact and interactions between multiple pallets independently |
| 29–30 | Rework pickup and placement height and test loaded S02 | The native PS batch passed 32 routes with a 15 mm lift |
| 31–32 | Separate field candidate and simulation builds | Zero compile errors. PLCSIM and WinCC needed their own operating checks |

The early runs proved that the scene could reach poses. A completed transfer also required the correct pallet, a unique pickup candidate and a free destination. Later tests captured the rejection reason separately from motion completion.

## 04　A clean build meets the physical cell

At Stages35–36 the field project failed to enable. The reference project could enable on the same hardware. The operator supplied that comparison and corrected the X limit direction. The agent traced the selector, hardware emergency-stop state, enable request and program conditions against the drive state. Extra gating had blocked the intended path. The revision was specific to this teaching rig. Any other machine needs its own review of interlocks and safety.

**Stage37** separated manual operation. It restored jogging in six directions, enable, zeroing and position displays. The emergency stop remained on the hardware side. The operator checked the joint simulation using the [HMI generator](../development/stage37/hmi37.py) and [audit](../development/stage37/audit37.py) as engineering references.

| Manual screen | PS at Y = 5 mm |
| --- | --- |
| ![Stage37 manual](../media/stills/hmi-manual.jpg) | ![PS16 extension](../media/stills/manual-y5.png) |

**Stage38** turned one slot into two orders. [jobs38.py](../development/stage38/jobs38.py) validates the slot number on acceptance and resolves the row and column in a four-column rack. Storage goes from FF05 to a slot. Retrieval goes from the slot to FF01. Both share a station table and sequence. After 32 static route checks the operator confirmed S02 storage in PLCSIM and WinCC.

**Stage39** separated conveyor operation from the axes. Each belt accepts forward, reverse and stop commands. Conflicting direction commands are excluded. A request to reverse first clears the previous direction, and clearing an emergency stop does not restore the old command. We removed stopper controls that lacked physical addresses. Refer to the [final Stage40 page](../media/stills/hmi-belts.jpg) and [FC7](../src/plc/S40_Belts.scl). Blue and green markers in PS visualize belt direction. They do not measure physical speed.

## 05　Two input paths for Stage40

FC9 publishes **actual positions** so PS can reflect jogging, lifting, deceleration and stops. Sending the order destination directly would lose all intermediate motion. The PLC evaluates the axes and sequence, FC7 handles the two belts and FC9 publishes 22 values for the current scan.

```mermaid
flowchart TD
    H["WinCC input"] --> P["PLC axes and order"]
    H --> B["FC7 conveyors"]
    P --> F["FC9 positions and step"]
    B --> F
    F -->|"Field · 22 signals"| U["PS16 External Connection"]
    L["Local simulator"] -->|"Test · 22 signals"| U
    U --> J["PS joints j1 / j3 / j2"]
    U --> T["C# transfer and belts"]
    J --> T
    J --> D["4 diagnostic signals"]
```

The field endpoint and local server belong to separate studies. PS returns three joint readings and `PS_Y5` as diagnostics. PLC motion does not depend on these four feedback signals. See the [signal table](../src/plc/PLC_PS_26点.csv), [SCL](../src/plc/S40_Twin.scl) and [Study.cs](../src/ps16/src/Study.cs).

### Why two sets of coordinates?

PLC X, Y, Z map to PS j1, j3, j2 in that order. The [calibration table](../src/plc/16库位与两端标定.csv) covers 16 slots and two belt stations. At S02 the PLC low point has X = 265 and Z = 545 mm. The PS values are 274.18 and 555.1022 mm. The transform accounts for offsets, shelf levels and corrections at the far column. Y is passed through directly. Z preserves a 15 mm change from the low to high point.

| Steps | First order, S02 → FF01 | What to inspect |
| --- | --- | --- |
| 0–2 | Latch the order, travel and align low | Slot, direction and source agree |
| 3–4 | Extend, grip and lift | `ToGrip`, actual joints and a unique candidate agree. `YL_2` follows the fork |
| 5–7 | Retract, travel and align high | The attachment persists and the nine blocks keep their offsets |
| 8–10 | Extend, lower, release and retract | Step 8 aligns. Release waits for the low point |
| 11–13 | Return both axes and end the order | Empty fork, correct pallet at FF01 and complete events |

The [retrieval](../media/stage40/retrieval.mp4) and [storage](../media/stage40/storage.mp4) clips pair native stills from steps 5, 7 and 10 with the measured position trace. The grip and release events occur at steps 3 and 9.

[![Recorded order 1](../media/order-en.gif)](../replay.html#en)

*The preview displays each of 14 sampled steps for the same duration. The original test used simulated input at 22×. The preview does not represent machine cycle time.*

[Transfer.cs](../src/ps16/src/Transfer.cs) preserves the world pose while attaching the pallet to the fork frame, then eases it onto the fork. Pick requests have a window across steps 3–4. Release is possible at steps 9–10. More than 1.25 seconds without a new frame pauses virtual handoffs. A loaded abort, mismatched job or occupied target generates a rejection. These rules apply to the visualization. Physical safety remains a separate responsibility.

## 06　What passed, and where?

The model has four movable pallets. To cover every slot, the test stages an available pallet at an empty FF05 while the belts are stopped. The records show 16 pairs of `STAGE_BEGIN` and `STAGE_END`, 32 grips and 32 releases. Maximum recorded change in the nine block offsets was 0 mm. These tests assess virtual tracking. They cannot establish grip force, collision clearance or physical inventory.

| Evidence | What it supports |
| --- | --- |
| [Sanitized recording](../evidence/loopback/recording.zip) and [Check.py](../src/ps16/Check.py) | Recompute signal, station, sequence and pallet checks from 8,082 PS samples |
| [Orders](../evidence/loopback/routes.csv) and [positions](../evidence/loopback/positions.csv) | Each of 16 slots tested in both directions, with 14 steps per order and 448 rows |
| [Events](../evidence/loopback/events.csv) and [belts](../evidence/loopback/belts.csv) | Handoffs, staging, forward, reverse and stopped states |
| Six-order classroom test, S15 at 1× and a quick S02 round trip | Additional regressions overlapping the main batch |
| Operator report | Manual control, automatic storage and retrieval, both conveyors and the twin were commissioned on site |
| [Landscape](../media/field/side.mp4) and [portrait](../media/field/front.mp4) recordings | The hardware and its PS model move in the same frame. The footage does not quantify latency. No per-route field log was supplied |

The operator identified the final projects by their working paths. The [TIA directory](../projects/plc/Stage40_Twin.zip) and [field PS study](../projects/ps/Warehouse40_PLC.psz) are archived separately from the [loopback study](../src/ps16/Warehouse40.psz). During packaging we rebuilt the extension and recomputed the recorded results offline. We did not deploy to the PLC or operate the cell.

[Home](../README.en.md) · [Gallery](gallery.en.md) · [Attribution](credits.en.md) · [Reproduce](reproduce.en.md)
