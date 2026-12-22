"""Generate standardized 7-item manual PLCSIM handover deliverables and verify operator records."""
import argparse
import csv
import json
from pathlib import Path
import re
from xml.sax.saxutils import escape

ROOT = Path(r"D:\PLC")
TEST_ROOT = ROOT / "test_projects"
WATCH_NS = "http://www.siemens.com/automation/Openness/SW/WatchAndForceTables/v4"


def parse_software_report(path_str):
    if not path_str:
        return {"status": "not-provided"}
    path = Path(path_str)
    if not path.is_file():
        return {"status": "missing", "path": str(path)}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    text = json.dumps(data, ensure_ascii=False)
    err = re.search(r'"ErrorCount"\s*:\s*(\d+)', text, re.I)
    warn = re.search(r'"WarningCount"\s*:\s*(\d+)', text, re.I)
    state = re.search(r'"State"\s*:\s*"([^"]+)"', text, re.I)
    return {
        "status": "parsed",
        "path": str(path),
        "state": state[1] if state else "unknown",
        "errorCount": int(err[1]) if err else None,
        "warningCount": int(warn[1]) if warn else None,
    }


def parse_hardware_report(path_str):
    if not path_str:
        return {"status": "not-provided"}
    path = Path(path_str)
    if not path.is_file():
        return {"status": "missing", "path": str(path)}
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    match = re.search(r"Hardware State=(\w+); Errors=(\d+); Warnings=(\d+)", raw)
    return {
        "status": "parsed" if match else "unparsed",
        "path": str(path),
        "state": match[1] if match else "unknown",
        "errorCount": int(match[2]) if match else None,
        "warningCount": int(match[3]) if match else None,
        "lines": [line.strip() for line in raw.splitlines() if line.strip()],
    }


def build_watch_table_xml(table):
    """Emit V16 SimaticML PlcWatchTable XML (<Name> first; omit empty <Address> so DB tags resolve before DisplayFormat)."""
    name = table.get("name", "Watch_Simulation")
    lines = [
        "<?xml version='1.0' encoding='utf-8'?>",
        "<Document>",
        '  <Engineering version="V16" />',
        '  <SW.WatchAndForceTables.PlcWatchTable ID="0">',
        "    <AttributeList>",
        f"      <Name>{escape(name)}</Name>",
        "    </AttributeList>",
        "    <ObjectList>",
    ]
    for idx, entry in enumerate(table.get("entries", []), 1):
        entry_name = entry.get("name", "").strip()
        address = entry.get("address", "").strip()
        display_format = entry.get("displayFormat", "Bool")
        lines.extend([
            f'      <SW.WatchAndForceTables.PlcWatchTableEntry ID="{idx}" CompositionName="Entries">',
            "        <AttributeList>",
        ])
        if entry_name:
            lines.append(f"          <Name>{escape(entry_name)}</Name>")
        if address:
            lines.append(f"          <Address>{escape(address)}</Address>")
        lines.extend([
            f"          <DisplayFormat>{escape(display_format)}</DisplayFormat>",
            "        </AttributeList>",
            "      </SW.WatchAndForceTables.PlcWatchTableEntry>",
        ])
    lines.extend([
        "    </ObjectList>",
        "  </SW.WatchAndForceTables.PlcWatchTable>",
        "</Document>",
    ])
    return "\n".join(lines) + "\n"


