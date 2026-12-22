// Staged Windows desktop adapter for node_repl with @oai/sky.
// Every UI action consumes one current observation and returns a new one.
const TIA = String.raw`D:\PLC\Automation\Portal V16\Bin\Siemens.Automation.Portal.exe`;
const COMPACT = String.raw`D:\PLC\Simulation\Automation\S7-PLCSIM V16\Bin\Siemens.Simatic.PlcSim.Compact.exe`;
const ROOT = String.raw`D:\PLC\test_projects`;
const same = (a, b) => a?.toLowerCase() === b.toLowerCase();

const ACTIONS = new Map([
  ["select-cpu", [/^MotorPLC(?: \[CPU 1214C[^\]]*\])?$/, "portal"]],
  ["start-sim", [/^启动仿真$/, "portal"]],
  ["sim-interface-warning", [/^启动仿真将禁用所有其它的在线接口。?$/, "portal"]],
  ["search-virtual", [/^开始搜索$/, "portal"]],
  ["select-virtual", [/^(?:未组态的 PLC|CPUcommon|MotorPLC|plc_1|SIM-1200)(?:\b|\s|\[|$)/i, "portal"]],
  ["preview-virtual", [/^下载$/, "portal"]],
  ["keep-route-default", [/^否$/, "portal"]],
  ["download-virtual", [/^将在仿真 PLC 上执行加载操作。?$/, "portal"]],
  ["download-done", [/^下载到设备已顺利完成。?$/, "portal"]],
  ["cpu-run", [/^MotorPLC \[CPU 1214C DC\/DC\/DC\]$/, "compact"]],
  ["sim-project-view", [/^MotorPLC \[CPU 1214C DC\/DC\/DC\]$/, "compact"]],
  ["go-online", [/^转至在线$/, "portal"]],
  ["expand-program-blocks", [/^程序块$/, "portal"]],
  ["collapse-detail", [/^详细视图$/, "portal"]],
  ["force-table", [/^(监控与强制表|强制表|%IB0:P|强制值|地址|监视)$/, "portal"]],
  ["force-start", [/^(全部强制|启动强制)$/, "portal"]],
  ["force-stop", [/^停止强制$/, "portal"]],
  ["force-confirm", [/^(?:全部强制|停止强制|替换强制) MotorPLC$/, "portal"]],
  ["force-decline", [/^(?:全部强制|替换强制) MotorPLC$/, "portal"]],
  ["diagnostics", [/^(DB_Diagnostics(?: \[DB1\])?|监视)$/, "portal"]],
  ["collapse-inspector", [/^信息$/, "portal"]],
  ["collapse-tasks", [/^任务$/, "portal"]],
  ["go-offline", [/^转至离线$/, "portal"]],
  ["cpu-stop", [/^MotorPLC \[CPU 1214C DC\/DC\/DC\]$/, "compact"]],
]);

export class SimulationDesktop {
  constructor(sky, projectFile) {
    const name = projectFile.slice(ROOT.length + 1).split("\\");
    if (!projectFile.toLowerCase().startsWith((ROOT + "\\").toLowerCase())
      || name.length !== 2 || !/^[A-Za-z0-9_-]+$/.test(name[0])
      || /^AEW_V16_Acceptance_/i.test(name[0]) || !same(name[1], name[0] + ".ap16")) {
      throw new Error("Expected an independent D:\\PLC\\test_projects\\name\\name.ap16");
    }
    this.sky = sky;
    this.projectTitle = "Siemens  -  " + projectFile.slice(0, -5);
    this.last = null;
    this.virtualPreview = false;
    this.virtualDownload = false;
    this.virtualOnline = false;
  }

  async observe(view = "portal", includeText = false) {
    const windows = await this.sky.list_windows();
    const matches = view === "portal"
      ? windows.filter(w => same(w.app, TIA) && same(w.title, this.projectTitle))
      : view === "compact" ? windows.filter(w => same(w.app, COMPACT)) : [];
    if (matches.length !== 1) throw new Error("Expected one exact desktop window for " + view);
    const window = await this.sky.get_window({id: matches[0].id, app: matches[0].app});
    const state = await this.sky.get_window_state({window, include_screenshot: true, include_text: includeText});
    this.last = {view, state};
    if (/无法找到\s*STEP 7 V16\s*许可证/.test(state.accessibility?.tree ?? "")) {
      this.virtualPreview = false;
      this.virtualDownload = false;
      this.virtualOnline = false;
    }
    return state;
  }

