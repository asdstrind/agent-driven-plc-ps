**简体中文** · [English](stable-mcp.en.md)　 · 　[TIA V16 Skill](../SKILL.md)

# 稳定版 V16 MCP 60 项工具

下文的 60 个工具与本机 v3.3.0.0 STDIO `tools/list` 逐项对应：审计时把服务返回的 `tools.json`（60 项）与下文 `##` 标题做过双向 diff，无缺项、无多项。参数以该 schema 为准，**必填**和可选来自 JSON Schema。V17 contract 是服务内部契约名称，不能用来改变工作目标版本。服务描述是能力契约；“已有 V16 原生工作流实录”只覆盖实际调用过的对象类型和步骤，不扩大为全部语义已验证。

## 调用约定

- 读工具直接调用；写工具默认 `dryRun=true` 只预览。执行需 `dryRun=false` + `confirm=true` + `expectedProjectFile`，部分还要求 `expectedPlanHash`（64 位十六进制）或 `expectedInventoryHash`。
- 回执看 `meta.executed`、`meta.projectFile`、`affectedNames`；编译工具看 `state`、`errorCount`、`warningCount` 和嵌套消息。`nativeAcceptance` 恒为 `unverified`，`serverCommit` 恒为 `never`，不是成功证明。
- 路径参数用工程内路径（如 `devices/MotorPLC/MotorPLC`、`Main`），不要传文件名。`expectedProjectFile` 用 AP16 绝对路径。
- 同一宿主会话的写操作按返回顺序执行；`Disconnect` 后宿主终止，后续调用必须新会话。

## 本次实测清单

