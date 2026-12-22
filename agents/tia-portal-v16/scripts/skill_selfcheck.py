r"""Read-only self-check for the tia-portal-v16 agent skill.

Usage:
    python scripts/skill_selfcheck.py --project D:\PLC
    python scripts/skill_selfcheck.py --project D:\PLC --json-out D:\PLC\docs\...\skill-audit\selfcheck.json
    python scripts/skill_selfcheck.py --project D:\PLC --yaml-python <python.exe containing PyYAML>

Checks:
    * SKILL.md YAML front matter: name/description only, name matches the skill
      directory and is kebab-case, description non-empty and <= 500 chars.
      Uses PyYAML when importable, else an optional external YAML interpreter,
      else a strict minimal parser for the two plain-scalar keys.
    * All relative Markdown links in SKILL.md / references / examples exist.
    * Absolute D:\\PLC\\... file references (inline code) exist (warnings only).
    * The project registry path .agents/skills/<name> is a junction/symlink to
      the canonical skill directory, and its SKILL.md is the same file.
    * SKILL.md size (bytes and lines).
    * references/stable-mcp.md documents exactly the 60 tools of tools.json.
    * Official Openness helper runtime/PortalOffline.exe, build metadata sync,
      --capabilities (all 8 modes), and read-only Openness Whitelist status.
    * LAD helper scripts (lad_builder.py / validate_lad.py) exist and compile cleanly.

Exit code 0 only when there are no hard errors. No project file is modified.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

try:
    import winreg
except ImportError:  # pragma: no cover - Windows only
    winreg = None

KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
WINDOWS_FILE = re.compile(r"D:\\PLC\\[^`\s\u3000\uff09\uff0c\u3002\uff1b\u3001\"]+")
SKIP_SCHEMES = ("http://", "https://", "mailto:", "ftp://", "file://", "#")
MAX_SKILL_BYTES = 16 * 1024
MAX_SKILL_LINES = 140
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
WHITELIST_KEY = r"SOFTWARE\Siemens\Automation\Openness\16.0\Whitelist\PortalOffline.exe"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def sha256_b64(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return base64.b64encode(digest.digest()).decode("ascii")


def minimal_yaml(front_matter: str) -> dict[str, str]:
    """Parse the two-key plain-scalar YAML subset used by this skill."""
    result: dict[str, str] = {}
    for number, raw in enumerate(front_matter.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[:1].isspace():
            raise ValueError(f"front matter line {number}: unexpected indentation")
        if "\t" in raw:
            raise ValueError(f"front matter line {number}: tab character")
        if ":" not in raw:
            raise ValueError(f"front matter line {number}: expected 'key: value'")
        key, value = raw.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key in result:
            raise ValueError(f"front matter line {number}: duplicate key {key!r}")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        result[key] = value
    return result


def parse_front_matter(text: str, yaml_python: str | None) -> tuple[dict, dict]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' front matter line")
    try:
        end = next(index for index, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration:
        raise ValueError("front matter closing '---' not found") from None
    block = "\n".join(lines[1:end])
    details: dict[str, object] = {"lines": end + 1, "mode": "minimal"}
    if not block.strip():
        raise ValueError("front matter is empty")

    try:
        import yaml  # type: ignore[import-not-found]

        data = yaml.safe_load(block)
        details["mode"] = f"pyyaml {getattr(yaml, '__version__', '?')}"
    except ModuleNotFoundError:
        data = None
    if data is None and yaml_python:
        script = "import json,sys,yaml;print(json.dumps(yaml.safe_load(sys.stdin.read())))"
        proc = subprocess.run(
            [yaml_python, "-c", script],
            input=block.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError("external YAML parse failed: " + proc.stderr.decode("utf-8", "replace").strip())
        data = json.loads(proc.stdout.decode("utf-8"))
        details["mode"] = f"external {yaml_python}"
    if data is None:
        details["mode"] = "minimal (PyYAML not installed)"
        data = minimal_yaml(block)
    if not isinstance(data, dict):
        raise ValueError("front matter must be a YAML mapping")
    return data, details


def relative_links(markdown_files: list[Path], skill_dir: Path) -> tuple[list[dict], int]:
    missing: list[dict] = []
    checked = 0
    for path in markdown_files:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for match in LINK.finditer(line):
                target = match.group(1).strip()
                if not target or target.startswith(SKIP_SCHEMES):
                    continue
                if re.match(r"^[A-Za-z]:[\\/]", target) or target.startswith("\\\\"):
                    continue
                clean = target.split("#", 1)[0].strip()
                if not clean:
                    continue
                checked += 1
                candidate = (path.parent / clean).resolve()
                if not candidate.exists():
                    missing.append(
                        {
                            "file": str(path.relative_to(skill_dir)).replace("\\", "/"),
                            "line": number,
                            "target": target,
                        }
                    )
    return missing, checked


def evidence_paths(markdown_files: list[Path]) -> tuple[list[str], int]:
    missing: list[str] = []
    seen: set[str] = set()
    for path in markdown_files:
        prose = re.sub(r"(?ms)^(?:~~~|```).*?\n.*?^(?:~~~|```)\s*$", "",
                       path.read_text(encoding="utf-8"))
        for raw in WINDOWS_FILE.findall(prose):
            candidate = raw.rstrip(".,;:)'\"")
            if "*" in candidate or "?" in candidate or candidate.endswith("\\"):
                continue
            if "." not in candidate.rsplit("\\", 1)[-1]:
                continue  # a directory example, not a referenced file
            if candidate in seen:
                continue
            seen.add(candidate)
            if not Path(candidate).exists():
                missing.append(candidate)
    return sorted(missing), len(seen)


def junction_check(project: Path, name: str, skill_dir: Path) -> dict:
    registered = project / ".agents" / "skills" / name
    result: dict[str, object] = {"path": str(registered), "target": str(skill_dir)}
    if not registered.exists():
        result.update(ok=False, error="registry path does not exist")
        return result
    is_link = False
    if hasattr(os.path, "isjunction"):
        is_link = os.path.isjunction(registered) or os.path.islink(registered)
    else:  # pragma: no cover - Windows fallback
        is_link = os.path.islink(registered)
    result["link"] = is_link
    resolved = registered.resolve()
    result["resolved"] = str(resolved)
    try:
        same_dir = the_same_file = resolved.samefile(skill_dir)
    except OSError:
        same_dir = the_same_file = False
    result["same_directory"] = bool(same_dir)
    source_skill = skill_dir / "SKILL.md"
    registered_skill = registered / "SKILL.md"
    if registered_skill.exists():
        result["same_skill_file"] = bool(registered_skill.samefile(source_skill))
        result["same_skill_hash"] = sha256(registered_skill) == sha256(source_skill)
    else:
        result["same_skill_file"] = False
        result["same_skill_hash"] = False
    result["ok"] = bool(the_same_file and result["same_skill_file"] and result["same_skill_hash"])
    return result


def tool_index_check(project: Path, skill_dir: Path) -> dict:
    tools_json = project / "docs" / "workbench-v16-evidence" / "simulation-interface" / "tools.json"
    reference = skill_dir / "references" / "stable-mcp.md"
    result: dict[str, object] = {"tools_json": str(tools_json), "reference": str(reference)}
    if not tools_json.exists() or not reference.exists():
        result.update(ok=None, note="tools.json or stable-mcp.md missing; skipped")
        return result
    tools = json.loads(tools_json.read_text(encoding="utf-8"))
    expected = {item["name"] for item in tools}
    documented = {
        match.group(1)
        for line in reference.read_text(encoding="utf-8").splitlines()
        if (match := re.match(r"^## ([A-Za-z0-9]+)\s*$", line))
    }
    result.update(
        ok=len(tools) == 60 and expected == documented,
        tools_json_count=len(tools),
        documented_count=len(documented),
        missing_from_reference=sorted(expected - documented),
        missing_from_tools_json=sorted(documented - expected),
    )
    return result


def read_whitelist_status(exe: Path) -> dict:
    if winreg is None:
        return {"status": "unsupported-os", "key": WHITELIST_KEY}
    target_norm = os.path.normcase(os.path.normpath(str(exe)))
    exe_b64 = sha256_b64(exe) if exe.is_file() else None
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, WHITELIST_KEY, 0, winreg.KEY_READ)
    except FileNotFoundError:
        return {"status": "not-present", "key": WHITELIST_KEY}
    except OSError as exc:
        return {"status": "unreadable", "key": WHITELIST_KEY, "error": str(exc)}
    matched: list[dict[str, str]] = []
    same_path: list[dict[str, str]] = []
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
            if os.path.normcase(os.path.normpath(entry_path)) == target_norm:
                info = {"entry": subname, "path": entry_path, "dateModified": entry_date, "fileHash": entry_hash}
                same_path.append(info)
                if exe_b64 and entry_hash == exe_b64:
                    matched.append(info)
    status = "matched" if matched else ("stale-hash" if same_path else "not-matched")
    return {"status": status, "key": WHITELIST_KEY, "matched": matched, "samePath": same_path}


def official_native_helper_check(skill_dir: Path) -> dict:
    src = skill_dir / "scripts" / "PortalOffline.cs"
    exe = skill_dir / "runtime" / "PortalOffline.exe"
    meta_path = skill_dir / "runtime" / "PortalOffline.build.json"
    result: dict[str, object] = {
        "source": str(src),
        "exe": str(exe),
        "build_meta": str(meta_path),
        "ok": False,
    }
    if not src.is_file() or not exe.is_file() or not meta_path.is_file():
        result["error"] = "missing PortalOffline.cs, runtime/PortalOffline.exe, or PortalOffline.build.json"
        result["whitelist"] = read_whitelist_status(exe)
        return result
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        result["error"] = f"invalid PortalOffline.build.json: {exc}"
        result["whitelist"] = read_whitelist_status(exe)
        return result

    src_hash = sha256(src)
    exe_hash = sha256(exe)
    source_sync = meta.get("sourceSha256") == src_hash
    exe_sync = meta.get("exeSha256Hex") == exe_hash
    proc = subprocess.run([str(exe), "--capabilities"], capture_output=True, text=True, errors="replace", timeout=10)
    caps_ok = False
    modes: list[str] = []
    if proc.returncode == 0:
        try:
            caps = json.loads(proc.stdout.strip())
            modes = caps.get("modes") or []
            caps_ok = set(EXPECTED_NATIVE_MODES).issubset(set(modes))
        except json.JSONDecodeError:
            caps_ok = False
    whitelist = read_whitelist_status(exe)
    result.update(
        sourceSha256=src_hash,
        exeSha256Hex=exe_hash,
        sourceInSync=source_sync,
        exeInSync=exe_sync,
        capabilitiesOk=caps_ok,
        modes=modes,
        whitelist=whitelist,
        ok=bool(source_sync and exe_sync and caps_ok),
    )
    if not result["ok"]:
        result["error"] = "PortalOffline runtime is out of sync with source/metadata or missing required modes"
    return result


def lad_tools_check(skill_dir: Path) -> dict:
    builder = skill_dir / "scripts" / "lad_builder.py"
    validator = skill_dir / "scripts" / "validate_lad.py"
    result: dict[str, object] = {"lad_builder": str(builder), "validate_lad": str(validator), "ok": False}
    if not builder.is_file() or not validator.is_file():
        result["error"] = "missing scripts/lad_builder.py or scripts/validate_lad.py"
        return result
    try:
        builder_src = builder.read_text(encoding="utf-8")
        validator_src = validator.read_text(encoding="utf-8")
        compile(builder_src, str(builder), "exec")
        compile(validator_src, str(validator), "exec")
        ns: dict[str, object] = {}
        exec(compile(builder_src, str(builder), "exec"), ns)
        required = ("Block", "Network", "instance_db_source", "INTERFACE", "FLGNET")
        missing = [sym for sym in required if sym not in ns]
        if missing:
            result["error"] = f"lad_builder.py missing symbols: {missing}"
            return result
        result["ok"] = True
        result["exports"] = list(required)
    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only self-check for the tia-portal-v16 skill")
    parser.add_argument("--project", type=Path, default=Path(r"D:\PLC"))
    parser.add_argument("--name", default="tia-portal-v16")
    parser.add_argument("--yaml-python", default=None, help="interpreter with PyYAML for an independent YAML parse")
    parser.add_argument("--max-skill-bytes", type=int, default=MAX_SKILL_BYTES)
    parser.add_argument("--max-skill-lines", type=int, default=MAX_SKILL_LINES)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    project = args.project.resolve()
    skill_dir = project / "skills" / args.name
    skill_file = skill_dir / "SKILL.md"
    report: dict[str, object] = {
        "skill": args.name,
        "project": str(project),
        "skill_dir": str(skill_dir),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "errors": [],
        "warnings": [],
        "checks": {},
    }
    errors: list[str] = report["errors"]  # type: ignore[assignment]
    warnings: list[str] = report["warnings"]  # type: ignore[assignment]
    checks: dict[str, object] = report["checks"]  # type: ignore[assignment]

    if not skill_file.exists():
        errors.append(f"SKILL.md not found: {skill_file}")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1

    text = skill_file.read_text(encoding="utf-8")
    size = skill_file.stat().st_size
    checks["skill_size"] = {
        "bytes": size,
        "lines": len(text.splitlines()),
        "max_bytes": args.max_skill_bytes,
        "max_lines": args.max_skill_lines,
        "ok": size <= args.max_skill_bytes and len(text.splitlines()) <= args.max_skill_lines,
    }
    if not checks["skill_size"]["ok"]:
        errors.append(f"SKILL.md is larger than the entry budget ({size} bytes / {len(text.splitlines())} lines)")

    try:
        front, details = parse_front_matter(text, args.yaml_python)
    except ValueError as error:
        errors.append(f"front matter: {error}")
        front, details = {}, {"mode": "failed", "lines": 0}
    checks["front_matter"] = {"ok": False, "mode": details["mode"], "parsed": front, "lines": details["lines"]}
    if front:
        front_ok = True
        if set(front) != {"name", "description"}:
            front_ok = False
            errors.append(f"front matter must contain exactly name and description, got {sorted(front)}")
        if front.get("name") != args.name or not KEBAB.match(str(front.get("name", ""))):
            front_ok = False
            errors.append(f"front matter name must be kebab-case '{args.name}', got {front.get('name')!r}")
        description = str(front.get("description", "")).strip()
        if not description or len(description) > 500:
            front_ok = False
            errors.append("front matter description must be non-empty and <= 500 characters")
        checks["front_matter"]["ok"] = front_ok

        evidence = project / "docs" / "plc-functional-v16-evidence"
        discovery = evidence / "skill-discovery-resume.json"
        if not discovery.is_file():
            discovery = evidence / "skill-discovery.json"
        if discovery.exists():
            record = json.loads(discovery.read_text(encoding="utf-8-sig"))
            metadata = record.get("metadata", {})
            same = metadata.get("name") == front.get("name") and metadata.get("description") == front.get("description")
            checks["front_matter"]["matches_discovery_record"] = bool(same)
            if not same:
                warnings.append("front matter differs from the recorded Codex discovery metadata; rerun discovery to refresh it")
            stored_hash = record.get("appServerReadSha256")
            if stored_hash:
                same_body = sha256(skill_file) == stored_hash.upper()
                checks["front_matter"]["matches_discovery_file_hash"] = same_body
                if not same_body:
                    warnings.append("Codex readback hash differs; rerun skills/list and fs/readFile")

    markdown_files = sorted(path for path in skill_dir.rglob("*.md") if "__pycache__" not in path.parts)
    missing_links, link_count = relative_links(markdown_files, skill_dir)
    checks["relative_links"] = {"checked": link_count, "missing": missing_links, "ok": not missing_links}
    for item in missing_links:
        errors.append(f"missing relative link in {item['file']}:{item['line']}: {item['target']}")

    missing_evidence, evidence_count = evidence_paths(markdown_files)
    checks["evidence_paths"] = {"checked": evidence_count, "missing": missing_evidence, "ok": not missing_evidence}
    for item in missing_evidence:
        warnings.append(f"referenced D:\\PLC file not found: {item}")

    junction = junction_check(project, args.name, skill_dir)
    checks["registry_junction"] = junction
    if not junction.get("ok"):
        errors.append("project registry .agents/skills/<name> is not the same file as the canonical skill")

    tools = tool_index_check(project, skill_dir)
    checks["stable_mcp_index"] = tools
    if tools.get("ok") is False:
        errors.append("references/stable-mcp.md does not match the 60 tools in tools.json")

    helper = official_native_helper_check(skill_dir)
    checks["official_native_helper"] = helper
    if not helper.get("ok"):
        errors.append(str(helper.get("error") or "official_native_helper check failed"))
    elif helper.get("whitelist", {}).get("status") != "matched":
        warnings.append(
            f"official PortalOffline.exe Openness whitelist status is {helper.get('whitelist', {}).get('status')!r}; "
            "desktop confirmation will be needed on first run"
        )

    lad_tools = lad_tools_check(skill_dir)
    checks["lad_tools"] = lad_tools
    if not lad_tools.get("ok"):
        errors.append(str(lad_tools.get("error") or "lad_tools check failed"))

    report["ok"] = not errors
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(output + "\n", encoding="utf-8")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
