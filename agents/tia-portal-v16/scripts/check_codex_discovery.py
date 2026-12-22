"""Verify that Codex discovers this project skill from the Junction registration.

Usage:
    python scripts/check_codex_discovery.py <path-to-codex.exe> --project D:\\PLC
    python scripts/check_codex_discovery.py <path-to-codex.exe> --outside C:\\Windows

- Starts `codex app-server --stdio` as a child process and calls initialize,
  skills/list (forceReload) and fs/readFile. Expect permission/login on this machine;
  do not run it while another Codex app-server owns the same profile if that matters.
- Asserts: D:\\PLC\\.agents\\skills\\tia-portal-v16\\SKILL.md is the same file as the
  canonical source; exactly one tia-portal-v16 at project cwd with scope=repo and
  enabled=true; no match outside the project; readback bytes equal the source file.
- Prints a JSON record (binary/version, metadata, otherCwdMatches, sha256). The last
  recorded run is saved at D:\\PLC\\docs\\plc-functional-v16-evidence\\skill-discovery.json;
  re-running starts an extra Codex process, so only do it when that is acceptable.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import threading


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("codex_exe", type=Path)
    parser.add_argument("--project", default=Path(r"D:\PLC"), type=Path)
    parser.add_argument("--outside", default=Path(r"C:\Windows"), type=Path)
    options = parser.parse_args()
    project = options.project.resolve()
    source = project / "skills/tia-portal-v16/SKILL.md"
    registered = project / ".agents/skills/tia-portal-v16/SKILL.md"
    assert source.samefile(registered), "The registry entry must share the canonical file"
    version = subprocess.check_output([options.codex_exe, "--version"], text=True).strip()
    with subprocess.Popen(
        [options.codex_exe, "app-server", "--stdio"], cwd=project, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, text=True, encoding="utf-8",
    ) as worker:
        lines = queue.Queue()

        def read_output():
            for line in worker.stdout:
                lines.put(json.loads(line))
            lines.put(None)

        threading.Thread(target=read_output, daemon=True).start()

        def send(method, params=None, request_id=None):
            payload = {"method": method}
            if params is not None:
                payload["params"] = params
            if request_id is not None:
                payload["id"] = request_id
            worker.stdin.write(json.dumps(payload) + "\n")
            worker.stdin.flush()
            if request_id is None:
                return None
            while True:
                result = lines.get(timeout=30)
                if result is None:
                    raise RuntimeError(f"App server exited on {method}")
                if result.get("id") == request_id:
                    if "error" in result:
                        raise RuntimeError(result["error"])
                    return result["result"]

        try:
            server = send("initialize", {"clientInfo": {"name": "plc_skill_check", "version": "1"},
                                         "capabilities": {"experimentalApi": True}}, 1)
            send("initialized")
            scopes = send("skills/list", {
                "cwds": [str(project), str(options.outside)], "forceReload": True,
            }, 2)["data"]
            matches = [[skill for skill in row["skills"] if skill["name"] == "tia-portal-v16"]
                       for row in scopes]
            assert len(matches[0]) == 1 and matches[1] == [], matches
            metadata = matches[0][0]
            assert metadata["scope"] == "repo" and metadata["enabled"], metadata
            assert Path(metadata["path"]).samefile(source), metadata
            readback = send("fs/readFile", {"path": metadata["path"]}, 3)
            contents = base64.b64decode(readback["dataBase64"], validate=True)
            assert contents == source.read_bytes()
            print(json.dumps({
                "binary": str(options.codex_exe), "version": version,
                "serverAgent": server.get("userAgent"), "project": str(project),
                "registered": str(registered), "source": str(source), "sameFile": True,
                "metadata": metadata, "otherCwd": str(options.outside), "otherCwdMatches": 0,
                "appServerReadSha256": hashlib.sha256(contents).hexdigest(),
            }, ensure_ascii=False, indent=2))
        finally:
            worker.stdin.close()
            try:
                worker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                worker.terminate()


if __name__ == "__main__":
    main()
