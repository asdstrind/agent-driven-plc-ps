"""Bind one stable V16 MCP worker to an explicit offline test project."""
import json
from pathlib import Path
from aew_rpc import COMMAND, ROOT, Rpc, find_field

TEST_ROOT = ROOT / "test_projects"


def test_project_path(project, *, create=False):
    path = Path(project).absolute()
    rel = path.relative_to(TEST_ROOT)
    if (len(rel.parts) != 2 or ".." in rel.parts or path.suffix.casefold() != ".ap16"
            or path.parent.name != path.stem
            or path.stem.casefold().startswith("aew_v16_acceptance_")):
        raise ValueError(f"Expected {TEST_ROOT}/<test-name>/<test-name>.ap16")
    for target in (path, *path.parents):
        try:
            attributes = target.stat(follow_symlinks=False).st_file_attributes
        except FileNotFoundError:
            continue
        if attributes & 0x400:
            raise ValueError(f"A project path component is a reparse point: {target}")
    if create:
        if path.parent.exists():
            raise FileExistsError(f"Choose an unused project directory: {path.parent}")
    elif not path.is_file():
        raise FileNotFoundError(path)
    return path.resolve()


class ProjectSession:
    def __init__(self, mcp, project, pid, *, create=False):
        self.mcp = mcp
        self.project = test_project_path(project, create=create)
        self.mcp.initialize_mcp()
        processes = self.mcp.call("ListPortalProcessProjects")["Processes"]
        matches = [item for item in processes if item["ProcessId"] == pid]
        if len(matches) != 1:
            raise ValueError(f"PID {pid} was not found as a unique V16 Portal process")
        process = matches[0]
        existing = process["ProjectPath"]
        if existing is not None and (create or Path(existing).resolve() != self.project):
            raise ValueError(f"PID {pid} is already bound to another project")
        self.mcp.call("Connect", processId=pid)
        self.borrowed = existing is not None
        if self.borrowed:
            self.mcp.call("AttachToOpenProject", projectName=self.project.stem,
                          expectedProjectFile=str(self.project))
        elif create:
            self.apply("CreateProject", directoryPath=str(TEST_ROOT), projectName=self.project.stem)
        else:
            self.apply("OpenProject", path=str(self.project))

    def apply(self, tool, /, *, use_hash=False, **args):
        target = {**args, "expectedProjectFile": str(self.project)}
        preview = self.mcp.call(tool, **target, dryRun=True)
        if find_field(preview, "Executed") is not False:
            raise ValueError(f"{tool} did not prove the preview had no write: {preview}")
        commit = {}
        if use_hash:
            plan_hash = find_field(preview, "PlanHash")
            if not isinstance(plan_hash, str) or len(plan_hash) != 64:
                raise ValueError(f"{tool} returned no plan hash: {preview}")
            commit["expectedPlanHash"] = plan_hash
        result = self.mcp.call(tool, **target, **commit, dryRun=False, confirm=True)
        if find_field(result, "Executed") is not True:
            raise ValueError(f"{tool} did not confirm execution: {result}")
        return result

    def generate_source(self, plc, path):
        imported = self.apply("ImportPlcExternalSource", use_hash=True, softwarePath=plc,
                              groupPath="", filePath=str(Path(path).resolve(strict=True)))
        native_name = find_field(imported, "SourceName")
        if not isinstance(native_name, str) or not native_name:
            raise ValueError(f"Missing source name in {imported}")
        return self.apply("GenerateBlocksFromExternalSource", use_hash=True,
                          softwarePath=plc, externalSourceName=native_name)

    def snapshot(self, plc):
        return {
            "project": self.mcp.call("GetProject"),
            "blocks": self.mcp.call("GetBlocks", softwarePath=plc),
            "tags": self.mcp.call("GetPlcTagTables", softwarePath=plc),
        }

    def finish(self):
        if not self.borrowed:
            self.apply("CloseProject")
        self.mcp.call("Disconnect")


def write_json(file, data):
    Path(file).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
