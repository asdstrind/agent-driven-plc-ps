"""Exercise the LAD graph with an offline scan model for this specific example."""
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
NS = {"f": "http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"}
PORTS = {
    "Contact": ({"in", "operand"}, {"out"}),
    "Coil": ({"in"}, set()),
    "O": (set(), {"out"}),
    "CTU": ({"CU", "R", "PV"}, {"Q", "CV"}),
    "TON": ({"IN", "PT"}, {"Q", "ET"}),
}


def read_rung(graph, state, millis):
    parts = {part.get("UId"): part for part in graph.findall("f:Parts/f:Part", NS)}
    operands = {}
    for item in graph.findall("f:Parts/f:Access", NS):
        component = item.find("f:Symbol/f:Component", NS)
        if component is not None:
            operands[item.get("UId")] = ("variable", component.get("Name"))
        else:
            value = item.findtext("f:Constant/f:ConstantValue", namespaces=NS)
            operands[item.get("UId")] = ("literal", 1000 * int(value[2:-1]) if value.startswith("T#") else int(value))

    inputs = defaultdict(dict)
    writes = defaultdict(list)
    for wire in graph.findall("f:Wires/f:Wire", NS):
        pins = [(pin.get("UId"), pin.get("Name")) for pin in wire.findall("f:NameCon", NS)]
        driving = [pin for pin in pins if pin[1] in PORTS[parts[pin[0]].get("Name")][1]]
        identity = wire.find("f:IdentCon", NS)
        if driving:
            connection, = driving
            if identity is not None:
                scope, name = operands[identity.get("UId")]
                assert scope == "variable"
                writes[connection].append(name)
        elif wire.find("f:Powerrail", NS) is not None:
            connection = ("literal", True)
        elif identity is not None:
            connection = operands[identity.get("UId")]
        else:
            raise ValueError("Undriven wire in example")
        for uid, port in pins:
            if (uid, port) not in driving:
                assert port not in inputs[uid]
                inputs[uid][port] = connection

    values = {}
    pending = list(parts)
    while pending:
        ready = next((uid for uid in pending if all(
            source[0] in {"literal", "variable"} or source in values
            for source in inputs[uid].values()
        )), None)
        if ready is None:
            raise ValueError("Unexpected graph cycle or unbound instruction output")
        pending.remove(ready)
        part = parts[ready]
        kind = part.get("Name")
        pin_map = inputs[ready]
        out = {}

        def get(pin):
            source = pin_map[pin]
            if source[0] == "literal":
                return source[1]
            if source[0] == "variable":
                return state.get(source[1], False)
            return values[source]

        assert PORTS[kind][0] <= pin_map.keys()
        if kind == "Contact":
            inverted = part.find("f:Negated", NS) is not None
            out["out"] = get("in") and (bool(get("operand")) != inverted)
        elif kind == "Coil":
            scope, name = pin_map["operand"]
            assert scope == "variable"
            state[name] = bool(get("in"))
        elif kind == "O":
            assert int(part.findtext("f:TemplateValue", namespaces=NS)) == len(pin_map)
            out["out"] = any(get(pin) for pin in pin_map)
        else:
            instance = part.find("f:Instance/f:Component", NS).get("Name")
            if kind == "CTU":
                current, previous = state.get(instance, (0, False))
                level = bool(get("CU"))
                current = 0 if get("R") else current + int(level and not previous)
                state[instance] = (current, level)
                out = {"Q": current >= get("PV"), "CV": current}
            else:
                elapsed = min(state.get(instance, 0) + millis, get("PT")) if get("IN") else 0
                state[instance] = elapsed
                out = {"Q": elapsed >= get("PT"), "ET": elapsed}
        for port, value in out.items():
            key = (ready, port)
            values[key] = value
            for name in writes[key]:
                state[name] = value


class Controller:
    def __init__(self, graphs):
        self.state = {}
        self.graphs = graphs

    def scan(self, millis=10, **changes):
        self.state.update(changes)
        for graph in self.graphs:
            read_rung(graph, self.state, millis)

    def expect(self, **expected):
        for signal, value in expected.items():
            assert self.state[signal] == value, (signal, self.state[signal], value)


def run(graphs):
    c = Controller(graphs)
    c.scan()
    c.expect(Motor1=False, Motor2=False, Count=0)
    c.scan(Start=True)
    c.scan(Start=False, millis=4000)
    c.expect(Motor1=True, Motor2=False, DelayElapsed=0)
    c.scan(Motor1Feedback=True, millis=2999)
    c.expect(Motor2=False)
    c.scan(millis=1)
    c.expect(Motor2=True, DelayElapsed=3000)
    c.scan(Motor1Feedback=False)
    c.expect(Motor1=True, Motor2=False, DelayElapsed=0)
    c.scan(Stop=True, Start=True, Motor1Feedback=True)
    c.expect(Motor1=False, Motor2=False)
    c.scan(Stop=False)
    c.expect(Motor1=False)
    c.scan(Start=False)
    c.scan(Start=True)
    c.expect(Motor1=True)
    print("PASS start, seal-in, 2999/3000 ms, feedback loss, stop priority and new start edge")

    for fault in ("Fault1", "Fault2"):
        c.scan(Start=False, **{fault: True})
        c.expect(Motor1=False, Motor2=False, FaultLatched=True)
        c.scan(ResetFault=True)
        c.expect(FaultLatched=True)
        c.scan(ResetFault=False, **{fault: False})
        c.expect(FaultLatched=True)
        c.scan(ResetFault=True, Start=True)
        c.expect(FaultLatched=False, Motor1=False)
        c.scan(ResetFault=False, Start=False)
        c.scan(Start=True, millis=3000)
        c.expect(Motor1=True, Motor2=True)
    print("PASS both fault inputs, latch, active-fault reset rejection and restart")

    c.scan(Workpiece=True)
    c.expect(Count=1)
    c.scan(Workpiece=True, millis=4000)
    c.scan(ResetCount=True)
    c.expect(Count=1, Motor1=True)
    c.scan(ResetCount=False)
    for count in range(2, 6):
        c.scan(Workpiece=False)
        c.scan(Workpiece=True)
        c.expect(Count=count, BatchDone=count == 5, Motor1=count < 5, Motor2=count < 5)
    c.scan(Start=False)
    c.scan(Start=True)
    c.expect(Motor1=False, Count=5)
    c.scan(Start=False, ResetCount=True)
    c.expect(BatchDone=False, Count=0, Motor1=False, DelayElapsed=0)
    c.scan(ResetCount=False, Start=True)
    c.scan()
    c.expect(Motor1=True, Count=0, Motor2=False)
    c.scan(Workpiece=False)
    c.scan(Workpiece=True)
    c.expect(Count=1)
    print("PASS count to five, held-high, reset while running blocked, fresh batch and no false edge")


def main():
    graphs = ET.parse(ROOT / "FB_Sequence.xml").findall(".//f:FlgNet", NS)
    assert len(graphs) == 11
    calls = ET.parse(ROOT / "Main.xml").findall(".//f:CallInfo", NS)
    assert [(call.get("Name"), call.get("BlockType")) for call in calls] == [
        ("FB_Sequence", "FB"), ("FC_Diagnostics", "FC")]
    assert calls[0].find("f:Instance/f:Component", NS).get("Name") == "DB_Sequence"
    run(graphs)
    print("PASS OB1 dependency order and FB instance reference")
    print("Offline graph model only. This does not run Siemens instructions or S7-PLCSIM.")


if __name__ == "__main__":
    main()
