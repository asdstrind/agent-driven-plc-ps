"""Local STDIO client for the installed V16 Workbench packages."""
import json
from pathlib import Path
import queue
import subprocess
import threading
import time

ROOT = Path(r"D:\PLC")
PORTAL = ROOT / "Automation/Portal V16"
API = PORTAL / "PublicAPI/V16"
PACKAGES = ROOT / "MCP/automation-engineering-workbench"
STABLE = PACKAGES / "TIA_MCP_Delivery_v3.3.0_20261003/runtime/v16/TiaMcpServer.exe"
PREVIEW = PACKAGES / "TIA_MCP_Delivery_v4.0.0-rc.3_20261123/runtime/v16/TiaMcp.FoundationHost.exe"
COMMAND = [str(STABLE), "--release-key", "16", "--transport", "stdio", "--public-api", str(API)]
PREVIEW_COMMAND = [str(PREVIEW), "--release-key", "16", "--tia-portal-location", str(PORTAL)]


def find_field(value, field):
    if isinstance(value, dict):
        for key, item in value.items():
            if key.casefold() == field.casefold():
                return item
        value = value.values()
    elif not isinstance(value, list):
        return None
    for item in value:
        nested = find_field(item, field)
        if nested is not None:
            return nested
    return None


class Rpc:
    def __init__(self, command, evidence):
        import contextlib

        self.evidence = Path(evidence).resolve()
        self.evidence.mkdir(parents=True)
        self.files = contextlib.ExitStack()
        try:
            self.transcript = self.files.enter_context((self.evidence / "rpc.jsonl").open("x", encoding="utf-8"))
            stderr = self.files.enter_context((self.evidence / "stderr.log").open("x", encoding="utf-8"))
            self.process = subprocess.Popen(
                command, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except BaseException:
            self.files.close()
            raise
        self.pending = queue.Queue()
        self.counter = 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            for line in self.process.stdout:
                self.pending.put(line)
        finally:
            self.pending.put(None)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=12)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait(timeout=12)
        finally:
            self.process.stdout.close()
            self.files.close()

    def _record(self, key, message):
        self.transcript.write(json.dumps({key: message}, ensure_ascii=False) + "\n")
        self.transcript.flush()

    def send(self, message):
        self._record("sent", message)
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def request(self, method, params=None, timeout=150):
        self.counter += 1
        payload = {"jsonrpc": "2.0", "id": self.counter, "method": method}
        if params is not None:
            payload["params"] = params
        self.send(payload)
        deadline = time.monotonic() + timeout
        while True:
            try:
                line = self.pending.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty as exc:
                raise TimeoutError(f"{method} timed out. Inspect the native state before retrying.") from exc
            if line is None:
                raise RuntimeError(f"MCP exited on {method}; see {self.evidence / 'stderr.log'}")
            try:
                reply = json.loads(line)
            except json.JSONDecodeError:
                self._record("unparsed_stdout", line.rstrip())
                continue
            self._record("received", reply)
            if reply.get("id") == self.counter:
                if "error" in reply:
                    name = params.get("name", method) if params else method
                    raise RuntimeError(f"{name}: {reply['error']}")
                return reply["result"]

    def initialize_mcp(self):
        result = self.request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "tia-portal-v16-skill", "version": "1"},
        })
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result["serverInfo"]

    def list_tools(self):
        tools = []
        cursor = None
        while True:
            data = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools.extend(data["tools"])
            cursor = data.get("nextCursor")
            if not cursor:
                return tools

    def call(self, name, /, **arguments):
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        messages = [item["text"] for item in result.get("content", []) if item["type"] == "text"]
        data = result.get("structuredContent", messages)
        if "structuredContent" not in result and len(messages) == 1:
            try:
                data = json.loads(messages[0])
            except json.JSONDecodeError:
                data = messages[0]
        meta = data.get("meta", {}) if isinstance(data, dict) else {}
        if result.get("isError") or (isinstance(data, dict) and (
            data.get("ok") is False or data.get("success") is False
            or meta.get("success") is False or data.get("Status") == "failed"
        )):
            raise RuntimeError(f"{name} failed: {data}")
        return data
