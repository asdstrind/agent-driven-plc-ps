[简体中文](credits.zh.md) · **English**　 · 　[Home](../README.en.md) · [Development](development.en.md) · [Gallery](gallery.en.md) · [Projects](../projects/README.en.md) · [Reproduction](reproduce.en.md) · [Licensing](../LICENSING.en.md)

# MCP servers, skills and project contributions

We used two MCP toolchains. On the PLC side we organized existing capabilities into a project-specific skill. On the PS side we extended an existing host and bridge for version 16.0. The warehouse runtime is a third, separate body of work. We thank the upstream authors and the instructors and teammates who provided the reference engineering project, models and lab setting.

## Upstream work

| Source | Version and attribution | Role |
| --- | --- | --- |
| [Automation Engineering Workbench](https://github.com/asckye/automation-engineering-workbench/tree/v3.3.0) | asckye, formerly TIA Portal Openness MCP. The v3.3.0 package [MIT notice](../agents/tia-portal-v16/UPSTREAM-LICENSE) credits bulaofen0036-coder | The upstream V16 MCP server supplies the 60 stable tools, including project access, tags, blocks and compilation |
| [tiaportal-mcp](https://github.com/asckye/automation-engineering-workbench/blob/v3.3.0/tools/tiaportal-mcp/skill/SKILL.md) | Skill shipped with the same release | Reference for version-specific calls and examples, distinct from our `tia-portal-v16` |
| [TIA Portal AI Extensions](https://github.com/siemens/tia-portal-ai-extensions/tree/b5c7041648dc10f9225ef082306ade6c335b8771/openness_development/skills) | Siemens, `b5c7041`. The bundle's UPSTREAM.json records MIT | The stable package includes 32 reference definitions under `reference/siemens-openness/skills`. This establishes availability only. Individual loading or use of every definition is unconfirmed |
| [PDPS_TxTools](https://github.com/ShuiYinMaster/PDPS_TxTools/tree/8952c5dd9facf4dd538bcd610a0ef7f2c01b596a) | ShuiYinMaster, copyright SHUIYIN. [MIT](../agents/ps16/LICENSE) and [NOTICE](../agents/ps16/NOTICE.en.md) | TxAgent, tool registration, named pipes and the original MCP bridge |
| [opcua-asyncio](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) | FreeOpcUa project, asyncua 1.1.8 | Local UA server dependency. See [reproduction notes](reproduce.en.md) for the local watchdog change |

Codex acted as the development client for reading source material, generating programs and tests, invoking tools and diagnosing failures. TIA Portal, Openness, PLCSIM, WinCC, Process Simulate and the SDK remain vendor software. No installer, Siemens SDK, license file or model API key is distributed here.

## What we added on the PLC side

[`tia-portal-v16`](../agents/tia-portal-v16/SKILL.en.md) focuses on identifying the correct project, offline compilation and handover to simulation. The package contains 11 scripts, six references, three templates and one two-motor example. A directory junction points to the same skill and counts only once. Five additional C# utilities live alongside it.

| Project code | Purpose |
| --- | --- |
| [plc_workbench.py](../agents/tia-portal-v16/scripts/plc_workbench.py), [aew_rpc.py](../agents/tia-portal-v16/scripts/aew_rpc.py), [stable_session.py](../agents/tia-portal-v16/scripts/stable_session.py) | STDIO calls, process and path checks, tags, import, compilation and readback |
| [lad_builder.py](../agents/tia-portal-v16/scripts/lad_builder.py), [validate_lad.py](../agents/tia-portal-v16/scripts/validate_lad.py) | Reusable LAD fragments and pre-import checks |
| [PortalOffline.cs](../agents/tia-portal-v16/scripts/PortalOffline.cs), [Openness utilities](../agents/openness) | Native hardware, watch and force table operations, motion configuration and API discovery |
| [Packaging](../agents/tia-portal-v16/scripts/handover_pack.py), [simulation planning](../agents/tia-portal-v16/scripts/plcsim_plan.py), [templates](../agents/tia-portal-v16/templates/manual-simulation-guide.en.md) | Operator steps, expected observations and evidence |
| [Self-check](../agents/tia-portal-v16/scripts/skill_selfcheck.py), [discovery check](../agents/tia-portal-v16/scripts/check_codex_discovery.py) | Dependency and visibility checks. `plcsim_sky.mjs` is an optional client adapter |

Historical scripts retain the lab's directory conventions and Chinese object names. The [Stage37–40 selections](../development) document generation and review. Some depend on intermediate files from the original workstation. They are not a complete clean-room build of every stage.

## What we added on the PS side

[Compatibility guide](../agents/ps16/compat-README.en.md) · [71 tools and permissions](../agents/ps16/compat-TOOLS.en.md) · [Virtual I/O](../agents/ps16/compat-VirtualIO-PS16.en.md)

The [compatibility patch](../agents/ps16/ps16-mcp-compat.patch) targets upstream `8952c5d`. Local baseline `1326ae2` exposed five tools, four read-only by default. Local revision `0a946e5` exposed 71 tools, 24 in the routine read-only profile and 47 additional tools in a separate editing profile. **The increase of 66 compares these two local PS16 catalogs.** We found no independent project-level PS skill.

| Area | Tools | Read-only | Examples in the warehouse logs |
| --- | ---: | ---: | --- |
| P0 Study and connection | 9 | 4 | `study_status` |
| P1 Scene | 19 | 6 | `get_object_pose`, `get_object_geometry` |
| P2 Robots | 11 | 4 | `robot_forward_kinematics`, `set_robot_joints` |
| P3 Operations and paths | 11 | 2 | No calls observed in this sample |
| P4 Simulation and collision | 8 | 4 | `collision_check` |
| P5 Virtual I/O | 13 | 4 | `plc_map_signal`, `plc_list_signals` |
| **Total** | **71** | **24** | [Full catalog](../evidence/mcp/ps16.csv) |

The local diff touched 31 files. The patch includes 26 implementation, build, test and documentation files. It omits five machine-specific acceptance JSON files. Changes cover `compat/ps16`, auditing and registration under `Agent/Core`, and instance discovery, pipes and server behavior in `McpBridge`. [Patch instructions](reproduce.en.md) include the exact upstream commit.

Checks covered blank study save, save-as and reopen, sample robot kinematics, a two-point path, collision inspection, signal mapping and virtual feedback. In the relocated integrated sample, the SDK reported unsaved component modifications and the save guard refused to proceed. Full persistence of that sample remains unverified. Discovery is a separate metric from acceptance.

## Calls observed in retained logs

| Sample | Distinct names | Request rows |
| --- | ---: | ---: |
| [Stable PLC](../evidence/mcp/tia-v16.csv), 300 logs | 20 | 1,221 |
| Included above, Stages37–40, 66 logs | 15 | 303 |
| [PS16](../evidence/mcp/ps16.csv), Stages16–19, 28 logs | 20 | 1,396 |
| [PLC candidate](../evidence/mcp/tia-candidate.csv), eight logs, tracked separately | 8 | 85 |

Counts cover `tools/call` requests including retries, errors and refusals. The last four PLC stages contributed 52, 121, 69 and 61 requests respectively. Of the 20 PS names observed, 17 were in the read-only catalog. The others were `set_robot_joints`, `plc_create_logic_pin` and `plc_map_signal`. The v4.0.0-rc.3 candidate catalog contains 96 names with overlap. Eight additional `CreateDevice` requests returned unknown tool and are excluded from that line. The published tables aggregate the logs and retain zero-call tools.

## Runtime and release scope

The [PLC code](../src/plc), [PS runtime and local simulator](../src/ps16), [offline verifier](../verify.py) and [replay](../replay.html#en) are project implementations. They are separate from the MCP catalogs.

The project's original code and documentation text use the [MIT License](../LICENSE). Upstream licenses and credits remain in place. See [license scope](../LICENSING.en.md) for native engineering files, course materials, teammate models, test data and media. Private artifacts may retain device identifiers, network configuration or author metadata. Prepare any public edition from reviewed files and check commit history and build records as well.
