"""Run the installed Workbench's offline V16 operations without client MCP configuration."""
import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

try:
    import winreg
except ImportError:  # pragma: no cover - Windows only
    winreg = None

from aew_rpc import API, COMMAND, PORTAL, PREVIEW, PREVIEW_COMMAND, ROOT, STABLE, Rpc, find_field
from stable_session import ProjectSession, TEST_ROOT, test_project_path, write_json

SKILL = Path(__file__).resolve().parents[1]
EXAMPLE = SKILL / "examples/two-motor"
RUNTIME_DIR = SKILL / "runtime"
OFFICIAL_NATIVE_EXE = RUNTIME_DIR / "PortalOffline.exe"
OFFICIAL_BUILD_META = RUNTIME_DIR / "PortalOffline.build.json"
PORTAL_OFFLINE_SRC = SKILL / "scripts/PortalOffline.cs"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
DEMO_CPU = "OrderNumber:6ES7 214-1AG40-0XB0/V4.4"
EXPECTED_NATIVE_MODES = (
    "provision",
    "hardware",
    "close",
    "close-discard",
    "watch-create",
    "watch-import",
    "force-import",
    "tables-export",
)
OPENNESS_WHITELIST_KEY = r"SOFTWARE\Siemens\Automation\Openness\16.0\Whitelist\PortalOffline.exe"


class OperationFailure(RuntimeError):
    """Structured failure carrying post-error project state and recovery guidance."""

    def __init__(self, message, payload):
        super().__init__(message)
        self.payload = payload


def sha256_hex_and_b64(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    raw = digest.digest()
    return digest.hexdigest().upper(), base64.b64encode(raw).decode("ascii")


def read_openness_whitelist(exe_path: Path):
    """Read-only inspection of HKLM Openness 16.0 Whitelist entries for PortalOffline.exe."""
    if winreg is None:
        return {"status": "unsupported-os", "key": OPENNESS_WHITELIST_KEY}
    target_norm = os.path.normcase(os.path.normpath(str(exe_path)))
    exe_b64 = sha256_hex_and_b64(exe_path)[1] if exe_path.is_file() else None
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, OPENNESS_WHITELIST_KEY, 0, winreg.KEY_READ)
    except FileNotFoundError:
        return {"status": "not-present", "key": OPENNESS_WHITELIST_KEY, "matchedEntries": [], "samePathEntries": []}
    except OSError as exc:
        return {"status": "unreadable", "key": OPENNESS_WHITELIST_KEY, "error": str(exc)}
    matched = []
    same_path = []
    with key:
        index = 0
        while True:
            try:
                subname = winreg.EnumKey(key, index)
            except OSError:
                break
            index += 1
            try:
                with winreg.OpenKey(key, subname, 0, winreg.KEY_READ) as sub:
                    entry_path = winreg.QueryValueEx(sub, "Path")[0]
                    entry_hash = winreg.QueryValueEx(sub, "FileHash")[0]
                    entry_date = winreg.QueryValueEx(sub, "DateModified")[0]
            except OSError:
                continue
            entry_info = {"entry": subname, "path": entry_path, "dateModified": entry_date, "fileHash": entry_hash}
            if os.path.normcase(os.path.normpath(entry_path)) == target_norm:
                same_path.append(entry_info)
                if exe_b64 and entry_hash == exe_b64:
                    matched.append(entry_info)
    status = "matched" if matched else ("stale-hash" if same_path else "not-matched")
    return {
        "status": status,
        "key": OPENNESS_WHITELIST_KEY,
        "matchedEntries": matched,
        "samePathEntries": same_path,
    }