| 工具 | 本机证据（`D:\PLC\docs\plc-functional-v16-evidence\`） |
| --- | --- |
| ListPortalProcessProjects / Connect / AttachToOpenProject / Disconnect | `fb.log`、`tags.log`、`reopen.log` |
| CreateProject / SaveProject / CloseProject / OpenProject | `mcp-create.json`、`reopen.log` |
| CreatePlcTagTable / CreatePlcTag / ReadPlcTags | `tags.log`、`stable-reopen\inventory.json` |
| ImportPlcExternalSource / GenerateBlocksFromExternalSource | `data.log`、`instance.log`、`diag.log` |
| ImportBlock | `fb-rail.log`、`main.log`（导入哈希与示例文件一致） |
| CompileAndDiagnosePlc | `compile.log`、`stable-compile\software-compile.json` |
| GetProject / GetBlocks / GetBlockInfo / GetPlcTagTables | `stable-reopen\inventory.json`、`reopen.log` |
| ExportBlock | `reopen.log`、`stable-reopen\exported\*.xml` |

本次未调用、仍按“已发现契约，未逐项验证”处理：Bootstrap、RunCapabilitySelfTest、ImportBlocksFromDirectory、ImportPlcProgramFromDirectory、ExportBlocks/ExportTypes、ExportPlcWatchTable、ExportTechnologyObject、DeletePlcExternalSource、CreatePlcUserConstant、GetSoftwareTree、GetTypes/GetTypeInfo、ReadPlcSystemConstants/ReadPlcUserConstants 等。

## 目录索引

- **会话与工程**：AttachToOpenProject、Bootstrap、CloseProject、Connect、CreateProject、DiagnosePortalConnectReadiness、Disconnect、GetProject、GetProjectTree、GetState、ListPortalProcessProjects、OpenProject、SaveProject
- **变量、常量与标签表**：CreatePlcTag、CreatePlcTagTable、CreatePlcUserConstant、ExportPlcTagTable、GetPlcTagTables、ImportPlcTagTable、ReadPlcSystemConstants、ReadPlcTags、ReadPlcUserConstants
- **块、类型与外部源**：ExportBlock、ExportBlocks、ExportType、ExportTypes、GenerateBlocksFromExternalSource、GetBlockInfo、GetBlocks、GetBlocksWithHierarchy、GetPlcExternalSources、GetSoftwareInfo、GetSoftwareTree、GetTypeInfo、GetTypes、ImportBlock、ImportBlocksFromDirectory、ImportPlcExternalSource、ImportPlcProgramFromDirectory、ImportType、DeletePlcExternalSource
- **离线 XML 生成与计划**：BuildFlgNetCallXml、BuildPlcGlobalDbXml、BuildPlcSymbolManifestFromXmlPath、BuildPlcTagTableXml、BuildPlcUdtXml、BuildStructuredTextXml、ComposePlcFbBlockXml、ComposePlcFcBlockXml、ComposePlcLadFcBlockXml、PlanArtifactImportOrder、PlanPlcExternalSourceImport
- **编译、诊断与能力查询**：CompileAndDiagnosePlc、CompileSoftware、GetToolUsage、RunCapabilitySelfTest
- **特殊对象**：ExportPlcWatchTable、GetPlcWatchTables、ExportTechnologyObject、GetTechnologyObjects

## 基线

- 原始 60 项 schema：`D:\PLC\docs\workbench-v16-evidence\simulation-interface\tools.json`（SHA-256 `11E74D79CE8CFDE2D0CE84167B9B4F30EB7EBB275193BC7EA3E5200C2D4BC1EF`）
- 部署与验收：`D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`
- 本次工程原始实录：`D:\PLC\docs\plc-functional-v16-evidence\`
- 会话、权限与工具链：`D:\PLC\skills\tia-portal-v16\references\environment.md`

## AttachToOpenProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Bind an existing project/session only when both projectName and exact expectedProjectFile match; borrowed targets cannot be closed.

- `projectName`，`string`，**必填**。Exact foundation argument: projectName
- `expectedProjectFile`，`string`，**必填**。Exact foundation argument: expectedProjectFile

## Bootstrap

已发现契约，未逐项验证 V16 原生行为。[passive host candidate; upstream response incompatible] Managed registration/schema/source-protocol diagnostics only. No worker call, launch, attach, group inspection/repair, filesystem or persistent settings. Installed API/SDK, permission and native readiness remain not-probed. Native flags and automation-context options are unsupported.

无参数。

## BuildFlgNetCallXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory V21 LAD FC-call candidate generation with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `flgNetJson`，`string`，**必填**。Bounded call {callName,parameters:[]} or block {blockName,blockNumber,networks:[{callJson:call}]}; optional inputs/outputs. Exact Input/Output directions; constant source must be explicit; omitted sourceKind means global; simple symbol components. 64 networks, 1000 total parameters, 1000 interface members, strings <=4096. No raw XML, paths, caller UIds or other LAD elements. See legacy-offline-ladder-candidate.md.
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Exact explicit V21 candidate output; independent of host selection. No conversion.

## BuildPlcGlobalDbXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory XML generation. Flat GlobalDB generation uses the explicitly selected release's interface schema. Candidate declaration XML. Runtime XSD validation and native TIA import have NOT RUN. Not import-ready; the supplied PublicAPI XSD covers interface fragments, not the whole document or CPU/type semantics. No file reads/writes, connection or worker calls.

- `globalDbJson`，`string`，**必填**。JSON {dbName,dbNumber:positive integer,staticMembers:[{name,datatype,externalWritable?:boolean,commentZhCn?:string,startValue?:string}]}; flat members, 1..1000 rows, strings <=4096. Aliases documented in legacy-offline-composition-candidate.md.
- `outputReleaseKey`，`string`，**必填**。允许值 ["14sp1", "15.1", "16", "17", "18", "19", "20", "21"]。Exact explicit candidate output release; independent of host selection. GlobalDB supports 14sp1, 15.1 and 16-21; StructuredText remains V21 only. No XML conversion.

## BuildPlcSymbolManifestFromXmlPath

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] Read an explicit bounded list of XML exports in a caller-owned immutable snapshot. Extract tag and GlobalDB symbol declarations only. No directory enumeration, file writes, TIA, worker, network, XML schema validation, import validation or program-semantic certification. Not safe for concurrently hostile filesystem mutation.

- `inputRoot`，`string`，**必填**。Existing absolute caller-owned immutable snapshot directory; no root directory or symlink/reparse-point ancestry.
- `files`，`array[string]`，**必填**。Exact slash-separated relative XML file paths. No traversal, globbing, case aliases or recursive discovery. <=1 MiB/file, <=8 MiB total.
- `expectedOrigin`，`string`，**必填**。允许值 ["caller-owned-immutable-export-snapshot"]。Required caller attestation of snapshot ownership and immutability during the read; not authentication or proof of export provenance.

## BuildPlcTagTableXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] Generate XML in memory only; outputReleaseKey explicitly selects its format independently of the host release. V21 candidate XML only. Target-installed Siemens XSD validation and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility is claimed. JSON supports flat UDT members or PLC tags only; no unknown fields or conflicting aliases.

- `tagTableJson`，`string`，**必填**
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Required exact candidate output format, never inferred from the host release. Runtime XSD and native import validation are separate.

## BuildPlcUdtXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] Generate XML in memory only; outputReleaseKey explicitly selects its format independently of the host release. Flat UDT generation supports 14sp1, 15.1 and 16-21, with their target interface schema. Candidate declaration XML. Runtime XSD validation and native TIA import have NOT RUN. Not import-ready; the supplied PublicAPI XSD covers interface fragments, not the whole document or CPU/type semantics. JSON supports flat UDT members or PLC tags only; no unknown fields or conflicting aliases.

- `udtJson`，`string`，**必填**
- `outputReleaseKey`，`string`，**必填**。允许值 ["14sp1", "15.1", "16", "17", "18", "19", "20", "21"]。Required exact candidate output format, never inferred from the host release. Runtime XSD and native import validation are separate.

## BuildStructuredTextXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory XML generation. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `structuredTextJson`，`string`，**必填**。JSON {firstUid?:1..1000000000,operations:[{op,...}]}; if/elsif/else/endif, assignment (target and exactly one source or value), token, blank, newline, global/local/symbol/literal, line items. 1..1000 rows; strings <=4096; no unknown, duplicate or conflicting fields. Candidate generation, not SCL validation.
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Exact explicit candidate output release; independent of host selection. GlobalDB supports 14sp1, 15.1 and 16-21; StructuredText remains V21 only. No XML conversion.
- `innerOnly`，`boolean`，可选。默认 false。Return inner XML in StructuredText/v4 namespace context instead of the enclosing StructuredText element.

## CloseProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Close only an unmodified project/local session opened by this worker. No implicit save, discard, commit or TIA termination.

- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## CompileAndDiagnosePlc

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-compile-safe-v1] Actual counts plus error/warning/info diagnostics, preserving summary lines in raw messages. Preview by default; exact project confirmation required for execution.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `password`，`string`，可选。默认 ""。Exact foundation argument: password
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## CompileSoftware

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-compile-safe-v1] Preview by default. Actual PLC compilation returns native counts and nested messages; no download. Nonempty safety password requires supplied V17+ SafetyAdministration API and service; never ignored.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `password`，`string`，可选。默认 ""。Exact foundation argument: password
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ComposePlcFbBlockXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory V21 SCL block composition with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `fbBlockJson`，`string`，**必填**。JSON {blockName,blockNumber,inputs:[],outputs:[],structuredText:{operations:[...]}}; FB also allows optional inouts/statics/temps. FC requires inputs/outputs arrays (empty allowed); FB interface arrays optional. Flat members {name,datatype,commentZhCn?}; 1000 members total; strings <=4096. Raw XML rejected. Exact aliases and comments documented in legacy-offline-block-composition-candidate.md.
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Exact explicit V21 candidate output; independent of host selection. No conversion.

## ComposePlcFcBlockXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory V21 SCL block composition with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `fcBlockJson`，`string`，**必填**。JSON {blockName,blockNumber,inputs:[],outputs:[],structuredText:{operations:[...]}}; FB also allows optional inouts/statics/temps. FC requires inputs/outputs arrays (empty allowed); FB interface arrays optional. Flat members {name,datatype,commentZhCn?}; 1000 members total; strings <=4096. Raw XML rejected. Exact aliases and comments documented in legacy-offline-block-composition-candidate.md.
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Exact explicit V21 candidate output; independent of host selection. No conversion.

## ComposePlcLadFcBlockXml

已发现契约，未逐项验证 V16 原生行为。[offline candidate; native unverified] In-memory V21 LAD FC-call candidate generation with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `ladFcBlockJson`，`string`，**必填**。Bounded call {callName,parameters:[]} or block {blockName,blockNumber,networks:[{callJson:call}]}; optional inputs/outputs. Exact Input/Output directions; constant source must be explicit; omitted sourceKind means global; simple symbol components. 64 networks, 1000 total parameters, 1000 interface members, strings <=4096. No raw XML, paths, caller UIds or other LAD elements. See legacy-offline-ladder-candidate.md.
- `outputReleaseKey`，`string`，**必填**。允许值 ["21"]。Exact explicit V21 candidate output; independent of host selection. No conversion.

## Connect

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Explicit existing process ID required; no launch or process ownership. Repeated attach refused.

- `processId`，`integer`，**必填**。Exact foundation argument: processId

## CreatePlcTag

已有 V16 原生工作流实录。[PLC foundation; native unverified] Create one tag declaration; no online write.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `table`，`string`，**必填**。Exact foundation argument: table
- `name`，`string`，**必填**。Exact foundation argument: name
- `dataType`，`string`，**必填**。Exact foundation argument: dataType
- `address`，`string`，**必填**。Exact foundation argument: address
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## CreatePlcTagTable

已有 V16 原生工作流实录。[PLC foundation; native unverified] Create one PLC tag table; collisions refused.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `group`，`string`，**必填**。Exact foundation argument: group
- `name`，`string`，**必填**。Exact foundation argument: name
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## CreatePlcUserConstant

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] Create one user constant.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `table`，`string`，**必填**。Exact foundation argument: table
- `name`，`string`，**必填**。Exact foundation argument: name
- `dataType`，`string`，**必填**。Exact foundation argument: dataType
- `value`，`string`，**必填**。Exact foundation argument: value
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## CreateProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Preview creation in an existing parent directory; no project/session replacement.

- `directoryPath`，`string`，**必填**。Exact foundation argument: directoryPath
- `projectName`，`string`，**必填**。Exact foundation argument: projectName
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## DeletePlcExternalSource

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [bounded-delete-candidate] Delete one exact uniquely named ordinary offline PLC root external source. Empty groupPath only; no extension or case fallback. Preview complete inventory and session identity/hash; apply requires expectedPlanHash, confirm and expectedProjectFile. One native call, verified removal, unknown outcome poisons session. No generation, compilation, automatic save or rollback; filesystem/recovery effects and native acceptance unverified.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `externalSourceName`，`string`，**必填**。Exact foundation argument: externalSourceName
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## DiagnosePortalConnectReadiness

已观察元数据返回，仅证明只读诊断。[PLC foundation; native unverified] [runtime-query-candidate] Explicit processId metadata diagnosis without attach. Found never proves readiness or permission; those remain unknown/not-probed. No startup, repairs or project open.

- `processId`，`integer`，**必填**。Exact foundation argument: processId

## Disconnect

已有 V16 原生工作流实录。[PLC foundation; native unverified] [acknowledged-disconnect-candidate] End this worker session by detaching only a proven non-owning existing-process attachment. No project required; no save, project close, launch or automatic reconnect. Idle disconnect never starts a worker. Subsequent Attach requires a new explicit session. Native acceptance NOT RUN.

无参数。

## ExportBlock

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-exchange-safe-v1] Export consistent native block XML into an existing directory; optional existing subdirectories preserve groups. Never overwrites. V14 SP1 SCL XML contains interfaces only, not a full program backup. Preview by default.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `blockPath`，`string`，**必填**。Exact foundation argument: blockPath
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `preservePath`，`boolean`，可选。默认 false。Exact foundation argument: preservePath
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportBlocks

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [bounded-batch-xml-v1] Exact ordinary standard PLC/group scope; complete bounded inventory, recursive opt-in. Preview first; execution requires inventory hash, confirmation and exact project. Original XML numbers/symbols unchanged; no overwrite or retry; partial outcomes retained. Native unverified.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `recursive`，`boolean`，可选。默认 false。Exact foundation argument: recursive
- `maxItems`，`integer`，可选。默认 128。Exact foundation argument: maxItems
- `expectedInventoryHash`，`string`，可选。默认 ""。Exact foundation argument: expectedInventoryHash
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportPlcTagTable

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-exchange-safe-v1] Export one root-group tag table to a new XML file. Preview by default.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `tagTableName`，`string`，**必填**。Exact foundation argument: tagTableName
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportPlcWatchTable

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [special-export-candidate] Exact canonical ordinary PLC watch-table path; root/user groups, no force tables. Preview has zero file writes. Confirmed apply requires exact project and expectedPlanHash. ExportOptions.None; no overwrite, snapshots or retry. V16–21 manual-backed method source; V15.1 is signature-verified but preview only pending semantics.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `watchTableName`，`string`，**必填**。Exact foundation argument: watchTableName
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportTechnologyObject

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [special-export-candidate] Exact canonical TO path; root-only before V19, user groups from V19. Preview first; apply requires exact project, confirmation and expectedPlanHash, consistent supported TO and scoped offline target. Native XML unchanged, ExportOptions.None, no snapshots. V16–20 manual-backed source; other releases signature-verified but preview only until export semantics close.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `toName`，`string`，**必填**。Exact foundation argument: toName
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportType

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-exchange-safe-v1] Export consistent native type XML into an existing directory. Never overwrites. Preview by default.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `typePath`，`string`，**必填**。Exact foundation argument: typePath
- `preservePath`，`boolean`，可选。默认 false。Exact foundation argument: preservePath
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ExportTypes

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [bounded-batch-xml-v1] Exact ordinary standard PLC/group scope; complete bounded inventory, recursive opt-in. Preview first; execution requires inventory hash, confirmation and exact project. Original XML numbers/symbols unchanged; no overwrite or retry; partial outcomes retained. Native unverified.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `exportPath`，`string`，**必填**。Exact foundation argument: exportPath
- `recursive`，`boolean`，可选。默认 false。Exact foundation argument: recursive
- `maxItems`，`integer`，可选。默认 128。Exact foundation argument: maxItems
- `expectedInventoryHash`，`string`，可选。默认 ""。Exact foundation argument: expectedInventoryHash
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## GenerateBlocksFromExternalSource

已有 V16 原生工作流实录。[PLC foundation; native unverified] Generate blocks/UDTs from one exact root source name. Existing blocks may be overwritten. Preview reviews source identity and block/type inventory, not source contents; confirm exact project and plan hash. V15.1+ uses GenerateBlockOption.None and reads native returned objects; V14 SP1 returns only before/after inventory observations. Generation is not a full PLC compile; next call CompileAndDiagnosePlc and check diagnostics.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `externalSourceName`，`string`，**必填**。Exact foundation argument: externalSourceName
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## GetBlockInfo

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-object-read-safe-v1; manual reconciliation pending] Read exact group-qualified block details; no fallback or write.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `blockPath`，`string`，**必填**。Exact foundation argument: blockPath

## GetBlocks

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-read-safe-v1] V17 block fields and case-insensitive regex. Accepts unique PLC/device/group aliases or exact address; rejects ambiguity and unused path segments.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `regexName`，`string`，可选。默认 ""。Exact foundation argument: regexName

## GetBlocksWithHierarchy

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-read-safe-v1] Actual nested block groups, including empty groups. Accepts unique PLC/device/group aliases or exact address; ambiguity is an error.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetPlcExternalSources

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-external-source-read-v1] Root external-source names only; no source file contents, software-unit traversal or block generation. Native read failures are errors, not empty success.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetPlcTagTables

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-read-safe-v1] V17 root-group tag-table name list. Accepts unique PLC/device/group aliases or exact address; native failures are errors, not empty success.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetPlcWatchTables

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [supplementary-read-candidate] V15.1–V21 ordinary PLC root/user-group escaped watch-table paths; no force tables or values. V14 SP1 API lacks this property; typed adapters compiled; native acceptance pending.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] List projects and API-supported local sessions with exact file identities and attributes.

无参数。

## GetProjectTree

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Actual device groups, devices, nested items and software, including ungrouped devices and exact software paths.

无参数。

## GetSoftwareInfo

已有 V16 原生工作流实录。[PLC foundation; native unverified] [software-read-candidate] Ordinary PLC Name, Attributes and Description with exact software identity; no live values. Windows typed rebuild/native acceptance pending.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetSoftwareTree

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [software-read-candidate] Ordinary PLC root/user block and type tree with exact addresses, including empty groups. System groups and software units excluded; incomplete traversal fails. Windows typed rebuild/native acceptance pending.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetState

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [runtime-query-candidate] Cached attachment/project state only; IsAttached is not live connection proof. No runtime attach, project query or rebind. PID identity remains unverified.

无参数。

## GetTechnologyObjects

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [supplementary-read-candidate] V14 SP1–V21 ordinary PLC technology metadata; root-only through V18, root/user groups V19–V21. Unavailable optional attributes reported; no live values. Typed adapters compiled; native acceptance pending.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath

## GetToolUsage

已发现契约，未逐项验证 V16 原生行为。Unified tool and programming examples for this release: exact contracts, parameter sources and result interpretation. toolName selects a tool; language lists code examples; exampleId reads full files/steps. query/documentId searches/reads official source. Embedded data only.

- `toolName`，`string`，可选。默认 ""。Exact available tool name. Do not combine with query or documentId.
- `query`，`string`，可选。默认 ""。Words to search in official source text.
- `documentId`，`string`，可选。默认 ""。Exact reference ID from a tool's officialReference.documents or search.
- `operation`，`string`，可选。默认 ""。Action/operation from the selected tool's operations list; foundation contracts currently have separate tool names instead.
- `language`，`string`，可选。默认 ""。Programming language/format from the library, e.g. scl or udt.
- `exampleId`，`string`，可选。默认 ""。Exact example ID; reads complete files or steps with release requirements.
- `offset`，`integer`，可选。默认 0
- `limit`，`integer`，可选。默认 80

## GetTypeInfo

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-object-read-safe-v1; manual reconciliation pending] Read exact group-qualified PLC type details; no fallback or write.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `typePath`，`string`，**必填**。Exact foundation argument: typePath

## GetTypes

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-read-safe-v1] V17 type fields and case-insensitive regex. Accepts unique PLC/device/group aliases or exact address; rejects ambiguity and unused path segments.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `regexName`，`string`，可选。默认 ""。Exact foundation argument: regexName

## ImportBlock

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-exchange-safe-v1] Native XML import into exact group; V14 SCL interface-only XML cannot restore or replace full programs; empty group means root. No version rewrite or fallback. Preview by default; overwrite defaults false.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `importPath`，`string`，**必填**。Exact foundation argument: importPath
- `overwrite`，`boolean`，可选。默认 false。Exact foundation argument: overwrite
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ImportBlocksFromDirectory

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [bounded-batch-import-candidate] Top directory XML only, exact ordinary PLC/group. One object per file; no overwrite, repair, inferred dependencies or rollback. Preview defaults true; apply requires complete importOrder, expectedPlanHash, confirmation and exact project. Native None; first failure stops with partial results. Windows SDK/native unverified.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `dir`，`string`，**必填**。Exact foundation argument: dir
- `regexName`，`string`，可选。默认 ""。Exact foundation argument: regexName
- `overwrite`，`boolean`，可选。默认 false。Exact foundation argument: overwrite
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `importOrder`，`array[string]`，可选。默认 []。Exact foundation argument: importOrder
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `maxItems`，`integer`，可选。默认 128。Exact foundation argument: maxItems
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ImportPlcExternalSource

已有 V16 原生工作流实录。[PLC foundation; native unverified] Import one ASCII .scl/.awl/.db/.udt file into the ordinary PLC external-source root (groupPath empty). Preview then confirm the exact project and returned plan hash. Calls CreateFromFile(filename,fullPath) once, reads back the actual SourceName; pass that name to generation. Existing source names are refused. Source text is not compiled by import.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `filePath`，`string`，**必填**。Exact foundation argument: filePath
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ImportPlcProgramFromDirectory

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [bounded-batch-import-candidate] Recursive bounded ordinary block/UDT/tag-table XML import, not a complete program restore. Exact existing target groups; one object per file; native None. Preview=true and compileAfter=false defaults differ from upstream. compileAfter, overwrite, technology and failure continuation are refused before imports. Caller order is dependency-unverified; native acceptance pending.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `sourceDir`，`string`，**必填**。Exact foundation argument: sourceDir
- `typeGroupPath`，`string`，可选。默认 ""。Exact foundation argument: typeGroupPath
- `tagFolderPath`，`string`，可选。默认 ""。Exact foundation argument: tagFolderPath
- `technologyFolderPath`，`string`，可选。默认 ""。Exact foundation argument: technologyFolderPath
- `blockGroupPath`，`string`，可选。默认 ""。Exact foundation argument: blockGroupPath
- `regexName`，`string`，可选。默认 ""。Exact foundation argument: regexName
- `compileAfter`，`boolean`，可选。默认 false。Exact foundation argument: compileAfter
- `stopOnImportFailure`，`boolean`，可选。默认 true。Exact foundation argument: stopOnImportFailure
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `importOrder`，`array[string]`，可选。默认 []。Exact foundation argument: importOrder
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `overwrite`，`boolean`，可选。默认 false。Exact foundation argument: overwrite
- `maxItems`，`integer`，可选。默认 128。Exact foundation argument: maxItems
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ImportPlcTagTable

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-exchange-safe-v1] Native table XML import into exact folder. No fallback. Preview and no overwrite by default.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `folderPath`，`string`，**必填**。Exact foundation argument: folderPath
- `importPath`，`string`，**必填**。Exact foundation argument: importPath
- `overwrite`，`boolean`，可选。默认 false。Exact foundation argument: overwrite
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ImportType

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [v17-exchange-safe-v1] Native type XML import into exact group. No version rewrite. Preview and no overwrite by default.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `importPath`，`string`，**必填**。Exact foundation argument: importPath
- `overwrite`，`boolean`，可选。默认 false。Exact foundation argument: overwrite
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ListPortalProcessProjects

已有 V16 原生工作流实录。[PLC foundation; native unverified] [runtime-query-candidate] Detached read of this release's process metadata; acquisition time is snapshot time, not process start. Separate OS start UTC is observation-only and may be unknown; no attach, launch or stable identity guarantee.

无参数。

## OpenProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Preview opening an exact-version .ap file or API-supported .als local session. No replacement, upgrade, server-open or commit.

- `path`，`string`，**必填**。Exact foundation argument: path
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## PlanArtifactImportOrder

已发现契约，未逐项验证 V16 原生行为。Offline dependency-first import planning shared across every release. artifactsJson is an array of Id, Target, Priority, Dependencies; 1..256 unique IDs. Missing/cyclic dependencies return no order. Explicit dependencies override priority. Does not infer dependencies, access files/TIA or import. Reuses the MIT EidoTiaWorkbench planner.

- `artifactsJson`，`string`，**必填**

## PlanPlcExternalSourceImport

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [external-source-plan-only] Compatibility preview for one allowlisted local ASCII SCL/AWL/DB/UDT file (4 MiB) and ordinary PLC root. This older planning contract never executes. Use ImportPlcExternalSource with its own preview and confirmation to import, then GenerateBlocksFromExternalSource and CompileAndDiagnosePlc. This call creates zero sources.

- `softwarePath`，`string`，**必填**。Exact foundation argument: softwarePath
- `groupPath`，`string`，**必填**。Exact foundation argument: groupPath
- `filePath`，`string`，**必填**。Exact foundation argument: filePath
- `allowedFilePath`，`string`，**必填**。Exact foundation argument: allowedFilePath
- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `expectedPlanHash`，`string`，可选。默认 ""。Exact foundation argument: expectedPlanHash
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile

## ReadPlcSystemConstants

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read system-constant Name/DataType and raw Value text; no hardware enumeration or online access. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `table`，`string`，**必填**。Exact foundation argument: table

## ReadPlcTags

已有 V16 原生工作流实录。[PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read tag declaration Name/DataType and logical address in Value; no online values. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `table`，`string`，**必填**。Exact foundation argument: table

## ReadPlcUserConstants

已发现契约，未逐项验证 V16 原生行为。[PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read user-constant Name/DataType and raw Value text; no expression evaluation. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`，`string`，**必填**。Exact foundation argument: plc
- `table`，`string`，**必填**。Exact foundation argument: table