def build_force_table_xml(table):
    """Emit candidate V16 SimaticML PlcForceTable XML (refined against live export)."""
    name = table.get("name", "Force table")
    lines = [
        "<?xml version='1.0' encoding='utf-8'?>",
        "<Document>",
        '  <Engineering version="V16" />',
        '  <SW.WatchAndForceTables.PlcForceTable ID="0">',
        "    <AttributeList>",
        f"      <Name>{escape(name)}</Name>",
        "    </AttributeList>",
        "    <ObjectList>",
    ]
    for idx, entry in enumerate(table.get("entries", []), 1):
        lines.extend([
            f'      <SW.WatchAndForceTables.PlcForceTableEntry ID="{idx}" CompositionName="Entries">',
            "        <AttributeList>",
            f'          <Address>{escape(entry.get("address", ""))}</Address>',
            f'          <DisplayFormat>{escape(entry.get("displayFormat", "Hex"))}</DisplayFormat>',
            f'          <ForceValue>{escape(entry.get("forceValue", ""))}</ForceValue>',
            "        </AttributeList>",
            "      </SW.WatchAndForceTables.PlcForceTableEntry>",
        ])
    lines.extend([
        "    </ObjectList>",
        "  </SW.WatchAndForceTables.PlcForceTable>",
        "</Document>",
    ])
    return "\n".join(lines) + "\n"