def query_helper_capabilities(exe_path: Path):
    proc = subprocess.run(
        [str(exe_path), "--capabilities"],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        return {"ok": False, "exit": proc.returncode, "stderr": proc.stderr.strip(), "modes": []}
    try:
        data = json.loads(proc.stdout.strip())
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": f"Invalid JSON: {exc}", "stdout": proc.stdout.strip(), "modes": []}
    modes = data.get("modes") or []
    return {
        "ok": set(EXPECTED_NATIVE_MODES).issubset(set(modes)),
        "version": data.get("version"),
        "modes": modes,
        "missingModes": [m for m in EXPECTED_NATIVE_MODES if m not in modes],
    }


def inspect_official_helper():
    """Return read-only status of the official PortalOffline.exe runtime and its whitelist state."""
    src_hex = sha256_hex_and_b64(PORTAL_OFFLINE_SRC)[0] if PORTAL_OFFLINE_SRC.is_file() else None
    meta = None
    if OFFICIAL_BUILD_META.is_file():
        try:
            meta = json.loads(OFFICIAL_BUILD_META.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = None
    if not OFFICIAL_NATIVE_EXE.is_file():
        return {
            "path": str(OFFICIAL_NATIVE_EXE),
            "present": False,
            "sourcePath": str(PORTAL_OFFLINE_SRC),
            "sourceSha256": src_hex,
            "buildMetadataPresent": OFFICIAL_BUILD_META.is_file(),
            "sourceInSync": False,
            "whitelist": {"status": "not-built", "key": OPENNESS_WHITELIST_KEY},
        }
    exe_hex, exe_b64 = sha256_hex_and_b64(OFFICIAL_NATIVE_EXE)
    caps = query_helper_capabilities(OFFICIAL_NATIVE_EXE)
    in_sync = bool(
        meta
        and meta.get("sourceSha256") == src_hex
        and meta.get("exeSha256Hex") == exe_hex
        and caps.get("ok")
    )
    return {
        "path": str(OFFICIAL_NATIVE_EXE),
        "present": True,
        "exeSha256Hex": exe_hex,
        "exeSha256Base64": exe_b64,
        "sourcePath": str(PORTAL_OFFLINE_SRC),
        "sourceSha256": src_hex,
        "buildMetadataPath": str(OFFICIAL_BUILD_META),
        "buildMetadataPresent": meta is not None,
        "sourceInSync": in_sync,
        "capabilities": caps,
        "whitelist": read_openness_whitelist(OFFICIAL_NATIVE_EXE),
    }


def build_helper(evidence: Path):
    """Compile scripts/PortalOffline.cs into the single official runtime/PortalOffline.exe."""
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    run_logged(
        [
            str(CSC),
            "/nologo",
            "/platform:x64",
            f"/out:{OFFICIAL_NATIVE_EXE}",
            f"/reference:{API / 'Siemens.Engineering.dll'}",
            str(PORTAL_OFFLINE_SRC),
        ],
        evidence / "csc.log",
        timeout=30,
    )
    caps = query_helper_capabilities(OFFICIAL_NATIVE_EXE)
    if not caps.get("ok"):
        raise RuntimeError(f"Built helper failed capability verification: {caps}")
    src_hex = sha256_hex_and_b64(PORTAL_OFFLINE_SRC)[0]
    exe_hex, exe_b64 = sha256_hex_and_b64(OFFICIAL_NATIVE_EXE)
    metadata = {
        "exePath": str(OFFICIAL_NATIVE_EXE),
        "sourcePath": str(PORTAL_OFFLINE_SRC),
        "sourceSha256": src_hex,
        "exeSha256Hex": exe_hex,
        "exeSha256Base64": exe_b64,
        "version": caps.get("version"),
        "modes": caps.get("modes"),
        "builtAtUtc": datetime.now(timezone.utc).isoformat(),
    }
    write_json(OFFICIAL_BUILD_META, metadata)
    metadata["whitelist"] = read_openness_whitelist(OFFICIAL_NATIVE_EXE)
    metadata["opennessNote"] = (
        "Rebuilding PortalOffline.exe changes its binary hash/timestamp and triggers a one-time "
        "TIA Portal 'Openness 访问 (0033:000666)' dialog on first desktop use; choose '全部是' to whitelist this path+hash."
    )
    return metadata


def doctor():
    installed = {
        "tia": PORTAL / "Bin/Siemens.Automation.Portal.exe",
        "openness": API / "Siemens.Engineering.dll",
        "simulator": ROOT / "Simulation/Automation/S7-PLCSIM V16/Bin/Siemens.Simatic.PlcSim.Compact.exe",
        "stable": STABLE, "preview": PREVIEW, "csc": CSC,
    }
    group = subprocess.run(["whoami.exe", "/groups", "/fo", "csv", "/nh"], capture_output=True,
                           text=True, errors="replace", timeout=10)
    service = subprocess.run(["sc.exe", "queryex", "almservice"], capture_output=True,
                             text=True, errors="replace", timeout=10)
    paths = {name: {"path": str(path), "present": path.is_file()} for name, path in installed.items()}
    group_rows = [row for row in group.stdout.splitlines() if "Siemens TIA Openness" in row]
    node_path = shutil.which("node")
    return {
        "installed": paths,
        "officialNativeHelper": inspect_official_helper(),
        "python": sys.version.split()[0],
        "node": {"path": node_path, "present": bool(node_path)},
        "opennessTokenRows": group_rows,
        "almQuery": {"exit": service.returncode, "output": service.stdout.strip()},
        "defaultMode": "offline-engineering-and-manual-plcsim-handover",
        "licenseRecognition": "not-probed",
        "nativeAttach": "not-probed",
    }


def connect_command(args, evidence):
    candidate = args.command == "candidate"
    with Rpc(PREVIEW_COMMAND if candidate else COMMAND, evidence / "stdio") as mcp:
        server = mcp.initialize_mcp()
        if args.command == "catalog":
            tools = mcp.list_tools()
            if server["version"] != "3.3.0.0" or len({tool["name"] for tool in tools}) != 60:
                raise RuntimeError(f"Expected Workbench V16 3.3.0.0 / 60 tools. Actual: {server}, {len(tools)}")
            result = {"server": server, "count": len(tools), "tools": tools}
        elif candidate:
            result = mcp.call("FindTools", query=args.query)
        else:
            result = mcp.call("ListPortalProcessProjects")
    return result


def run_logged(argv, file, *, timeout):
    with file.open("x", encoding="utf-8") as log:
        try:
            result = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"Operation timed out. Inspect TIA before retrying. Log: {file}") from exc
    if result.returncode:
        raise RuntimeError(f"{Path(argv[0]).name} exited {result.returncode}. See {file}")


def native(args, project, evidence, mode):
    helper = args.native_exe
    if helper is None:
        helper = OFFICIAL_NATIVE_EXE
        if not helper.is_file():
            raise RuntimeError(
                f"Official runtime helper not found at {OFFICIAL_NATIVE_EXE}. "
                "Build it once via: python -B D:\\PLC\\skills\\tia-portal-v16\\scripts\\plc_workbench.py "
                "build-helper --evidence <new-evidence-dir>"
            )
        if OFFICIAL_BUILD_META.is_file() and PORTAL_OFFLINE_SRC.is_file():
            try:
                meta = json.loads(OFFICIAL_BUILD_META.read_text(encoding="utf-8"))
                src_hex = sha256_hex_and_b64(PORTAL_OFFLINE_SRC)[0]
                if meta.get("sourceSha256") != src_hex:
                    print(
                        f"WARNING: {OFFICIAL_NATIVE_EXE} was built from an older PortalOffline.cs; "
                        "run 'build-helper' when you intend to update and re-authorize the official runtime.",
                        file=sys.stderr,
                    )
            except (OSError, json.JSONDecodeError):
                pass
    helper = helper.resolve(strict=True)
    if not helper.is_relative_to(ROOT) or helper.suffix.casefold() != ".exe":
        raise ValueError("Use the locally compiled PortalOffline.exe under D:/PLC")
    helper_hex, _ = sha256_hex_and_b64(helper)
    actual_mode = "close-discard" if (mode == "close" and args.discard) else mode
    arguments = [str(helper), actual_mode, str(project), str(args.pid)]
    if mode != "close":
        arguments.append(args.device)
    if mode == "provision":
        arguments.append(args.catalog_id)
    elif mode == "watch-create":
        arguments.append(args.table)
    elif mode in ("watch-import", "force-import"):
        arguments.append(str(args.file.resolve(strict=True)))
    elif mode == "tables-export":
        out_dir = evidence / "tables"
        out_dir.mkdir(parents=True, exist_ok=True)
        arguments.append(str(out_dir))
    receipt = evidence / f"native-{actual_mode}.log"
    try:
        run_logged(arguments, receipt, timeout=args.timeout)
    except TimeoutError as exc:
        if not receipt.exists() or receipt.stat().st_size == 0:
            raise TimeoutError(
                f"Operation timed out with empty log ({receipt}). TIA Portal may be waiting on the desktop "
                f"'Openness 访问 (0033:000666)' approval dialog for {helper} (SHA-256 {helper_hex}). "
                "Inspect the TIA desktop window, confirm '全部是', and retry with a new --evidence directory."
            ) from exc
        raise
    contents = receipt.read_text(encoding="utf-8", errors="replace")
    if mode == "hardware":
        match = re.search(r"Hardware State=(\w+); Errors=(\d+); Warnings=(\d+)", contents)
        if match is None:
            raise RuntimeError(f"Could not verify native hardware counts. See {receipt}")
        return {
            "helper": str(helper),
            "helperSha256": helper_hex,
            "state": match[1],
            "errors": int(match[2]),
            "warnings": int(match[3]),
        }
    if mode == "provision":
        if "Simulation enabled: True" not in contents:
            raise RuntimeError(f"Missing simulation-compilation setting readback. See {receipt}")
        return {
            "helper": str(helper),
            "helperSha256": helper_hex,
            "catalogId": args.catalog_id,
            "simulationCompile": True,
        }
    return {
        "mode": actual_mode,
        "helper": str(helper),
        "helperSha256": helper_hex,
        "device": args.device if mode != "close" else None,
        "log": str(receipt),
        "output": contents.strip().splitlines(),
    }


def _extract_project_attrs(project_payload):
    items = project_payload.get("items") if isinstance(project_payload, dict) else None
    if not items:
        return {}
    attrs = items[0].get("attributes") if isinstance(items[0], dict) else None
    if not isinstance(attrs, list):
        return {}
    return {row.get("name"): row.get("value") for row in attrs if isinstance(row, dict) and row.get("name")}


def _recovery_commands(project: Path, pid: int, device: str):
    return {
        "note": "Do NOT restart TIA Portal V16; use status and close/close-discard on the same PID.",
        "status": f'python -B "{SKILL / "scripts/plc_workbench.py"}" status --project "{project}" --pid {pid} --device {device} --evidence <new-evidence-dir>',
        "closeSaved": f'python -B "{SKILL / "scripts/plc_workbench.py"}" close --project "{project}" --pid {pid} --evidence <new-evidence-dir>',
        "closeDiscard": f'python -B "{SKILL / "scripts/plc_workbench.py"}" close --discard --project "{project}" --pid {pid} --evidence <new-evidence-dir>',
    }


def status_run(args, project, evidence):
    """Read-only inspection of whether target project is open on target PID and its IsModified state."""
    plc = f"devices/{args.device}/{args.device}"
    with Rpc(COMMAND, evidence / "stdio") as mcp:
        mcp.initialize_mcp()
        processes = mcp.call("ListPortalProcessProjects")["Processes"]
        matches = [item for item in processes if item["ProcessId"] == args.pid]
        if not matches:
            return {
                "pid": args.pid,
                "pidFound": False,
                "targetProject": str(project),
                "isOpenInPortal": False,
                "recommendedAction": "start-or-check-tia-pid",
            }
        proc = matches[0]
        existing = proc.get("ProjectPath")
        if existing is None:
            return {
                "pid": args.pid,
                "pidFound": True,
                "openProjectPath": None,
                "targetProject": str(project),
                "matchesTargetProject": False,
                "isOpenInPortal": False,
                "recommendedAction": "ready",
            }
        if Path(existing).resolve() != project.resolve():
            return {
                "pid": args.pid,
                "pidFound": True,
                "openProjectPath": existing,
                "targetProject": str(project),
                "matchesTargetProject": False,
                "isOpenInPortal": False,
                "recommendedAction": "wrong-project-open-on-pid",
            }
        mcp.call("Connect", processId=args.pid)
        try:
            mcp.call("AttachToOpenProject", projectName=project.stem, expectedProjectFile=str(project))
            proj_info = mcp.call("GetProject")
            attrs = _extract_project_attrs(proj_info)
            is_modified = attrs.get("IsModified")
            blocks = None
            blocks_error = None
            try:
                blk_resp = mcp.call("GetBlocks", softwarePath=plc)
                blk_items = (blk_resp.get("items") if isinstance(blk_resp, dict) else None) or []
                blocks = [b.get("name") or b.get("Name") for b in blk_items if isinstance(b, dict)]
            except RuntimeError as exc:
                blocks_error = str(exc)
        finally:
            try:
                mcp.call("Disconnect")
            except Exception:
                pass
        rec = "close-saved" if is_modified is False else "inspect-then-close-discard-or-fix"
        result = {
            "pid": args.pid,
            "pidFound": True,
            "openProjectPath": existing,
            "targetProject": str(project),
            "matchesTargetProject": True,
            "isOpenInPortal": True,
            "isModified": is_modified,
            "simulationCompileEnabled": attrs.get("IsSimulationDuringBlockCompilationEnabled"),
            "blocks": blocks,
            "recommendedAction": rec,
            "recoveryCommands": _recovery_commands(project, args.pid, args.device),
        }
        if blocks_error:
            result["blocksNote"] = blocks_error
        return result


def session_run(args, project, evidence, *, creating=False):
    with Rpc(COMMAND, evidence / "stdio") as mcp:
        session = ProjectSession(mcp, project, args.pid, create=creating)
        plc = f"devices/{args.device}/{args.device}"
        operation = args.command
        try:
            if creating:
                session.apply("SaveProject")
                details = mcp.call("GetProject")
            elif operation == "inspect":
                details = session.snapshot(plc)
                details["tree"] = mcp.call("GetProjectTree")
            elif operation == "compile":
                details = session.apply("CompileAndDiagnosePlc", softwarePath=plc)
                write_json(evidence / "software-compile.json", details)
                if type(find_field(details, "ErrorCount")) is not int or find_field(details, "ErrorCount") != 0:
                    raise RuntimeError("Software compilation did not report zero native errors")
                session.apply("SaveProject")
            elif operation == "import-xml":
                details = session.apply("ImportBlock", softwarePath=plc, groupPath=args.group,
                                        importPath=str(args.file.resolve(strict=True)), overwrite=args.overwrite)
                session.apply("SaveProject")
            elif operation == "source":
                details = session.generate_source(plc, args.file)
                session.apply("SaveProject")
            elif operation == "tags":
                csv_path = args.file.resolve(strict=True)
                tables = mcp.call("GetPlcTagTables", softwarePath=plc)
                table_items = tables.get("items", tables.get("TagTables", [])) if isinstance(tables, dict) else tables
                existing_names = {
                    item if isinstance(item, str) else (item.get("name") or item.get("Name"))
                    for item in (table_items or []) if isinstance(item, (str, dict))
                }
                if args.table not in existing_names:
                    session.apply("CreatePlcTagTable", plc=plc, group="", name=args.table)
                existing = mcp.call("ReadPlcTags", plc=plc, table=args.table)
                existing_map = {tag["Name"]: (tag["DataType"], tag["Value"]) for tag in existing}
                created, skipped = [], []
                with csv_path.open(newline="", encoding="utf-8-sig") as stream:
                    for row in csv.DictReader(stream):
                        name, data_type, address = row["name"].strip(), row["dataType"].strip(), row["address"].strip()
                        if name in existing_map:
                            if existing_map[name] != (data_type, address):
                                raise ValueError(f"Tag {name} differs from existing {existing_map[name]}")
                            skipped.append(name)
                        else:
                            session.apply("CreatePlcTag", plc=plc, table=args.table,
                                          name=name, dataType=data_type, address=address)
                            created.append(name)
                session.apply("SaveProject")
                details = {"table": args.table, "created": created, "existing": skipped,
                           "readback": mcp.call("ReadPlcTags", plc=plc, table=args.table)}
            elif operation == "readback":
                inventory = session.snapshot(plc)
                inventory["tree"] = mcp.call("GetProjectTree")
                inventory["watchTables"] = mcp.call("GetPlcWatchTables", softwarePath=plc)
                blocks = (inventory["blocks"].get("items") if isinstance(inventory["blocks"], dict) else None) or find_field(inventory["blocks"], "Blocks") or []
                block_names = [
                    b.get("name") or b.get("Name")
                    for b in blocks if isinstance(b, dict) and (b.get("name") or b.get("Name"))
                ]
                inventory["details"] = {
                    block: mcp.call("GetBlockInfo", softwarePath=plc, blockPath=block)
                    for block in block_names
                }
                tag_tables = (inventory["tags"].get("items") if isinstance(inventory["tags"], dict) else None) or find_field(inventory["tags"], "TagTables") or []
                tag_table_names = [
                    tbl if isinstance(tbl, str) else (tbl.get("name") or tbl.get("Name"))
                    for tbl in tag_tables if isinstance(tbl, (str, dict))
                ]
                inventory["tagDeclarations"] = {}
                for tname in tag_table_names:
                    if not tname:
                        continue
                    try:
                        inventory["tagDeclarations"][tname] = mcp.call("ReadPlcTags", plc=plc, table=tname)
                    except RuntimeError as exc:
                        if tname in ("默认变量表", "Default tag table"):
                            inventory["tagDeclarations"][tname] = {"skipped": str(exc)}
                        else:
                            raise
                export_dir = (evidence / "exported").resolve()
                export_dir.mkdir(exist_ok=True)
                for block in block_names:
                    session.apply("ExportBlock", softwarePath=plc, blockPath=block, exportPath=str(export_dir))
                write_json(evidence / "inventory.json", inventory)
                details = inventory
            session.finish()
            return details
        except Exception as exc:
            project_state = {
                "pid": args.pid,
                "project": str(project),
                "borrowed": session.borrowed,
                "isOpen": True,
                "isModified": None,
                "blocksPresent": None,
                "cleanupAction": "probe-failed",
            }
            try:
                attrs = _extract_project_attrs(mcp.call("GetProject"))
                is_modified = attrs.get("IsModified")
                project_state["isModified"] = is_modified
                try:
                    blk_resp = mcp.call("GetBlocks", softwarePath=plc)
                    blk_items = (blk_resp.get("items") if isinstance(blk_resp, dict) else None) or []
                    project_state["blocksPresent"] = [
                        b.get("name") or b.get("Name") for b in blk_items if isinstance(b, dict)
                    ]
                except Exception:
                    pass
                if not session.borrowed and is_modified is False:
                    session.apply("CloseProject")
                    mcp.call("Disconnect")
                    project_state["isOpen"] = False
                    project_state["cleanupAction"] = "auto-closed-unmodified-project"
                else:
                    mcp.call("Disconnect")
                    project_state["cleanupAction"] = (
                        "left-open-dirty-for-explicit-recovery" if is_modified is True else "left-open-borrowed"
                    )
            except Exception as probe_exc:
                project_state["probeError"] = str(probe_exc)
                try:
                    mcp.call("Disconnect")
                except Exception:
                    pass
            guidance = _recovery_commands(project, args.pid, args.device)
            raise OperationFailure(
                f"{exc} [projectState: isOpen={project_state['isOpen']}, "
                f"isModified={project_state['isModified']}, cleanup={project_state['cleanupAction']}]",
                {
                    "command": operation,
                    "error": str(exc),
                    "projectState": project_state,
                    "recoveryGuidance": guidance,
                },
            ) from exc


def build_example(args, project, evidence):
    if args.device != "MotorPLC" or args.catalog_id != DEMO_CPU:
        raise ValueError("The bundled I/O example is bound to MotorPLC CPU 1214C V4.4")
    session_run(args, project, evidence, creating=True)
    provision = native(args, project, evidence, "provision")
    for phase in ("tags", "data", "fb", "instance", "diag", "main", "compile"):
        run_logged([sys.executable, "-B", str(EXAMPLE / "apply_example.py"), phase,
                    str(project), str(args.pid), str(evidence / f"stable-{phase}")],
                   evidence / f"{phase}.log", timeout=240)
    hardware = native(args, project, evidence, "hardware")
    run_logged([sys.executable, "-B", str(EXAMPLE / "apply_example.py"), "readback",
                str(project), str(args.pid), str(evidence / "stable-reopen")],
               evidence / "reopen.log", timeout=150)
    export_check = evidence / "export-check.json"
    run_logged([sys.executable, "-B", str(EXAMPLE / "verify_export.py"), "--project", str(project),
                "--readback-dir", str(evidence / "stable-reopen")], export_check, timeout=20)
    software = (evidence / "stable-compile/software-compile.json")
    return {"project": str(project), "provision": provision, "hardware": hardware,
            "software": str(software), "readback": str(evidence / "stable-reopen/inventory.json"),
            "exportCheck": str(export_check),
            "simulation": "not-run"}


def _evidence_conflict_message(evidence: Path):
    preview = ""
    if evidence.is_dir():
        items = sorted(p.name for p in evidence.iterdir())
        shown = ", ".join(items[:8]) + (" ..." if len(items) > 8 else "")
        preview = f" Existing entries ({len(items)}): [{shown}]." if items else " Directory already exists."
    elif evidence.exists():
        preview = " A file already exists at that path."
    return (
        f"--evidence must point to a brand-new, non-existent directory so historical evidence is never overwritten: "
        f"{evidence}.{preview} Retry with a new directory name, e.g. '{evidence}-retry1'."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "doctor", "build-helper", "catalog", "processes", "candidate", "status",
            "create", "provision", "inspect", "tags", "compile", "hardware",
            "import-xml", "source", "readback", "watch-create", "watch-import",
            "force-import", "tables-export", "close", "build-example",
        ),
    )
    parser.add_argument(
        "--evidence",
        type=Path,
        required=True,
        help=(
            "Brand-new, non-existent evidence directory under D:/PLC (outside test_projects). "
            "Every run or retry must use a new directory name; existing directories are never overwritten."
        ),
    )
    parser.add_argument("--project", type=Path, help="Exact independent .ap16 (or planned .ap16 for create)")
    parser.add_argument("--pid", type=int, help="Explicit Portal V16 PID from the processes command")
    parser.add_argument("--device", default="MotorPLC")
    parser.add_argument("--catalog-id", default=DEMO_CPU)
    parser.add_argument(
        "--native-exe",
        type=Path,
        help="Optional override PortalOffline.exe under D:/PLC (defaults to runtime/PortalOffline.exe)",
    )
    parser.add_argument("--file", type=Path, help="Local XML/source/CSV for import-xml, source, tags, watch/force-import")
    parser.add_argument("--table", default="Functional_IO", help="PLC tag table or watch table name")
    parser.add_argument("--group", default="", help="Exact group for import-xml, empty is root")
    parser.add_argument("--overwrite", action="store_true", help="Allow import-xml to replace a matching block")
    parser.add_argument("--discard", action="store_true", help="For 'close' only: close an open project and discard unsaved changes (IsModified=True)")
    parser.add_argument("--timeout", type=int, default=180, help="Timeout in seconds for native helper operations (default 180)")
    parser.add_argument("--query", default="CompileDevice", help="Candidate FindTools search string")
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    if not evidence.is_relative_to(ROOT) or evidence.is_relative_to(TEST_ROOT):
        parser.error("select a new evidence directory under D:/PLC, outside test_projects")
    if evidence.exists():
        parser.error(_evidence_conflict_message(evidence))
    if args.discard and args.command != "close":
        parser.error("--discard is only supported with the 'close' command")
    if args.timeout <= 0:
        parser.error("--timeout must be a positive integer")
    creating = args.command in ("create", "build-example")
    no_project_cmds = ("doctor", "build-helper", "catalog", "processes", "candidate")
    inspection = args.command in ("catalog", "processes", "candidate")
    native_modes = ("provision", "hardware", "watch-create", "watch-import", "force-import", "tables-export", "close")
    if args.command not in no_project_cmds:
        if args.project is None or args.pid is None or args.pid <= 0:
            parser.error("set --project and --pid for project operations")
        if args.command in ("import-xml", "source", "tags", "watch-import", "force-import") and args.file is None:
            parser.error("set --file for this import")
        project = test_project_path(args.project, create=creating)
    try:
        evidence.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(_evidence_conflict_message(evidence))
    try:
        if args.command == "doctor":
            result = doctor()
        elif args.command == "build-helper":
            result = build_helper(evidence)
        elif inspection:
            result = connect_command(args, evidence)
        elif args.command == "status":
            result = status_run(args, project, evidence)
        elif args.command in native_modes:
            result = native(args, project, evidence, args.command)
        elif args.command == "build-example":
            result = build_example(args, project, evidence)
        else:
            result = session_run(args, project, evidence, creating=creating)
    except OperationFailure as exc:
        write_json(evidence / "failure.json", exc.payload)
        raise SystemExit(str(exc)) from exc
    except (RuntimeError, ValueError, OSError) as exc:
        write_json(evidence / "failure.json", {"command": args.command, "error": str(exc)})
        raise SystemExit(str(exc)) from exc
    write_json(evidence / "result.json", result)
    print(evidence / "result.json")


if __name__ == "__main__":
    main()
