"""Check the compiled two-motor example's reopened V16 engineering exports."""
import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from generate_lad import INPUTS, OUTPUTS

HERE = Path(__file__).resolve().parent
BLOCKS = {"Main": ("OB", 1, "LAD"), "FB_Sequence": ("FB", 110, "LAD"),
          "FC_Diagnostics": ("FC", 1, "SCL"), "DB_Diagnostics": ("GlobalDB", 1, "DB"),
          "DB_Sequence": ("InstanceDB", 2, "DB")}


def expected(condition, error):
    if not condition:
        raise ValueError(error)


def attributes(item):
    return {row["name"]: row["value"] for row in item["attributes"]}


def load_xml(folder, name):
    return ET.parse(folder / f"{name}.xml").getroot()


def call_bindings(net, call):
    symbols = {}
    for access in net.findall("{*}Parts/{*}Access"):
        component = access.find("{*}Symbol/{*}Component")
        if component is not None:
            symbols[access.get("UId")] = component.get("Name")
    bindings = {}
    for wire in net.findall("{*}Wires/{*}Wire"):
        identity = wire.find("{*}IdentCon")
        for pin in wire.findall("{*}NameCon"):
            if pin.get("UId") != call.get("UId"):
                continue
            if identity is not None:
                bindings[pin.get("Name")] = symbols[identity.get("UId")]
            elif pin.get("Name") == "en":
                expected(wire.find("{*}Powerrail") is not None, "OB1 call is not tied to the rail")
                bindings["en"] = "rail"
    return bindings


def inspect(evidence, project):
    inventory = json.loads((evidence / "inventory.json").read_text(encoding="utf-8-sig"))
    item, = inventory["project"]["items"]
    settings = attributes(item)
    expected(Path(settings["Path"]).resolve() == project.resolve(), "Saved project identity differs")
    expected(settings["IsModified"] is False, "Reopened project was modified")
    expected(settings["IsSimulationDuringBlockCompilationEnabled"] is True, "Simulation compile disabled")
    items = inventory["blocks"]["items"]
    observed = {block["name"]: (block["typeName"], int(attributes(block)["Number"]), block["programmingLanguage"])
                for block in items if block["name"] in BLOCKS}
    expected(observed == BLOCKS, f"Block IDs/languages differ: {observed}")
    expected(all(block["isConsistent"] for block in items if block["name"] in BLOCKS), "Inconsistent PLC block")
    with (HERE / "tags.csv").open(newline="", encoding="utf-8") as stream:
        tags = {(row["name"], row["dataType"], row["address"]) for row in csv.DictReader(stream)}
    expected(tags == {(tag["Name"], tag["DataType"], tag["Value"]) for tag in inventory["tagDeclarations"]},
             "Saved I/O declarations differ")
    folder = evidence / "exported"
    networks = load_xml(folder, "Main").findall(".//{*}FlgNet")
    expected(len(networks) == 2, "Expected two OB1 networks")
    ctrl, = networks[0].findall("{*}Parts/{*}Call")
    diag, = networks[1].findall("{*}Parts/{*}Call")
    ctrl_info, diag_info = ctrl.find("{*}CallInfo"), diag.find("{*}CallInfo")
    expected(ctrl_info.get("Name") == "FB_Sequence" and diag_info.get("Name") == "FC_Diagnostics",
             "OB1 call order differs")
    expected(ctrl_info.find("{*}Instance/{*}Component").get("Name") == "DB_Sequence", "Wrong OB1 instance")
    definition = dict(INPUTS) | {pin: tag for pin, _, tag in OUTPUTS if tag is not None} | {"en": "rail"}
    bindings = call_bindings(networks[0], ctrl)
    expected(bindings == definition and call_bindings(networks[1], diag) == {"en": "rail"},
             f"OB1 input/output or unconditional enable mismatch: {bindings}")
    db = load_xml(folder, "DB_Sequence")
    expected(db.findtext(".//InstanceOfName") == "FB_Sequence", "Instance DB type differs")
    counter = next(member for member in db.findall(".//{*}Member") if member.get("Name") == "Counter")
    fb = load_xml(folder, "FB_Sequence")
    instructions = [part.get("Name") for part in fb.findall(".//{*}Part")]
    literals = [value.text for value in fb.findall(".//{*}ConstantValue")]
    expected(instructions.count("CTU") == instructions.count("TON") == 1 and "5" in literals and "T#3s" in literals,
             "Expected compiled TON and CTU defaults are missing")
    scl = load_xml(folder, "FC_Diagnostics")
    body, = scl.findall(".//{*}StructuredText")
    codes = [int(node.text) for node in body.findall(".//{*}ConstantValue")]
    expected(codes == [90, 50, 30, 20, 10, 0], f"Diagnostic state ordering differs: {codes}")
    return {"project": settings["Path"], "simulationCompiled": True, "isModified": False,
            "blocks": observed, "tagCount": len(tags), "ob1Bindings": bindings,
            "ob1Order": ["FB_Sequence (DB_Sequence)", "FC_Diagnostics"],
            "diagnosticCodeOrder": codes, "ctuMemberRemanence": counter.get("Remanence"),
            "basis": "native offline exports and reopened inventory; no PLC runtime execution"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--readback-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.readback_dir, args.project), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
