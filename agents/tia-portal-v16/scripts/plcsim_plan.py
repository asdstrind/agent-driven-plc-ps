"""Prepare offline test steps and verify operator-recorded PLCSIM diagnostics."""
import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parents[1] / "examples/two-motor"
TARGET = "MotorPLC"


@dataclass(frozen=True)
class Step:
    name: str
    signals: tuple
    expected: dict
    window_ms: tuple = (200, None)
    continuous: bool = False


def stage(name, inputs="", state=0, count=None, delay=None, window=(200, None), continuous=False):
    expected = {"StateCode": state, "Running": state in (10, 20, 30),
                "Motor2Running": state == 30, "FaultLatched": state == 90}
    for field, value in (("Count", count), ("DelayElapsedMs", delay)):
        if value is not None:
            expected[field] = value
    return Step(name, tuple(inputs.split()), expected, window, continuous)


START = "StartPB"
FEEDBACK = "Motor1Feedback"
WORK = "Workpiece"
CASE_ROWS = {
    "T01": [stage("idle", count=0, delay=0)],
    "T02": [stage("start", START, 10), stage("release", state=10, delay=0)],
    "T03": [stage("time-before", FEEDBACK, 20, window=(300, 2700)),
            stage("time-after", FEEDBACK, 30, delay=3000, window=(3200, None))],
    "T04": [stage("drop-feedback", state=10, delay=0),
            stage("restore-feedback", FEEDBACK, 30, delay=3000, window=(3200, None))],
    "T05": [stage("simultaneous", f"{START} StopPB {FEEDBACK}", 0, delay=0),
            stage("release-only-stop", f"{START} {FEEDBACK}", 0, delay=0, continuous=True)],
    "T06": [stage("release-start"), stage("new-start", START, 10, delay=0),
            stage("feedback-after-restart", FEEDBACK, 30, delay=3000, window=(3200, None))],
    "T07": [stage("fault-m1", f"Motor1Fault {FEEDBACK}", 90),
            stage("remove-m1", state=90), stage("clear", "FaultReset"),
            stage("restart", START, 10),
            stage("feedback-before-m2-fault", FEEDBACK, 30, delay=3000, window=(3200, None)),
            stage("fault-m2", f"Motor2Fault {FEEDBACK}", 90),
            stage("remove-m2", state=90)],
    "T08": [stage("fault-before-reset", "Motor1Fault", 90),
            stage("active-fault-with-reset", "Motor1Fault FaultReset", 90, continuous=True),
            stage("release", state=90), stage("reset-with-start", f"FaultReset {START}"),
            stage("release-reset-and-start"),
            stage("separate-start", START, 10)],
    "T09": [stage("first-edge", f"{WORK} {FEEDBACK}", 30, count=1),
            stage("hold-high", f"{WORK} {FEEDBACK}", 30, count=1, window=(2000, None), continuous=True),
            stage("release", FEEDBACK, 30, count=1), stage("next-edge", f"{WORK} {FEEDBACK}", 30, count=2)],
    "T10": [
        step for count in range(3, 6)
        for step in (stage(f"low-{count}", FEEDBACK, 30, count=count - 1),
                     stage(f"high-{count}", f"{WORK} {FEEDBACK}", 50 if count == 5 else 30, count=count))
    ],
    "T11": [stage("new-start-blocked", START, 50, count=5), stage("count-reset", "CountReset", count=0),
            stage("restart-after-reset", START, 10, count=0)],
    "T12": [stage("reset-with-sensor-high", f"CountReset {WORK}", count=0, continuous=True),
            stage("restart-with-sensor-high", f"{START} {WORK}", 10, count=0, continuous=True),
            stage("sensor-low", state=10, count=0),
            stage("genuine-next-edge", WORK, 10, count=1)],
    "T13": [stage("reset-request-running", "CountReset", 10, count=1)],
}


def read_bits(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return {row["name"]: int(row["address"][-1]) for row in csv.DictReader(stream)
                if row["address"].startswith("%I0.") and row["dataType"] == "Bool"}


def make_plan(cases, bits):
    rows = []
    for case in cases:
        for step in CASE_ROWS[case]:
            mask = sum(1 << bits[signal] for signal in step.signals)
            expected = {**step.expected, "BatchDone": step.expected["StateCode"] == 50}
            rows.append({"step": f"{case}/{step.name}", "inputs_high": list(step.signals),
                         "input_byte": f"16#{mask:02X}", "expected": expected,
                         "read_window_ms": list(step.window_ms),
                         "continuous_input_required": step.continuous})
    return {"project": "PLC_Functional_Test_V16.ap16", "device": TARGET, "route": "local-PLCSIM-only",
            "address": "%IB0:P", "steps": rows}


def observations_report(plan, observations):
    reports = []
    seen = {}
    for observation in observations:
        key = observation["step"]
        if key in seen:
            raise ValueError(f"Duplicate observation for {key}")
        seen[key] = observation
    unknown = set(seen).difference(step["step"] for step in plan["steps"])
    if unknown:
        raise ValueError(f"Unknown observations: {sorted(unknown)}")
    for step in plan["steps"]:
        name = step["step"]
        found = seen.get(name)
        if found is None:
            reports.append({"step": name, "result": "unobserved"})
            continue
        evidence = Path(found["evidence"]).resolve(strict=True)
        if not evidence.is_file() or not evidence.is_relative_to(Path(r"D:\PLC").resolve()):
            raise ValueError(f"Evidence must name a local file under D:/PLC: {evidence}")
        if found.get("input_byte") != step["input_byte"]:
            raise ValueError(f"{name}: observed input byte does not match the plan")
        values = found["values"]
        diffs = {key: {"expected": value, "observed": values.get(key)}
                 for key, value in step["expected"].items()
                 if type(values.get(key)) is not type(value) or values[key] != value}
        low, high = step["read_window_ms"]
        time_ms = found.get("time_ms")
        if high is not None or low != 200 or time_ms is not None:
            if type(time_ms) is not int or time_ms < low or (high is not None and time_ms > high):
                diffs["time_ms"] = {"expected": [low, high], "observed": time_ms}
        if step["continuous_input_required"] and found.get("continuous_input_verified") is not True:
            diffs["continuous_input_verified"] = {"expected": True, "observed": found.get("continuous_input_verified")}
        reports.append({"step": name, "result": "mismatch" if diffs else "matched-observation",
                        "evidence": str(evidence), "differences": diffs})
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "verify"))
    parser.add_argument("--case", nargs="+", choices=tuple(CASE_ROWS), default=list(CASE_ROWS))
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    plan = make_plan(args.case, read_bits(CASE_DIR / "tags.csv"))
    if args.mode == "verify":
        if args.observations is None:
            parser.error("verify requires --observations")
        result = observations_report(plan, json.loads(args.observations.read_text(encoding="utf-8-sig")))
    else:
        result = plan
    data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as file:
            file.write(data)
    else:
        print(data, end="")
    if args.mode == "verify" and any(row["result"] != "matched-observation" for row in result):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