  confirmOnline({device, route, observedRun}) {
    if (!this.virtualDownload || device !== "MotorPLC" || route !== "PLCSIM" || observedRun !== true) {
      throw new Error("Confirm successful virtual download, MotorPLC and green RUN before I/O");
    }
    this.virtualOnline = true;
  }

  consume(view) {
    if (this.last?.view !== view) throw new Error("Observe the intended window before each action");
    const state = this.last.state;
    this.last = null;
    return state;
  }

  async click(action, {observedLabel, device, route, x, y, screenshotIndex = 0, elementIndex, clickCount = 1}) {
    const [label, view] = ACTIONS.get(action) ?? [];
    if (!label?.test(observedLabel) || device !== "MotorPLC") throw new Error("Target or control label is unconfirmed");
    if (clickCount !== 1 && clickCount !== 2) throw new Error("Use one click or a double-click");
    if (["search-virtual", "select-virtual", "preview-virtual"].includes(action)
      && route !== "PLCSIM") throw new Error("Extended download requires an observed PLCSIM interface");
    if (action === "download-done" && !this.virtualPreview) {
      throw new Error("Missing this session's TIA virtual download preview");
    }
    if (["cpu-run", "sim-project-view", "go-online", "cpu-stop"].includes(action) && !this.virtualDownload) {
      throw new Error("Missing this session's successful TIA virtual download result");
    }
    if (action.startsWith("force-") && !this.virtualOnline) throw new Error("Input is restricted to proven local PLCSIM");
    const state = this.consume(view);
    let click;
    if (Number.isInteger(elementIndex)) {
      if (!state.accessibility?.tree?.split("\n").some(line => line.trim().startsWith(elementIndex + " "))) {
        throw new Error("Element index is missing from the current tree");
      }
      click = {element_index: elementIndex};
    } else {
      const screenshot = state.screenshots?.[screenshotIndex];
      if (!screenshot || !Number.isInteger(screenshot.width) || !Number.isInteger(screenshot.height)
        || !Number.isInteger(x) || !Number.isInteger(y)
        || x < 0 || y < 0 || x >= screenshot.width || y >= screenshot.height) {
        throw new Error("Coordinate is outside the current TIA/PLCSIM capture");
      }
      click = {screenshotId: screenshot.id, x, y};
    }
    await this.sky.click({window: state.window, ...click, click_count: clickCount});
    if (action === "download-virtual") this.virtualPreview = true;
    if (action === "download-done") this.virtualDownload = true;
    if (action === "go-offline" || action === "cpu-stop") this.virtualOnline = false;
    return await this.observe(view, Boolean(state.accessibility));
  }

  async enterForceByte(step, {observedAddress, observedFocus}) {
    if (!this.virtualOnline || observedAddress !== "%IB0:P" || observedFocus !== "强制值"
      || !/^16#[0-9A-F]{2}$/.test(step.input_byte)) {
      throw new Error("Observe the exact virtual input byte and its focused value cell first");
    }
    const state = this.consume("portal");
    await this.sky.type_text({window: state.window, text: step.input_byte});
    return await this.observe("portal", Boolean(state.accessibility));
  }

  async enterForceAddress({observedFocus}) {
    if (!this.virtualOnline || observedFocus !== "地址") throw new Error("Select the address cell of the virtual force table");
    const state = this.consume("portal");
    await this.sky.type_text({window: state.window, text: "%IB0:P"});
    return await this.observe("portal", Boolean(state.accessibility));
  }

