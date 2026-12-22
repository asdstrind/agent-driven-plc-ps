"""Validate V16 LAD SimaticML Interface/FlgNet fragments against the installed V16 XSD.

Usage:
    python scripts/validate_lad.py <file.xml> [<file.xml> ...]
    python scripts/validate_lad.py --schemas "D:\\PLC\\Automation\\Portal V16\\PublicAPI\\V16\\Schemas" FB_Sequence.xml Main.xml

- Requires lxml (present in the local Python 3.13).
- Checks every SW.InterfaceSections fragment against SW.InterfaceSections_v4.xsd
  and every FlgNet fragment against SW.PlcBlocks.LADFBD_v4.xsd after stripping the
  V16 namespace; it also requires <Engineering version="V16">.
- Additional static V16 LAD checks on each FlgNet network:
  * At most one <Powerrail /> per network.
  * Every TON part must have its ET pin connected in a <Wire> (via <IdentCon />,
    <NameCon />, or <OpenCon /> when unused), because TIA V16 rejects TON with
    an unwired ET pin during ImportBlock.
- This is an E3 static check only. It does not prove whole-document semantics or a TIA
  import/compile; finish with ImportBlock + CompileAndDiagnosePlc on the target project.
- Read-only: prints one line per fragment; exits non-zero on the first failure.
"""
import argparse
from copy import deepcopy
from pathlib import Path

from lxml import etree


def _check_flgnet_rules(detached, path, index):
    powerrails = detached.xpath(".//Powerrail")
    if len(powerrails) > 1:
        raise ValueError(
            f"{path} FlgNet {index}: found {len(powerrails)} Powerrail elements; "
            "TIA V16 LAD allows at most one Powerrail per network"
        )
    wires = detached.findall(".//Wires/Wire")
    for ton in detached.xpath(".//Parts/Part[@Name='TON']"):
        ton_uid = ton.get("UId")
        et_connected = False
        for wire in wires:
            has_et = any(
                nc.get("UId") == ton_uid and nc.get("Name") == "ET"
                for nc in wire.findall("NameCon")
            )
            if not has_et:
                continue
            other_pins = [
                child for child in wire
                if child.tag in ("IdentCon", "OpenCon")
                or (
                    child.tag == "NameCon"
                    and not (child.get("UId") == ton_uid and child.get("Name") == "ET")
                )
            ]
            if other_pins:
                et_connected = True
                break
        if not et_connected:
            raise ValueError(
                f"{path} FlgNet {index}: TON UId='{ton_uid}' has unconnected ET pin; "
                "TIA V16 requires ET wired to a Time symbol (<IdentCon />) or <OpenCon /> when unused"
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--schemas", type=Path,
                        default=Path(r"D:\PLC\Automation\Portal V16\PublicAPI\V16\Schemas"))
    args = parser.parse_args()
    xml_parser = etree.XMLParser(resolve_entities=False, no_network=True)
    fragments = {
        "Sections": (
            etree.XMLSchema(etree.parse(str(args.schemas / "SW.InterfaceSections_v4.xsd"), xml_parser)),
            "Interface/v4",
        ),
        "FlgNet": (
            etree.XMLSchema(etree.parse(str(args.schemas / "SW.PlcBlocks.LADFBD_v4.xsd"), xml_parser)),
            "NetworkSource/FlgNet/v4",
        ),
    }
    for path in args.files:
        tree = etree.parse(str(path), xml_parser)
        eng = tree.find("Engineering")
        if eng is None or eng.get("version") != "V16":
            raise ValueError(f"Expected Engineering V16 in {path}")
        for local, (schema, namespace_tail) in fragments.items():
            nodes = tree.xpath(f"//*[local-name()='{local}']")
            if not nodes:
                raise ValueError(f"No {local} found in {path}")
            for index, node in enumerate(nodes, 1):
                detached = deepcopy(node)
                expected = "http://www.siemens.com/automation/Openness/SW/" + namespace_tail
                for item in detached.iter():
                    if isinstance(item.tag, str):
                        qualified = etree.QName(item)
                        if qualified.namespace != expected:
                            raise ValueError(f"Unexpected fragment namespace {qualified.namespace}")
                        item.tag = qualified.localname
                if not schema.validate(detached):
                    raise ValueError(f"{path} {local} {index}: {schema.error_log}")
                if local == "FlgNet":
                    _check_flgnet_rules(detached, path, index)
            print(f"{path.name} {local}: {len(nodes)} passed")


if __name__ == "__main__":
    main()
