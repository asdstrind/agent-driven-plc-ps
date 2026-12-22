"""Generate the two-motor example's V16 SimaticML. Requires only Python."""
import argparse
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from lad_builder import Block, FLGNET, INTERFACE, Network, add  # noqa: E402


INPUTS = [
    ("Start", "StartPB"), ("Stop", "StopPB"),
    ("Fault1", "Motor1Fault"), ("Fault2", "Motor2Fault"),
    ("ResetFault", "FaultReset"), ("ResetCount", "CountReset"),
    ("Workpiece", "Workpiece"), ("Motor1Feedback", "Motor1Feedback"),
]
OUTPUTS = [
    ("Motor1", "Bool", "Motor1Cmd"), ("Motor2", "Bool", "Motor2Cmd"),
    ("FaultLatched", "Bool", None), ("BatchDone", "Bool", None),
    ("Count", "Int", None), ("DelayElapsed", "Time", None),
]


def generate(destination, delay_seconds=3, batch_size=5):
    if not 1 <= delay_seconds <= 2147483 or not 1 <= batch_size <= 32767:
        raise ValueError("TON PT must fit Time and CTU PV must fit positive Int")
    fb = Block("FB", "FB_Sequence", 110, [
        ("Input", [(name, "Bool") for name, _ in INPUTS]),
        ("Output", [(name, datatype) for name, datatype, _ in OUTPUTS]),
        ("InOut", []),
        ("Static", [
            ("StartPrevious", "Bool"), ("WorkpiecePrevious", "Bool"),
            ("RunLatch", "Bool"), ("Delay", "TON_TIME"), ("Counter", "CTU_INT"),
        ]),
        ("Temp", [(name, "Bool") for name in ("StartPulse", "WorkpiecePulse", "CountResetAllowed", "DelayDone")]),
        ("Constant", []),
    ])
    fb.network("Latch faults, with raw faults taking priority").rung(
        "FaultLatched", ("Fault1",), ("Fault2",), ("FaultLatched", "!ResetFault"))
    fb.rising_edge(
        "Start", "StartPrevious", "StartPulse",
        edge_title="Compute start press edge",
        track_title="Track start button every scan",
    )
    fb.network("Count only a raw rising edge while running").rung(
        "WorkpiecePulse", ("Workpiece", "!WorkpiecePrevious", "RunLatch", "!Stop", "!FaultLatched", "!BatchDone"))
    fb.network("Track sensor even while stopped").rung("WorkpiecePrevious", ("Workpiece",))
    fb.network("Reset count only while stopped").rung("CountResetAllowed", ("ResetCount", "!RunLatch"))
    count_title = "Count to five before calculating the outputs" if batch_size == 5 else f"Count to {batch_size} before calculating outputs"
    fb.network(count_title).ctu(
        "Counter", batch_size, [("WorkpiecePulse",)], [("CountResetAllowed",)], "BatchDone", cv="Count"
    )
    permit = ("!Stop", "!FaultLatched", "!BatchDone")
    fb.network("Seal in run, with stop, fault and batch complete taking priority").rung(
        "RunLatch", (*permit, "RunLatch"), (*permit, "!ResetFault", "!ResetCount", "StartPulse"))
    fb.network("Motor 1 command").rung("Motor1", ("RunLatch",))
    delay_title = "Delay three seconds from motor 1 run confirmation" if delay_seconds == 3 else f"Delay {delay_seconds} s from motor 1 run confirmation"
    fb.network(delay_title).ton(
        "Delay", f"T#{delay_seconds}s", [("Motor1", "Motor1Feedback")], "DelayDone", et="DelayElapsed"
    )
    fb.network("Motor 2 requires motor 1 command, feedback and delay").rung(
        "Motor2", ("Motor1", "Motor1Feedback", "DelayDone"))
    fb.save(destination / "FB_Sequence.xml")

    ob = Block("OB", "Main", 1, [("Input", []), ("Temp", []), ("Constant", [])], ob=True)
    ob.network("Scan motor sequence").call(
        "FB_Sequence", "FB", "DB_Sequence", [(name, "Bool", tag) for name, tag in INPUTS], OUTPUTS)
    ob.network("Publish diagnostics from this scan").call("FC_Diagnostics", "FC")
    ob.save(destination / "Main.xml")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="New directory for generated FB_Sequence.xml and Main.xml")
    parser.add_argument("--delay-seconds", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.delay_seconds <= 2147483 or not 1 <= args.batch_size <= 32767:
        parser.error("use delay 1..2147483 seconds, count 1..32767")
    args.output_dir.mkdir(parents=True)
    generate(args.output_dir, args.delay_seconds, args.batch_size)
