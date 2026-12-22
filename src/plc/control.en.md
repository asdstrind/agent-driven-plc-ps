[简体中文](模型与控制说明.md) · **English**　 · 　[Home](../../README.en.md) · [Projects](../../projects/README.en.md) · [Reproduction](../../docs/reproduce.en.md)

# Model, interface and control program

## Motion and conveyor control

- OB1 keeps the first seven axis and sequence networks. Network 8 calls FC7 for the conveyors. Network 9 always calls FC9 for the twin. FC7 alone controls the four Q outputs. DB14 keeps 15 fields for the two sets of buttons, directions, labels, button release and screen return. Stopper controls were removed from the PLC and HMI. PS retains the mechanical parts with their earlier behavior disabled.
- FF01 uses %Q2.0 and %Q2.1. FF05 uses %Q2.4 and %Q2.5. The direction command latches. A reversal request first cancels the current direction. The design expects release, verified standstill and a second request. Emergency stop and a received return request cancel both conveyor commands. Displayed text indicates direction commands only. During communication loss the PLC may never receive an HMI stop or return request.
- FC7 is independent of axis status, zeroing, operating mode, orders and PS feedback. FC9 writes 22 M-area values. The four PS diagnostics do not gate motion. Stage39 enable logic, emergency stop, limits, mutual exclusion, technology objects and automatic speeds carry over. The twin adds no peripheral acknowledgement, simulated sensor, stock or communication permissive.

## Why the fork travels 5 mm

1. `PlcPosX/Y/Z` come from `ActualPosition`. `EnableX/Y/Z` report MC_POWER.Status. `TargetPos` is the model tracking target derived from measured positions. The automatic order has its own destination coordinates. `ActualPos` comes from the PS joint sensors. `PS_Y5` means j3 is strictly between 4.8 and 5.2 mm.
2. Rightward X increases j1 and decreases world X. Extension increases j3 and decreases world Y. Upward Z increases both j2 and world Z. Vector order is X, Y, Z or j1, j3, j2. `TargetPosY := PlcPosY` preserves travel without gain or stroke compensation. The historical limit rejects out-of-range data. Normal extension is 5 mm.
3. X and Z use continuous piecewise conversion from the low positions in the [slot calibration table](16库位与两端标定.csv). S12 has j1 of 845.61 mm. S15 has a low j2 of 164.63945 mm. The lift remains linear over 15 mm. Origin readings in PS are 10, 0 and 10.502 mm. PS has tracking speed limits. The physical automatic settings are 10, 5 and 10 mm/s.
4. Tracking follows actual position during manual operation, deceleration and automatic motion. Enable is displayed separately so deceleration remains visible after disable. Targets outside the usable joint range are rejected. Check machine and PS ranges and home references separately.

## Virtual transfer and rejection rules

| Phase | Condition and action |
| --- | --- |
| Accept | InInit or OutInit increments `JobId`. Lock `JobKind`, `JobSlot`, source and destination. Storage runs from FF05 to the rack, retrieval from the rack to FF01. |
| Pick | Require ToGrip at the end of step 3 or in step 4. PLC Y must be 5 ± 0.20 mm and X within 0.5 mm of pickup. PS checks targets, measured joints and station with j3 at 5 ± 0.06 mm. Require exactly one pallet within 1 mm of the specified bottom center and a free destination. |
| Attach | Parent the tray to the fork TCPF, keeping its world pose, then ease it onto the fork in about 0.34 s. It is seated by step 5. All nine blocks maintain their offsets. |
| Carry | Follow measured PS joints in steps 5–7. Start the virtual forward transfer only after extension above the destination in step 8. |
| Place | At the low position in step 9 or in step 10 require ToRelease, previous extension at the correct station, completed forward movement and a free target. Detach and align the tray bottom center. |
| Fault | After 1.25 s without a new frame, virtual transfers and marker updates pause. Native axes may still reach the last valid target. Loaded aborts, backward steps, wrong orders and missed windows log REJECT. Check the load before reopening the initial study. |

The only trays are YL_2, YL_6, CP_15 and CP_7. Nine blocks follow YL_2 at S02. If FF05 is empty for the next storage order and both belts are stopped, staging prefers the free tray just delivered to FF01. Another free belt tray may also be used. STAGE_BEGIN and STAGE_END identify this simulation-only replenishment. The system neither creates trays nor borrows them from neighboring slots. Empty sources and full destinations restrict the order sequence. Virtual transfers and replenishment provide no evidence of physical gripping, collision clearance, load capacity or inventory.

## Conveyor display

Each belt has four temporary markers. Blue indicates outward FF01 motion and green indicates inward FF05 motion. Nominal display speed is 115 mm/s with opposite sign in reverse. Identical direction bits mean stopped. Free pallets move within the usable belt area until a boundary or another pallet blocks them. Markers may continue to indicate direction. Validate actual motor direction, speed and protections independently. The model excludes stopper sequencing, RFID, stock control and advanced conveyor sequences.

## Development and verification

The original delivery used `02_PS16` with a compiled extension. This repository contains the [source](../ps16/src) and [reproduction instructions](../../docs/reproduce.en.md).

- `Study.cs` binds joints and belt markers, `Transfer.cs` handles virtual transfers, `Run.cs` collects readings and events, and `Readout.cs` displays them. A dedicated PS16 working copy loads the extension. The original installation stays unchanged. `Stage40.xml` is an optional command description.
- `Build-Stage40.ps1` builds into a new directory against the matching PS16 SDK with PowerShell 7. The geometry fixture in `tests/fixture.tsv` needs neither PS nor equipment. Rebuilds can change module identifiers.
- `lab/protocol.py` calculates the 22 published values. `demo.py` generates jobs. `server.py` listens on 127.0.0.1. An external client supplies four PS diagnostics. The original Stage34 dependency set used a local change to asyncua 1.1.8 in `server/uaprocessor.py` to prevent a session cleanup task from awaiting itself.
- Run `python verify.py` at the repository root to analyze all 32 recorded routes offline. The original `Check.py` consumes the PS and OPC UA logs and a new output directory. The separate normal-speed run measured extension and lift from sampled motion without waiting at each step.
