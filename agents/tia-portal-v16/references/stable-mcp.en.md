[简体中文](stable-mcp.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Workbench V16 stable MCP reference · 60 tools

The section names match all 60 entries returned by the local v3.3.0.0 STDIO `tools/list`, checked in both directions against `tools.json`. Required and optional fields follow JSON Schema. The V17 contract string identifies an internal contract. Keep the V16 target. A recorded native run only covers the operations and objects actually exercised.

## Calling conventions

- Read operations can run directly. Writes default to `dryRun=true`. Execution requires `dryRun=false`, `confirm=true` and `expectedProjectFile`. Some operations require `expectedPlanHash` (64 hex digits) or `expectedInventoryHash`.
- Inspect `meta.executed`, `meta.projectFile` and `affectedNames`. For compilation also check `state`, `errorCount`, `warningCount` and nested messages. Fixed values `nativeAcceptance=unverified` and `serverCommit=never` do not establish success.
- Use in-project object paths such as `devices/MotorPLC/MotorPLC` or `Main`. Supply the absolute AP16 path in `expectedProjectFile`.
- Run writes sequentially in the same host session. `Disconnect` ends the host, so later calls need a fresh session.

## Observed calls

| Tool | Local evidence under `D:\PLC\docs\plc-functional-v16-evidence\` |
| --- | --- |
| ListPortalProcessProjects / Connect / AttachToOpenProject / Disconnect | `fb.log`, `tags.log`, `reopen.log` |
| CreateProject / SaveProject / CloseProject / OpenProject | `mcp-create.json`, `reopen.log` |
| CreatePlcTagTable / CreatePlcTag / ReadPlcTags | `tags.log`, `stable-reopen\inventory.json` |
| ImportPlcExternalSource / GenerateBlocksFromExternalSource | `data.log`, `instance.log`, `diag.log` |
| ImportBlock | `fb-rail.log`, `main.log` (import hash matched example) |
| CompileAndDiagnosePlc | `compile.log`, `stable-compile\software-compile.json` |
| GetProject / GetBlocks / GetBlockInfo / GetPlcTagTables | `stable-reopen\inventory.json`, `reopen.log` |
| ExportBlock | `reopen.log`, `stable-reopen\exported\*.xml` |

Discovered without individual native tests in this run include Bootstrap, RunCapabilitySelfTest, ImportBlocksFromDirectory, ImportPlcProgramFromDirectory, ExportBlocks/ExportTypes, ExportPlcWatchTable, ExportTechnologyObject, DeletePlcExternalSource, CreatePlcUserConstant, GetSoftwareTree, GetTypes/GetTypeInfo, ReadPlcSystemConstants/ReadPlcUserConstants.

## Index

- **Sessions and projects** · AttachToOpenProject, Bootstrap, CloseProject, Connect, CreateProject, DiagnosePortalConnectReadiness, Disconnect, GetProject, GetProjectTree, GetState, ListPortalProcessProjects, OpenProject, SaveProject
- **Tags, constants and tables** · CreatePlcTag, CreatePlcTagTable, CreatePlcUserConstant, ExportPlcTagTable, GetPlcTagTables, ImportPlcTagTable, ReadPlcSystemConstants, ReadPlcTags, ReadPlcUserConstants
- **Blocks, types and external sources** · ExportBlock, ExportBlocks, ExportType, ExportTypes, GenerateBlocksFromExternalSource, GetBlockInfo, GetBlocks, GetBlocksWithHierarchy, GetPlcExternalSources, GetSoftwareInfo, GetSoftwareTree, GetTypeInfo, GetTypes, ImportBlock, ImportBlocksFromDirectory, ImportPlcExternalSource, ImportPlcProgramFromDirectory, ImportType, DeletePlcExternalSource
- **Offline XML and planning** · BuildFlgNetCallXml, BuildPlcGlobalDbXml, BuildPlcSymbolManifestFromXmlPath, BuildPlcTagTableXml, BuildPlcUdtXml, BuildStructuredTextXml, ComposePlcFbBlockXml, ComposePlcFcBlockXml, ComposePlcLadFcBlockXml, PlanArtifactImportOrder, PlanPlcExternalSourceImport
- **Compilation and diagnostics** · CompileAndDiagnosePlc, CompileSoftware, GetToolUsage, RunCapabilitySelfTest
- **Special objects** · ExportPlcWatchTable, GetPlcWatchTables, ExportTechnologyObject, GetTechnologyObjects

## Reference files

- Original 60-tool schema · `D:\PLC\docs\workbench-v16-evidence\simulation-interface\tools.json` (SHA-256 `11E74D79CE8CFDE2D0CE84167B9B4F30EB7EBB275193BC7EA3E5200C2D4BC1EF`)
- Deployment and checks · `D:\PLC\docs\Automation Engineering Workbench V16 部署与验收.md`
- Native project recordings · `D:\PLC\docs\plc-functional-v16-evidence\`
- Sessions and permissions · `D:\PLC\skills\tia-portal-v16\references\environment.md`

## AttachToOpenProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Bind an existing project/session only when both projectName and exact expectedProjectFile match; borrowed targets cannot be closed.

- `projectName`, `string`, **Required**. Exact foundation argument: projectName
- `expectedProjectFile`, `string`, **Required**. Exact foundation argument: expectedProjectFile

## Bootstrap

Contract discovered. Native V16 behavior has no individual test. [passive host candidate; upstream response incompatible] Managed registration/schema/source-protocol diagnostics only. No worker call, launch, attach, group inspection/repair, filesystem or persistent settings. Installed API/SDK, permission and native readiness remain not-probed. Native flags and automation-context options are unsupported.

No arguments.

## BuildFlgNetCallXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory V21 LAD FC-call candidate generation with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `flgNetJson`, `string`, **Required**. Bounded call {callName,parameters:[]} or block {blockName,blockNumber,networks:[{callJson:call}]}; optional inputs/outputs. Exact Input/Output directions; constant source must be explicit; omitted sourceKind means global; simple symbol components. 64 networks, 1000 total parameters, 1000 interface members, strings <=4096. No raw XML, paths, caller UIds or other LAD elements. See legacy-offline-ladder-candidate.md.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Exact explicit V21 candidate output; independent of host selection. No conversion.

## BuildPlcGlobalDbXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory XML generation. Flat GlobalDB generation uses the explicitly selected release's interface schema. Candidate declaration XML. Runtime XSD validation and native TIA import have NOT RUN. Not import-ready; the supplied PublicAPI XSD covers interface fragments, not the whole document or CPU/type semantics. No file reads/writes, connection or worker calls.

- `globalDbJson`, `string`, **Required**. JSON {dbName,dbNumber:positive integer,staticMembers:[{name,datatype,externalWritable?:boolean,commentZhCn?:string,startValue?:string}]}; flat members, 1..1000 rows, strings <=4096. Aliases documented in legacy-offline-composition-candidate.md.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["14sp1", "15.1", "16", "17", "18", "19", "20", "21"]. Exact explicit candidate output release; independent of host selection. GlobalDB supports 14sp1, 15.1 and 16-21; StructuredText remains V21 only. No XML conversion.

## BuildPlcSymbolManifestFromXmlPath

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] Read an explicit bounded list of XML exports in a caller-owned immutable snapshot. Extract tag and GlobalDB symbol declarations only. No directory enumeration, file writes, TIA, worker, network, XML schema validation, import validation or program-semantic certification. Not safe for concurrently hostile filesystem mutation.

- `inputRoot`, `string`, **Required**. Existing absolute caller-owned immutable snapshot directory; no root directory or symlink/reparse-point ancestry.
- `files`, `array[string]`, **Required**. Exact slash-separated relative XML file paths. No traversal, globbing, case aliases or recursive discovery. <=1 MiB/file, <=8 MiB total.
- `expectedOrigin`, `string`, **Required**. Allowed values ["caller-owned-immutable-export-snapshot"]. Required caller attestation of snapshot ownership and immutability during the read; not authentication or proof of export provenance.

## BuildPlcTagTableXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] Generate XML in memory only; outputReleaseKey explicitly selects its format independently of the host release. V21 candidate XML only. Target-installed Siemens XSD validation and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility is claimed. JSON supports flat UDT members or PLC tags only; no unknown fields or conflicting aliases.

- `tagTableJson`, `string`, **Required**
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Required exact candidate output format, never inferred from the host release. Runtime XSD and native import validation are separate.

## BuildPlcUdtXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] Generate XML in memory only; outputReleaseKey explicitly selects its format independently of the host release. Flat UDT generation supports 14sp1, 15.1 and 16-21, with their target interface schema. Candidate declaration XML. Runtime XSD validation and native TIA import have NOT RUN. Not import-ready; the supplied PublicAPI XSD covers interface fragments, not the whole document or CPU/type semantics. JSON supports flat UDT members or PLC tags only; no unknown fields or conflicting aliases.

- `udtJson`, `string`, **Required**
- `outputReleaseKey`, `string`, **Required**. Allowed values ["14sp1", "15.1", "16", "17", "18", "19", "20", "21"]. Required exact candidate output format, never inferred from the host release. Runtime XSD and native import validation are separate.

## BuildStructuredTextXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory XML generation. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `structuredTextJson`, `string`, **Required**. JSON {firstUid?:1..1000000000,operations:[{op,...}]}; if/elsif/else/endif, assignment (target and exactly one source or value), token, blank, newline, global/local/symbol/literal, line items. 1..1000 rows; strings <=4096; no unknown, duplicate or conflicting fields. Candidate generation, not SCL validation.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Exact explicit candidate output release; independent of host selection. GlobalDB supports 14sp1, 15.1 and 16-21; StructuredText remains V21 only. No XML conversion.
- `innerOnly`, `boolean`, Optional. Default false. Return inner XML in StructuredText/v4 namespace context instead of the enclosing StructuredText element.

## CloseProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Close only an unmodified project/local session opened by this worker. No implicit save, discard, commit or TIA termination.

- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## CompileAndDiagnosePlc

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-compile-safe-v1] Actual counts plus error/warning/info diagnostics, preserving summary lines in raw messages. Preview by default; exact project confirmation required for execution.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `password`, `string`, Optional. Default "". Exact foundation argument: password
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## CompileSoftware

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-compile-safe-v1] Preview by default. Actual PLC compilation returns native counts and nested messages; no download. Nonempty safety password requires supplied V17+ SafetyAdministration API and service; never ignored.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `password`, `string`, Optional. Default "". Exact foundation argument: password
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ComposePlcFbBlockXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory V21 SCL block composition with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `fbBlockJson`, `string`, **Required**. JSON {blockName,blockNumber,inputs:[],outputs:[],structuredText:{operations:[...]}}; FB also allows optional inouts/statics/temps. FC requires inputs/outputs arrays (empty allowed); FB interface arrays optional. Flat members {name,datatype,commentZhCn?}; 1000 members total; strings <=4096. Raw XML rejected. Exact aliases and comments documented in legacy-offline-block-composition-candidate.md.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Exact explicit V21 candidate output; independent of host selection. No conversion.

## ComposePlcFcBlockXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory V21 SCL block composition with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `fcBlockJson`, `string`, **Required**. JSON {blockName,blockNumber,inputs:[],outputs:[],structuredText:{operations:[...]}}; FB also allows optional inouts/statics/temps. FC requires inputs/outputs arrays (empty allowed); FB interface arrays optional. Flat members {name,datatype,commentZhCn?}; 1000 members total; strings <=4096. Raw XML rejected. Exact aliases and comments documented in legacy-offline-block-composition-candidate.md.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Exact explicit V21 candidate output; independent of host selection. No conversion.

## ComposePlcLadFcBlockXml

Contract discovered. Native V16 behavior has no individual test. [offline candidate; native unverified] In-memory V21 LAD FC-call candidate generation with existing helpers. V21 candidate XML only. Target-installed Siemens XSD and TIA import validation have NOT RUN. Not import-ready; no lower-version compatibility or PLC program correctness is claimed. No file reads/writes, connection or worker calls.

- `ladFcBlockJson`, `string`, **Required**. Bounded call {callName,parameters:[]} or block {blockName,blockNumber,networks:[{callJson:call}]}; optional inputs/outputs. Exact Input/Output directions; constant source must be explicit; omitted sourceKind means global; simple symbol components. 64 networks, 1000 total parameters, 1000 interface members, strings <=4096. No raw XML, paths, caller UIds or other LAD elements. See legacy-offline-ladder-candidate.md.
- `outputReleaseKey`, `string`, **Required**. Allowed values ["21"]. Exact explicit V21 candidate output; independent of host selection. No conversion.

## Connect

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Explicit existing process ID required; no launch or process ownership. Repeated attach refused.

- `processId`, `integer`, **Required**. Exact foundation argument: processId

## CreatePlcTag

Recorded in a native V16 workflow. [PLC foundation; native unverified] Create one tag declaration; no online write.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `table`, `string`, **Required**. Exact foundation argument: table
- `name`, `string`, **Required**. Exact foundation argument: name
- `dataType`, `string`, **Required**. Exact foundation argument: dataType
- `address`, `string`, **Required**. Exact foundation argument: address
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## CreatePlcTagTable

Recorded in a native V16 workflow. [PLC foundation; native unverified] Create one PLC tag table; collisions refused.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `group`, `string`, **Required**. Exact foundation argument: group
- `name`, `string`, **Required**. Exact foundation argument: name
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## CreatePlcUserConstant

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] Create one user constant.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `table`, `string`, **Required**. Exact foundation argument: table
- `name`, `string`, **Required**. Exact foundation argument: name
- `dataType`, `string`, **Required**. Exact foundation argument: dataType
- `value`, `string`, **Required**. Exact foundation argument: value
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## CreateProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Preview creation in an existing parent directory; no project/session replacement.

- `directoryPath`, `string`, **Required**. Exact foundation argument: directoryPath
- `projectName`, `string`, **Required**. Exact foundation argument: projectName
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## DeletePlcExternalSource

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [bounded-delete-candidate] Delete one exact uniquely named ordinary offline PLC root external source. Empty groupPath only; no extension or case fallback. Preview complete inventory and session identity/hash; apply requires expectedPlanHash, confirm and expectedProjectFile. One native call, verified removal, unknown outcome poisons session. No generation, compilation, automatic save or rollback; filesystem/recovery effects and native acceptance unverified.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `externalSourceName`, `string`, **Required**. Exact foundation argument: externalSourceName
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## DiagnosePortalConnectReadiness

Metadata observed in read-only diagnostics only. [PLC foundation; native unverified] [runtime-query-candidate] Explicit processId metadata diagnosis without attach. Found never proves readiness or permission; those remain unknown/not-probed. No startup, repairs or project open.

- `processId`, `integer`, **Required**. Exact foundation argument: processId

## Disconnect

Recorded in a native V16 workflow. [PLC foundation; native unverified] [acknowledged-disconnect-candidate] End this worker session by detaching only a proven non-owning existing-process attachment. No project required; no save, project close, launch or automatic reconnect. Idle disconnect never starts a worker. Subsequent Attach requires a new explicit session. Native acceptance NOT RUN.

No arguments.

## ExportBlock

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-exchange-safe-v1] Export consistent native block XML into an existing directory; optional existing subdirectories preserve groups. Never overwrites. V14 SP1 SCL XML contains interfaces only, not a full program backup. Preview by default.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `blockPath`, `string`, **Required**. Exact foundation argument: blockPath
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `preservePath`, `boolean`, Optional. Default false. Exact foundation argument: preservePath
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportBlocks

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [bounded-batch-xml-v1] Exact ordinary standard PLC/group scope; complete bounded inventory, recursive opt-in. Preview first; execution requires inventory hash, confirmation and exact project. Original XML numbers/symbols unchanged; no overwrite or retry; partial outcomes retained. Native unverified.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `recursive`, `boolean`, Optional. Default false. Exact foundation argument: recursive
- `maxItems`, `integer`, Optional. Default 128. Exact foundation argument: maxItems
- `expectedInventoryHash`, `string`, Optional. Default "". Exact foundation argument: expectedInventoryHash
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportPlcTagTable

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-exchange-safe-v1] Export one root-group tag table to a new XML file. Preview by default.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `tagTableName`, `string`, **Required**. Exact foundation argument: tagTableName
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportPlcWatchTable

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [special-export-candidate] Exact canonical ordinary PLC watch-table path; root/user groups, no force tables. Preview has zero file writes. Confirmed apply requires exact project and expectedPlanHash. ExportOptions.None; no overwrite, snapshots or retry. V16–21 manual-backed method source; V15.1 is signature-verified but preview only pending semantics.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `watchTableName`, `string`, **Required**. Exact foundation argument: watchTableName
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportTechnologyObject

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [special-export-candidate] Exact canonical TO path; root-only before V19, user groups from V19. Preview first; apply requires exact project, confirmation and expectedPlanHash, consistent supported TO and scoped offline target. Native XML unchanged, ExportOptions.None, no snapshots. V16–20 manual-backed source; other releases signature-verified but preview only until export semantics close.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `toName`, `string`, **Required**. Exact foundation argument: toName
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportType

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-exchange-safe-v1] Export consistent native type XML into an existing directory. Never overwrites. Preview by default.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `typePath`, `string`, **Required**. Exact foundation argument: typePath
- `preservePath`, `boolean`, Optional. Default false. Exact foundation argument: preservePath
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ExportTypes

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [bounded-batch-xml-v1] Exact ordinary standard PLC/group scope; complete bounded inventory, recursive opt-in. Preview first; execution requires inventory hash, confirmation and exact project. Original XML numbers/symbols unchanged; no overwrite or retry; partial outcomes retained. Native unverified.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `exportPath`, `string`, **Required**. Exact foundation argument: exportPath
- `recursive`, `boolean`, Optional. Default false. Exact foundation argument: recursive
- `maxItems`, `integer`, Optional. Default 128. Exact foundation argument: maxItems
- `expectedInventoryHash`, `string`, Optional. Default "". Exact foundation argument: expectedInventoryHash
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## GenerateBlocksFromExternalSource

Recorded in a native V16 workflow. [PLC foundation; native unverified] Generate blocks/UDTs from one exact root source name. Existing blocks may be overwritten. Preview reviews source identity and block/type inventory, not source contents; confirm exact project and plan hash. V15.1+ uses GenerateBlockOption.None and reads native returned objects; V14 SP1 returns only before/after inventory observations. Generation is not a full PLC compile; next call CompileAndDiagnosePlc and check diagnostics.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `externalSourceName`, `string`, **Required**. Exact foundation argument: externalSourceName
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## GetBlockInfo

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-object-read-safe-v1; manual reconciliation pending] Read exact group-qualified block details; no fallback or write.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `blockPath`, `string`, **Required**. Exact foundation argument: blockPath

## GetBlocks

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-read-safe-v1] V17 block fields and case-insensitive regex. Accepts unique PLC/device/group aliases or exact address; rejects ambiguity and unused path segments.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `regexName`, `string`, Optional. Default "". Exact foundation argument: regexName

## GetBlocksWithHierarchy

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-read-safe-v1] Actual nested block groups, including empty groups. Accepts unique PLC/device/group aliases or exact address; ambiguity is an error.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetPlcExternalSources

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-external-source-read-v1] Root external-source names only; no source file contents, software-unit traversal or block generation. Native read failures are errors, not empty success.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetPlcTagTables

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-read-safe-v1] V17 root-group tag-table name list. Accepts unique PLC/device/group aliases or exact address; native failures are errors, not empty success.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetPlcWatchTables

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [supplementary-read-candidate] V15.1–V21 ordinary PLC root/user-group escaped watch-table paths; no force tables or values. V14 SP1 API lacks this property; typed adapters compiled; native acceptance pending.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] List projects and API-supported local sessions with exact file identities and attributes.

No arguments.

## GetProjectTree

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Actual device groups, devices, nested items and software, including ungrouped devices and exact software paths.

No arguments.

## GetSoftwareInfo

Recorded in a native V16 workflow. [PLC foundation; native unverified] [software-read-candidate] Ordinary PLC Name, Attributes and Description with exact software identity; no live values. Windows typed rebuild/native acceptance pending.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetSoftwareTree

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [software-read-candidate] Ordinary PLC root/user block and type tree with exact addresses, including empty groups. System groups and software units excluded; incomplete traversal fails. Windows typed rebuild/native acceptance pending.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetState

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [runtime-query-candidate] Cached attachment/project state only; IsAttached is not live connection proof. No runtime attach, project query or rebind. PID identity remains unverified.

No arguments.

## GetTechnologyObjects

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [supplementary-read-candidate] V14 SP1–V21 ordinary PLC technology metadata; root-only through V18, root/user groups V19–V21. Unavailable optional attributes reported; no live values. Typed adapters compiled; native acceptance pending.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath

## GetToolUsage

Contract discovered. Native V16 behavior has no individual test. Unified tool and programming examples for this release: exact contracts, parameter sources and result interpretation. toolName selects a tool; language lists code examples; exampleId reads full files/steps. query/documentId searches/reads official source. Embedded data only.

- `toolName`, `string`, Optional. Default "". Exact available tool name. Do not combine with query or documentId.
- `query`, `string`, Optional. Default "". Words to search in official source text.
- `documentId`, `string`, Optional. Default "". Exact reference ID from a tool's officialReference.documents or search.
- `operation`, `string`, Optional. Default "". Action/operation from the selected tool's operations list; foundation contracts currently have separate tool names instead.
- `language`, `string`, Optional. Default "". Programming language/format from the library, e.g. scl or udt.
- `exampleId`, `string`, Optional. Default "". Exact example ID; reads complete files or steps with release requirements.
- `offset`, `integer`, Optional. Default 0
- `limit`, `integer`, Optional. Default 80

## GetTypeInfo

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-object-read-safe-v1; manual reconciliation pending] Read exact group-qualified PLC type details; no fallback or write.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `typePath`, `string`, **Required**. Exact foundation argument: typePath

## GetTypes

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-read-safe-v1] V17 type fields and case-insensitive regex. Accepts unique PLC/device/group aliases or exact address; rejects ambiguity and unused path segments.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `regexName`, `string`, Optional. Default "". Exact foundation argument: regexName

## ImportBlock

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-exchange-safe-v1] Native XML import into exact group; V14 SCL interface-only XML cannot restore or replace full programs; empty group means root. No version rewrite or fallback. Preview by default; overwrite defaults false.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `importPath`, `string`, **Required**. Exact foundation argument: importPath
- `overwrite`, `boolean`, Optional. Default false. Exact foundation argument: overwrite
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ImportBlocksFromDirectory

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [bounded-batch-import-candidate] Top directory XML only, exact ordinary PLC/group. One object per file; no overwrite, repair, inferred dependencies or rollback. Preview defaults true; apply requires complete importOrder, expectedPlanHash, confirmation and exact project. Native None; first failure stops with partial results. Windows SDK/native unverified.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `dir`, `string`, **Required**. Exact foundation argument: dir
- `regexName`, `string`, Optional. Default "". Exact foundation argument: regexName
- `overwrite`, `boolean`, Optional. Default false. Exact foundation argument: overwrite
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `importOrder`, `array[string]`, Optional. Default []. Exact foundation argument: importOrder
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `maxItems`, `integer`, Optional. Default 128. Exact foundation argument: maxItems
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ImportPlcExternalSource

Recorded in a native V16 workflow. [PLC foundation; native unverified] Import one ASCII .scl/.awl/.db/.udt file into the ordinary PLC external-source root (groupPath empty). Preview then confirm the exact project and returned plan hash. Calls CreateFromFile(filename,fullPath) once, reads back the actual SourceName; pass that name to generation. Existing source names are refused. Source text is not compiled by import.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `filePath`, `string`, **Required**. Exact foundation argument: filePath
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ImportPlcProgramFromDirectory

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [bounded-batch-import-candidate] Recursive bounded ordinary block/UDT/tag-table XML import, not a complete program restore. Exact existing target groups; one object per file; native None. Preview=true and compileAfter=false defaults differ from upstream. compileAfter, overwrite, technology and failure continuation are refused before imports. Caller order is dependency-unverified; native acceptance pending.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `sourceDir`, `string`, **Required**. Exact foundation argument: sourceDir
- `typeGroupPath`, `string`, Optional. Default "". Exact foundation argument: typeGroupPath
- `tagFolderPath`, `string`, Optional. Default "". Exact foundation argument: tagFolderPath
- `technologyFolderPath`, `string`, Optional. Default "". Exact foundation argument: technologyFolderPath
- `blockGroupPath`, `string`, Optional. Default "". Exact foundation argument: blockGroupPath
- `regexName`, `string`, Optional. Default "". Exact foundation argument: regexName
- `compileAfter`, `boolean`, Optional. Default false. Exact foundation argument: compileAfter
- `stopOnImportFailure`, `boolean`, Optional. Default true. Exact foundation argument: stopOnImportFailure
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `importOrder`, `array[string]`, Optional. Default []. Exact foundation argument: importOrder
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `overwrite`, `boolean`, Optional. Default false. Exact foundation argument: overwrite
- `maxItems`, `integer`, Optional. Default 128. Exact foundation argument: maxItems
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ImportPlcTagTable

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-exchange-safe-v1] Native table XML import into exact folder. No fallback. Preview and no overwrite by default.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `folderPath`, `string`, **Required**. Exact foundation argument: folderPath
- `importPath`, `string`, **Required**. Exact foundation argument: importPath
- `overwrite`, `boolean`, Optional. Default false. Exact foundation argument: overwrite
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ImportType

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [v17-exchange-safe-v1] Native type XML import into exact group. No version rewrite. Preview and no overwrite by default.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `importPath`, `string`, **Required**. Exact foundation argument: importPath
- `overwrite`, `boolean`, Optional. Default false. Exact foundation argument: overwrite
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ListPortalProcessProjects

Recorded in a native V16 workflow. [PLC foundation; native unverified] [runtime-query-candidate] Detached read of this release's process metadata; acquisition time is snapshot time, not process start. Separate OS start UTC is observation-only and may be unknown; no attach, launch or stable identity guarantee.

No arguments.

## OpenProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Preview opening an exact-version .ap file or API-supported .als local session. No replacement, upgrade, server-open or commit.

- `path`, `string`, **Required**. Exact foundation argument: path
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## PlanArtifactImportOrder

Contract discovered. Native V16 behavior has no individual test. Offline dependency-first import planning shared across every release. artifactsJson is an array of Id, Target, Priority, Dependencies; 1..256 unique IDs. Missing/cyclic dependencies return no order. Explicit dependencies override priority. Does not infer dependencies, access files/TIA or import. Reuses the MIT EidoTiaWorkbench planner.

- `artifactsJson`, `string`, **Required**

## PlanPlcExternalSourceImport

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [external-source-plan-only] Compatibility preview for one allowlisted local ASCII SCL/AWL/DB/UDT file (4 MiB) and ordinary PLC root. This older planning contract never executes. Use ImportPlcExternalSource with its own preview and confirmation to import, then GenerateBlocksFromExternalSource and CompileAndDiagnosePlc. This call creates zero sources.

- `softwarePath`, `string`, **Required**. Exact foundation argument: softwarePath
- `groupPath`, `string`, **Required**. Exact foundation argument: groupPath
- `filePath`, `string`, **Required**. Exact foundation argument: filePath
- `allowedFilePath`, `string`, **Required**. Exact foundation argument: allowedFilePath
- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `expectedPlanHash`, `string`, Optional. Default "". Exact foundation argument: expectedPlanHash
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile

## ReadPlcSystemConstants

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read system-constant Name/DataType and raw Value text; no hardware enumeration or online access. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `table`, `string`, **Required**. Exact foundation argument: table

## ReadPlcTags

Recorded in a native V16 workflow. [PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read tag declaration Name/DataType and logical address in Value; no online values. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `table`, `string`, **Required**. Exact foundation argument: table

## ReadPlcUserConstants

Contract discovered. Native V16 behavior has no individual test. [PLC foundation; native unverified] [declaration-read-v1; ordinary PLC manual closed] Read user-constant Name/DataType and raw Value text; no expression evaluation. Exact case-sensitive PLC and root/user-group table paths required. Returns the existing PascalCase array; malformed worker results are errors. Software units and special ownership excluded.

- `plc`, `string`, **Required**. Exact foundation argument: plc
- `table`, `string`, **Required**. Exact foundation argument: table

## RunCapabilitySelfTest

Contract discovered. Native V16 behavior has no individual test. [passive host candidate; upstream response incompatible] Managed registration/schema/source-protocol diagnostics only. No worker call, launch, attach, group inspection/repair, filesystem or persistent settings. Installed API/SDK, permission and native readiness remain not-probed. Native flags and automation-context options are unsupported.

- `connectIfNeeded`, `boolean`, Optional. Allowed values [false]. Default false. Only false is supported. Native checks/attach are unavailable in this passive host contract.
- `includeProjectTree`, `boolean`, Optional. Allowed values [false]. Default false. Only false is supported. Native checks/attach are unavailable in this passive host contract.
- `inspectPortalProcesses`, `boolean`, Optional. Allowed values [false]. Default false. Only false is supported. Native checks/attach are unavailable in this passive host contract.

## SaveProject

Recorded in a native V16 workflow. [PLC foundation; native unverified] [v17-project-safe-v1] Explicitly save the exact bound project/local session locally; no server commit. Preview by default.

- `dryRun`, `boolean`, Optional. Default true. Exact foundation argument: dryRun
- `confirm`, `boolean`, Optional. Default false. Exact foundation argument: confirm
- `expectedProjectFile`, `string`, Optional. Default "". Exact foundation argument: expectedProjectFile