## RunCapabilitySelfTest

已发现契约，未逐项验证 V16 原生行为。[passive host candidate; upstream response incompatible] Managed registration/schema/source-protocol diagnostics only. No worker call, launch, attach, group inspection/repair, filesystem or persistent settings. Installed API/SDK, permission and native readiness remain not-probed. Native flags and automation-context options are unsupported.

- `connectIfNeeded`，`boolean`，可选。允许值 [false]。默认 false。Only false is supported. Native checks/attach are unavailable in this passive host contract.
- `includeProjectTree`，`boolean`，可选。允许值 [false]。默认 false。Only false is supported. Native checks/attach are unavailable in this passive host contract.
- `inspectPortalProcesses`，`boolean`，可选。允许值 [false]。默认 false。Only false is supported. Native checks/attach are unavailable in this passive host contract.

## SaveProject

已有 V16 原生工作流实录。[PLC foundation; native unverified] [v17-project-safe-v1] Explicitly save the exact bound project/local session locally; no server commit. Preview by default.

- `dryRun`，`boolean`，可选。默认 true。Exact foundation argument: dryRun
- `confirm`，`boolean`，可选。默认 false。Exact foundation argument: confirm
- `expectedProjectFile`，`string`，可选。默认 ""。Exact foundation argument: expectedProjectFile