  async commitForceCell({observedFocus}) {
    if (!this.virtualOnline || !["地址", "强制值"].includes(observedFocus)) {
      throw new Error("Only an observed virtual force-table cell can be committed");
    }
    const state = this.consume("portal");
    await this.sky.press_key({window: state.window, key: "Enter"});
    return await this.observe("portal", Boolean(state.accessibility));
  }

  async prepareForceByte(step, {valueCell, startButton}) {
    const target = {device: "MotorPLC"};
    if (!this.virtualOnline || !/^16#[0-9A-F]{2}$/.test(step.input_byte)) {
      throw new Error("An online virtual CPU and an exact hexadecimal input byte are required");
    }
    await this.waitForEditor("force");
    await this.click("force-table", {...target, ...valueCell, observedLabel: "强制值", clickCount: 2});
    await this.enterForceByte(step, {observedAddress: "%IB0:P", observedFocus: "强制值"});
    await this.commitForceCell({observedFocus: "强制值"});
    return this.click("force-start", {...target, ...startButton, observedLabel: "全部强制"});
  }

  async readDiagnostics(tab) {
    if (!this.virtualOnline) throw new Error("Diagnostic reads are restricted to proven local PLCSIM");
    return this.openEditor("diagnostic", tab);
  }

  editorReady(state, editor) {
    const markers = editor === "force"
      ? [/pane .*ForceViewerEditorFrame/, /1:Address.*Value: %IB0:P(?:\s|$)/]
      : [/HeaderControl Value: DB_Diagnostics(?:\s|$)/, /MonitorValueColumn.*Value: 监视值/];
    return markers.every(marker => marker.test(state.accessibility?.tree ?? ""));
  }

  async openEditor(editor, coordinates) {
    const state = await this.observe("portal", true);
    if (this.editorReady(state, editor)) return state;
    const force = editor === "force";
    const tabSuffix = force ? "\\强制表" : "\\DB_Diagnostics";
    const tab = state.accessibility?.tree?.split("\n").find(line =>
      /\d+ button\s/.test(line) && line.trimEnd().endsWith(tabSuffix));
    const index = tab?.trim().match(/^\d+/)?.[0];
    const target = index === undefined ? coordinates : {elementIndex: Number(index)};
    await this.click(force ? "force-table" : "diagnostics", {...target, device: "MotorPLC",
      observedLabel: force ? "强制表" : "DB_Diagnostics [DB1]"});
    return this.waitForEditor(editor);
  }

  async waitForEditor(editor) {
    for (let attempt = 0; attempt < 4; attempt++) {
      const state = await this.observe("portal", true);
      if (this.editorReady(state, editor)) return state;
      await new Promise(resolve => setTimeout(resolve, 150));
    }
    throw new Error("Expected an active " + editor + " editor before continuing");
  }

  async replaceAndRead(step, layout, capture) {
    await this.openEditor("force", layout.forceTab);
    const preview = await this.prepareForceByte(step, layout);
    const prompts = preview.screenshots.filter(s => s.width === layout.replacement.width
      && s.height === layout.replacement.height);
    if (prompts.length !== 1 || preview.screenshots.length !== 2) {
      throw new Error("The calibrated MotorPLC replacement prompt was not observed; input was not replaced");
    }
    const tree = preview.accessibility?.tree;
    if (tree?.includes("全部强制 (0710:") && !tree.includes("替换强制")) {
      throw new Error("The current prompt is not the MotorPLC replacement prompt");
    }
    const promptIndex = preview.screenshots.indexOf(prompts[0]);
    await capture("prompt", preview, promptIndex);
    const submittedAt = Date.now();
    const input = await this.click("force-confirm", {device: "MotorPLC", observedLabel: "替换强制 MotorPLC",
      screenshotIndex: promptIndex, x: layout.replacement.x, y: layout.replacement.y});
    if (input.screenshots.length !== 1) throw new Error("Unexpected window after virtual force replacement");
    await capture("input", input, 0);
    const diagnostic = await this.readDiagnostics(layout.diagnosticTab);
    const elapsedMs = Date.now() - submittedAt;
    await capture("diagnostic", diagnostic, 0);
    return {inputByte: step.input_byte, observedAfterMs: elapsedMs};
  }
}
