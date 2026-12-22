[简体中文](compat-VirtualIO-PS16.md) · **English**　 · 　[PS16 guide](compat-README.en.md) · [Home](../../README.en.md) · [MCP & skills](../../docs/credits.en.md)

# Virtual I/O and the PLC in PS 16.0

## Local MCP tools

| Tool | Inputs and behavior |
| --- | --- |
| `plc_list_signals` | Optional `name_filter`, `offset` and `limit`. Returns the current program, Line Simulation import mode, type, IEC text, native byte/bit, `address_state`, mappings and ID. `blocks_local_execution` reports local simulation restrictions. |
| `plc_read_signal` | `signal_id`. Read a native `TxPlcValue` only from the isolated internal model. |
| `plc_inspect_device` | `object_id`. Inspect PLC facets, Logic Behavior, pins, parameters, actions and connections. |
| `plc_list_modules` | Empty object. Read CEE modules, entries and direct assignment target IDs. |
| `plc_create_signal` | `name`, `signal_type`, `data_type` and optional `comment`. Types are `input` toward the PLC, `output` from it and `display`. Data types are `Bool`, `Byte`, `Word`, `DWord`, `Int`, `DInt`, `Real` and `LReal`. |
| `plc_write_signal` | `signal_id` and `value`. Write a local signal and return readback and `applied`. Use the matching Boolean, integer or real format. |
| `plc_delete_signal` | `signal_id`. Remove an ordinary signal without pin connections or external mappings. Check CEE expression dependencies before removal. |
| `plc_create_device_logic` | `object_id`. Create native Logic Behavior for a supported resource. Support varies by object type and SDK. |
| `plc_create_logic_pin` | `object_id`, `name` and `pin_type`. An `entry` needs `data_type`. An `exit` needs `source_pin` and optionally `operator` for `copy` or BOOL `not`. |
| `plc_map_signal` | `object_id`, `pin_type`, `pin_name`, `signal_id` and `connect`. Verify types and the resulting connection. |
| `plc_create_module` | `name`. Create a native local CEE module. |
| `plc_add_module_rule` | `module_id`, `source_signal_id`, `target_signal_id` and optional `operator`. Add a `copy` or BOOL `not` assignment. |
| `plc_virtual_device_cycle` | `object_id`, `command_signal_id` and `feedback_signal_id`. Read a BOOL command, update object visibility via the SDK, confirm it and write the observed state to BOOL feedback. |

The tools access an existing program via `TxDocument.PlcProgramRootOrNull` and `TxPlcProgramRoot.CurrentPlcProgramOrNull`. The installed 16.0 SDK XML exposes no public entry point for creating either root or active program independently. Both `Ex8_solved.psz` and `TSB_LandingGear_Demo.psz` contain PLC programs in their state files. Confirm availability after loading via `plc_list_signals`.

## Reproduce the local checks

Create two local signals in an isolated, writable study and keep their returned IDs.

```json
{"name":"MCP_Command","signal_type":"output","data_type":"Bool"}
{"name":"MCP_Feedback","signal_type":"input","data_type":"Bool"}
```

1. Write `true` to the command with `plc_write_signal` and inspect `applied` and `value`.
2. Run `plc_virtual_device_cycle` on an independently visible test object. Expect `actual_visibility` to be `All` and `feedback` to be `true`.
3. Verify feedback separately with `plc_read_signal`. Repeat with `false` and expect `None` and `false`.
4. Check decimal reads and writes using a separate `Real` or `LReal` signal. Confirm rejection of numeric `1` for BOOL and `256` for `Byte`.
5. On a supported test resource, create a BOOL entry and native `copy` exit. Verify that all affected resource and ancestor prototypes are within this run before connecting two address-free internal signals. Inspect wiring via `plc_inspect_device`. After reopening, compare connection IDs and names. Check runtime values separately because the SDK controls their lifetime.

`plc_virtual_device_cycle` reports `engine=mcp_local_cycle`. This is a single MCP-driven feedback cycle. Native CEE, PLCSIM, SIMIT and OPC each need separate execution evidence. The original module note records local SDK compilation. See the integrated acceptance results for actual behavior.

## External connections and scope

- The local `Tecnomatix.Engineering.xml` exposes `ITxPlcSignal.OpcConnection` and `ExternalConnection` metadata. The assembly marks the first as obsolete, although older mappings can persist. Read-only inspection reports presence only. `TxPlcSignalAddress.GetAddress` supplies byte and bit. Both must be `-1` with empty IEC text or a lone `I` or `Q` prefix for `unset`. A valid nonnegative byte means `assigned`. Other returned combinations are `unknown`. Assigned or unknown addresses and any external mapping block internal value access and simulation writes. The tool also checks Line Simulation mode.
- The [Tecnomatix 16 release notes](https://community.sw.siemens.com/s/article/Tecnomatix-16-What-is-new) describe external coupling with SIMIT 10.2. The installation contains `Plc\ProcessSimulateCoupling\README.txt`, `Siemens.PS.StreamCouplingCalls.dll`, `Siemens.Simit.CS.CSAPI.dll` and OPC UA components. The README covers SIMIT-side coupling. `TxSIMITControlSystemGate` is under `PrivateImplementationDetails`. This adaptation uses public APIs.
- Local installation records showed SIMATIC S7-PLCSIM V5.4 SP8. The [Siemens commissioning example](https://blogs.sw.siemens.com/partners/optimizing-complex-production-lines-before-they-are-built/) uses **S7-PLCSIM Advanced**. At this stage the Advanced runtime, independent controller study, communications licensing and loopback endpoint had no acceptance record. These MCP tools expose no connection address, provider startup, industrial communications or download operation.
