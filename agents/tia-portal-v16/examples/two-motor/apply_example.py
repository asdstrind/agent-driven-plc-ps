"""Run bounded phases against the offline, already provisioned V16 project.

Usage:
    python apply_example.py <phase> <project.ap16> <tia-pid> <evidence-dir>
    phases: inspect | tags | data | fb | instance | diag | main | compile | readback

- <project.ap16> must be an independent project under D:\\PLC\\test_projects, already
  provisioned with a MotorPLC device (see workflow.md step 2); <tia-pid> is the existing
  TIA Portal process that holds/opens the project.
- Each run starts a fresh stable-MCP STDIO host, writes rpc.jsonl/stderr.log into the
  evidence dir, saves the project after a write phase, and Disconnects at the end.
- The module never launches TIA or PLCSIM. Use a new evidence dir per phase.
"""
import argparse
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from stable_session import COMMAND, ProjectSession, Rpc, find_field, write_json

PLC = "devices/MotorPLC/MotorPLC"
TABLE = "Functional_IO"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["inspect", "fb", "tags", "data", "instance", "diag", "main", "compile", "readback"])
    parser.add_argument("project", type=Path)
    parser.add_argument("pid", type=int)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    with Rpc(COMMAND, args.evidence) as mcp:
        session = ProjectSession(mcp, args.project, args.pid)
        operation = args.phase
        if operation == "inspect":
            write_json(args.evidence / "inventory.json", session.snapshot(PLC))
        elif operation == "fb":
            session.apply("ImportBlock", softwarePath=PLC, groupPath="",
                          importPath=str(HERE / "FB_Sequence.xml"))
        elif operation == "tags":
            tables = mcp.call("GetPlcTagTables", softwarePath=PLC)
            if TABLE not in str(tables):
                session.apply("CreatePlcTagTable", plc=PLC, group="", name=TABLE)
            existing = mcp.call("ReadPlcTags", plc=PLC, table=TABLE)
            with (HERE / "tags.csv").open(newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    matching = [tag for tag in existing if tag["Name"] == row["name"]]
                    if matching:
                        if (matching[0]["DataType"], matching[0]["Value"]) != (row["dataType"], row["address"]):
                            raise ValueError(f"Existing declaration differs from the example: {matching}")
                    else:
                        session.apply("CreatePlcTag", plc=PLC, table=TABLE, **row)
        elif operation == "data":
            session.generate_source(PLC, HERE / "DiagnosticData.db")
        elif operation == "instance":
            session.generate_source(PLC, HERE / "InstanceData.db")
        elif operation == "diag":
            session.generate_source(PLC, HERE / "Diagnostics.scl")
        elif operation == "main":
            session.apply("ImportBlock", softwarePath=PLC, groupPath="",
                          importPath=str(HERE / "Main.xml"), overwrite=True)
        elif operation == "compile":
            result = session.apply("CompileAndDiagnosePlc", softwarePath=PLC)
            write_json(args.evidence / "software-compile.json", result)
            if find_field(result, "ErrorCount") != 0:
                raise SystemExit("Inspect native compile errors before proceeding")
        elif operation == "readback":
            inventory = session.snapshot(PLC)
            inventory["tree"] = mcp.call("GetProjectTree")
            inventory["details"] = {
                block: mcp.call("GetBlockInfo", softwarePath=PLC, blockPath=block)
                for block in ("Main", "FB_Sequence", "DB_Sequence", "FC_Diagnostics", "DB_Diagnostics")
            }
            inventory["tagDeclarations"] = mcp.call("ReadPlcTags", plc=PLC, table=TABLE)
            write_json(args.evidence / "inventory.json", inventory)
            export = (args.evidence / "exported").resolve()
            export.mkdir(exist_ok=True)
            for block in ("Main", "FB_Sequence", "DB_Sequence", "FC_Diagnostics", "DB_Diagnostics"):
                session.apply("ExportBlock", softwarePath=PLC, blockPath=block, exportPath=str(export))
        if operation not in ("inspect", "readback"):
            session.apply("SaveProject")
        session.finish()


if __name__ == "__main__":
    main()