def generate_pack(spec_path: Path, out_dir: Path):
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    out_dir = out_dir.resolve()
    if not out_dir.is_relative_to(ROOT) or out_dir.is_relative_to(TEST_ROOT):
        raise ValueError("Output directory must be under D:/PLC and outside test_projects")
    out_dir.mkdir(parents=True, exist_ok=True)

    proj = spec["project"]
    reports = spec.get("compileReports", {})
    sw = parse_software_report(reports.get("softwareCompileJson", ""))
    hw = parse_hardware_report(reports.get("hardwareCompileLog", ""))
    readback_path = reports.get("readbackInventoryJson", "")

    # 1. Compile report
    compile_lines = [
        f"# {proj['name']} 编译与重开核对报告",
        "",
        f"- 工程路径：`{proj['ap16Path']}`",
        f"- 设备 / CPU：`{proj['deviceName']}` / `{proj['cpuOrderNumber']}`（{proj.get('cpuDescription', '')}）",
        f"- 块编译支持仿真：`{proj.get('simulationCompileEnabled', True)}`",
        "",
        "## 软件编译",
        f"- 状态：`{sw.get('state', sw['status'])}` | 错误数：`{sw.get('errorCount')}` | 警告数：`{sw.get('warningCount')}`",
        f"- 证据文件：`{sw.get('path', '未提供')}`",
        "",
        "## 硬件编译",
        f"- 状态：`{hw.get('state', hw['status'])}` | 错误数：`{hw.get('errorCount')}` | 警告数：`{hw.get('warningCount')}`",
        f"- 证据文件：`{hw.get('path', '未提供')}`",
    ]
    if hw.get("lines"):
        compile_lines.extend(["", "```text", *hw["lines"], "```"])
    compile_lines.extend([
        "",
        "## 保存与重开读回",
        f"- 库存读回：`{readback_path or '未提供'}`",
    ])
    if readback_path and Path(readback_path).is_file():
        inv = json.loads(Path(readback_path).read_text(encoding="utf-8-sig"))
        block_items = (inv.get("blocks", {}).get("items") or []) if isinstance(inv.get("blocks"), dict) else []
        block_names = [f"{b.get('name')} ({b.get('typeName')}/{b.get('programmingLanguage')})" for b in block_items if isinstance(b, dict)]
        tag_tables = (inv.get("tags", {}).get("items") or []) if isinstance(inv.get("tags"), dict) else []
        compile_lines.append(f"- 读回程序块（{len(block_names)}）：{', '.join(block_names)}")
        compile_lines.append(f"- 读回变量表（{len(tag_tables)}）：{', '.join(str(t) for t in tag_tables)}")
    (out_dir / "compile-report.md").write_text("\n".join(compile_lines) + "\n", encoding="utf-8")

    # 2. I/O & internal variable map
    tags = spec.get("tags", [])
    with (out_dir / "io-and-tag-map.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["table", "direction", "name", "address", "dataType", "displayFormat", "description"])
        for t in tags:
            writer.writerow([
                t.get("table", ""), t.get("direction", ""), t.get("name", ""),
                t.get("address", ""), t.get("dataType", ""), t.get("displayFormat", ""),
                t.get("description", ""),
            ])
    tag_md = [
        f"# {proj['name']} 输入、输出与内部变量地址映射表",
        "",
        "| 所属表/DB | 方向 | 符号/路径 | 地址 | 数据类型 | 显示格式 | 说明 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for t in tags:
        tag_md.append(
            f"| `{t.get('table', '')}` | {t.get('direction', '')} | `{t.get('name', '')}` | "
            f"`{t.get('address', '')}` | `{t.get('dataType', '')}` | `{t.get('displayFormat', '')}` | {t.get('description', '')} |"
        )
    (out_dir / "io-and-tag-map.md").write_text("\n".join(tag_md) + "\n", encoding="utf-8")

    # 3. SIM table CSV + Watch/Force XML
    sim_rows = spec.get("simTable", [])
    with (out_dir / "sim-table.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Address", "DataType", "DisplayFormat", "Role", "Note"])
        for row in sim_rows:
            writer.writerow([
                row.get("name", ""), row.get("address", ""), row.get("dataType", ""),
                row.get("displayFormat", ""), row.get("role", ""), row.get("note", ""),
            ])

    watch_table = spec.get("watchTable", {"name": "Watch_Simulation", "entries": []})
    watch_file = out_dir / f"WatchTable_{watch_table.get('name', 'Watch_Simulation')}.xml"
    watch_file.write_text(build_watch_table_xml(watch_table), encoding="utf-8")

    force_table = spec.get("forceTable", {"name": "Force table", "entries": []})
    force_file = out_dir / "ForceTable.xml"
    force_file.write_text(build_force_table_xml(force_table), encoding="utf-8")

    # 4. Test cases
    cases = spec.get("testCases", [])
    (out_dir / "test-cases.json").write_text(
        json.dumps({"project": proj["name"], "device": proj["deviceName"], "testCases": cases},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tc_lines = [
        f"# {proj['name']} 人工仿真测试用例",
        "",
        "| 编号/步骤 | 测试目的 | 前置条件 | 输入设置 | 预期输出 | 等待窗口(ms) | 备注 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    rec_rows = []
    rec_json = []
    for case in cases:
        for step in case.get("steps", []):
            inp = ", ".join(f"{k}={v}" for k, v in step.get("inputs", {}).items())
            exp = ", ".join(f"{k}={v}" for k, v in step.get("expected", {}).items())
            win = step.get("windowMs", [200, None])
            tc_lines.append(
                f"| `{step['step']}` ({case['title']}) | {case.get('objective', '')} | "
                f"{case.get('preconditions', '')} | `{inp}` | `{exp}` | `{win}` | {step.get('note', '')} |"
            )
            rec_rows.append(
                f"| `{step['step']}` | `{inp}` | `{exp}` | `` | `NOT-RUN` | `` | `` |"
            )
            rec_json.append({
                "step": step["step"],
                "inputs": step.get("inputs", {}),
                "expected": step.get("expected", {}),
                "status": "not-run",
                "observed": {},
                "time_ms": None,
                "evidence": "",
                "operatorNotes": "",
            })
    (out_dir / "test-cases.md").write_text("\n".join(tc_lines) + "\n", encoding="utf-8")

    # 5. Manual simulation guide
    guide = [
        f"# {proj['name']} 人工 S7-PLCSIM V16 仿真操作指南",
        "",
        "## 1. 工程与虚拟目标",
        f"- 工程 AP16：`{proj['ap16Path']}`",
        f"- 设备与 CPU：`{proj['deviceName']}`（`{proj['cpuOrderNumber']}`，{proj.get('cpuDescription', '')}）",
        f"- 虚拟目标接口：仅限本机 `PLCSIM` / `PLCSIM S7-1200`（虚拟 IP `{proj.get('virtualIp', '192.168.0.1')}`）",
        "- 安全红线：出现物理网卡或真实 CPU 时立即取消下载；不连接真实设备。",
        "",
        "## 2. 启动仿真、下载与 RUN",
        f"1. 在 TIA Portal V16 中打开 `{proj['ap16Path']}` 并切换到项目视图。",
        f"2. 在项目树选中 `{proj['deviceName']}`，点击「启动仿真」，确认禁用其他在线接口的提示。",
        "3. 在扩展下载对话框确认 PG/PC 接口为 `PLCSIM` 虚拟接口，点击「开始搜索」，确认目标为仿真 CPU 后「下载」→ 核对“将在仿真 PLC 上执行加载操作”→「装载」。",
        "4. 在 S7-PLCSIM Compact 面板点击「RUN」使虚拟 CPU 绿灯运行，然后在 TIA 点击「转至在线」。",
        "",
        "## 3. 监视表、强制表与 SIM 表准备",
        f"- **在线监视表**：先核对 TIA「监控与强制表」是否已有 `{watch_table.get('name', 'Watch_Simulation')}`（V16 Openness 支持自动创建/导入，需在交互式桌面首次批准 `PortalOffline.exe` 授权；若当前工程尚未导入，可导入本包中的 `{watch_file.name}` 或按 `io-and-tag-map.csv` 新建监视表并加入表内变量），开启「全部监视」。",
        "- **TIA 强制表（按字节 `%IB0:P`）**：打开「监控与强制表 → 强制表」，添加地址 `%IB0:P`（显示格式 `十六进制`；亦可尝试 `plc_workbench.py force-import` 导入本包候选 `ForceTable.xml`），按 `test-cases.md` 中的十六进制输入字节强制；切换步值时直接修改「强制值」并点击「全部强制」→「替换强制」点「是」（跨步保持信号时不要先点停止强制）。",
        "- **PLCSIM SIM 表（如改用项目视图）**：普通版 PLCSIM 无离线生成 `.simtable` 接口，请按 `sim-table.csv` 在 PLCSIM SIM 表中添加变量并使用 Modify 列逐位注入。",
        "",
        "## 4. 用例执行与结果回传",
        "- 逐条执行 `test-cases.md` 中的所有步骤，每步至少停留 0.2 s（或用例要求的等待时间）后读取监视表实际值。",
        "- 将实际值与截图路径填写到 `simulation-record-template.json`（或 `.md`），交回 Agent 运行：",
        "  `python -B D:\\PLC\\skills\\tia-portal-v16\\scripts\\handover_pack.py verify --cases test-cases.json --results <filled.json>`",
        "",
        "## 5. 安全退出",
        "1. 若使用了强制表，先将 `%IB0:P` 改回 `16#00` 并点击「停止强制」，确认强制标记 `F` 消除。",
        "2. 在 TIA 点击「转至离线」。",
        "3. 在 S7-PLCSIM Compact 点击「STOP」，确认停止后再关闭仿真器。",
    ]
    (out_dir / "manual-simulation-guide.md").write_text("\n".join(guide) + "\n", encoding="utf-8")

    # 6. Operator result template (.md + .json)
    rec_md = [
        f"# {proj['name']} 人工仿真结果记录模板",
        "",
        "- 操作人：",
        "- 日期时间：",
        "- TIA 下载结果（0 错误/0 警告）：",
        "- PLCSIM RUN 状态（绿灯）：",
        "",
        "| 步骤 | 输入设置 | 预期输出 | 实测结果（人工填写） | 状态 (`PASS`/`FAIL`/`NOT-RUN`) | 截图/证据路径 | 备注 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *rec_rows,
    ]
    (out_dir / "simulation-record-template.md").write_text("\n".join(rec_md) + "\n", encoding="utf-8")
    (out_dir / "simulation-record-template.json").write_text(
        json.dumps({"project": proj["name"], "operator": "", "executedAt": "", "downloadOk": None,
                    "cpuRunObserved": None, "results": rec_json},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 7. Handover manifest README
    readme = [
        f"# {proj['name']} 人工 PLCSIM 仿真交付清单",
        "",
        f"1. **AP16 工程**：`{proj['ap16Path']}`",
        "2. **编译与重开报告**：[compile-report.md](compile-report.md)",
        "3. **输入/输出与内部变量映射表**：[io-and-tag-map.md](io-and-tag-map.md) · [io-and-tag-map.csv](io-and-tag-map.csv)",
        f"4. **监视表 / 强制表 / SIM 表**：[{watch_file.name}]({watch_file.name}) · [ForceTable.xml](ForceTable.xml) · [sim-table.csv](sim-table.csv)",
        "5. **工程测试用例**：[test-cases.md](test-cases.md) · [test-cases.json](test-cases.json)",
        "6. **人工仿真操作指南**：[manual-simulation-guide.md](manual-simulation-guide.md)",
        "7. **仿真结果记录模板**：[simulation-record-template.md](simulation-record-template.md) · [simulation-record-template.json](simulation-record-template.json)",
    ]
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    return {
        "outputDir": str(out_dir),
        "deliverables": [
            "README.md", "compile-report.md", "io-and-tag-map.csv", "io-and-tag-map.md",
            "sim-table.csv", watch_file.name, "ForceTable.xml",
            "test-cases.md", "test-cases.json", "manual-simulation-guide.md",
            "simulation-record-template.md", "simulation-record-template.json",
        ],
    }


def verify_results(cases_path: Path, results_path: Path):
    cases_doc = json.loads(cases_path.read_text(encoding="utf-8-sig"))
    results_doc = json.loads(results_path.read_text(encoding="utf-8-sig"))
    rows = results_doc.get("results", results_doc if isinstance(results_doc, list) else [])
    by_step = {}
    for row in rows:
        key = row["step"]
        if key in by_step:
            raise ValueError(f"Duplicate result for {key}")
        by_step[key] = row

    expected_steps = [
        step for case in cases_doc.get("testCases", []) for step in case.get("steps", [])
    ]
    unknown = set(by_step) - {step["step"] for step in expected_steps}
    if unknown:
        raise ValueError(f"Unknown result steps: {sorted(unknown)}")

    report = []
    for step in expected_steps:
        key = step["step"]
        rec = by_step.get(key)
        if not rec or rec.get("status", "not-run").lower() == "not-run" or not rec.get("observed"):
            report.append({"step": key, "result": "unobserved"})
            continue
        ev = rec.get("evidence", "")
        if ev:
            ev_path = Path(ev).resolve(strict=True)
            if not ev_path.is_file() or not ev_path.is_relative_to(ROOT):
                raise ValueError(f"Evidence must be a file under D:/PLC: {ev_path}")
        obs = rec["observed"]
        diffs = {
            k: {"expected": v, "observed": obs.get(k)}
            for k, v in step.get("expected", {}).items()
            if type(obs.get(k)) is not type(v) or obs[k] != v
        }
        low, high = step.get("windowMs", [200, None])
        t_ms = rec.get("time_ms")
        if (high is not None or low != 200) and t_ms is not None:
            if type(t_ms) is not int or t_ms < low or (high is not None and t_ms > high):
                diffs["time_ms"] = {"expected": [low, high], "observed": t_ms}
        report.append({
            "step": key,
            "result": "mismatch" if diffs else "matched-observation",
            "differences": diffs,
            "evidence": ev,
        })
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    gen = sub.add_parser("generate")
    gen.add_argument("--spec", type=Path, required=True)
    gen.add_argument("--output-dir", type=Path, required=True)

    ver = sub.add_parser("verify")
    ver.add_argument("--cases", type=Path, required=True)
    ver.add_argument("--results", type=Path, required=True)
    ver.add_argument("--output", type=Path)

    args = parser.parse_args()
    if args.cmd == "generate":
        res = generate_pack(args.spec, args.output_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        rep = verify_results(args.cases, args.results)
        data = json.dumps(rep, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(data, encoding="utf-8")
        else:
            print(data, end="")
        if any(row["result"] != "matched-observation" for row in rep):
            raise SystemExit(2)


if __name__ == "__main__":
    main()
