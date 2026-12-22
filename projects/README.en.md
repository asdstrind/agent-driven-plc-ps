[简体中文](README.md) · **English**　 · 　[Home](../README.en.md) · [Development](../docs/development.en.md) · [MCP & skills](../docs/credits.en.md) · [Gallery](../docs/gallery.en.md) · [Reproduction](../docs/reproduce.en.md) · [Licensing](../LICENSING.en.md)

# Field and loopback projects

The operator identified these exact working copies. The field study and the local test study have separate identities. Use the hashes to distinguish them.

| Artifact | Bytes | How to open |
| --- | ---: | --- |
| [Stage40_Twin.zip](plc/Stage40_Twin.zip) | 10,367,392 | TIA Portal V16 · Extract the full project and open `Stage40_Twin/Stage40_Twin.ap16`. |
| [Warehouse40_PLC.psz](ps/Warehouse40_PLC.psz) | 27,558,713 | Process Simulate 16.0 · Original field study with 316 entries. |
| [Warehouse40.psz](../src/ps16/Warehouse40.psz) | 27,519,685 | Local loopback study matching the 32-order recording. |

## Field provenance

- `D:\PLC\test_projects\Stage40_Twin\Stage40_Twin.ap16`
- `D:\Technomatic\warehouse_digital_twin\FinalDevelopment\Stage40\Warehouse40_PLC.psz`

The AP16 file is only the project entry. The standard ZIP preserves 89 files, empty directories and the project databases. An older TIA ZAP archive and a same-named PSZ in the delivery folder differed from the working copies. Neither was selected for this field snapshot.

[Model, signals and control logic](../src/plc/control.en.md) · [Signal table](../src/plc/PLC_PS_26点.csv) · [Station calibration](../src/plc/16库位与两端标定.csv)

## SHA-256

- `Stage40_Twin.zip`  
  `ce82fcbf31f54dc4f3bd6ecd553d7733686d35c4d813cb7551cf0337fb5d1aa9`
- `Warehouse40_PLC.psz`  
  `fc8093e8ac86408dbb64fcb2f42697cc6b51406398a340c5a1cd65c5c3b8f383`
- `Warehouse40.psz`  
  `36aa18f4695c4e24b644f730d0ec9205f0b701950e716c559936932663ddbc7d`

[Field checksums](SHA256SUMS) · [Extracted project file hashes](plc/extracted.sha256)

These archives preserve the projects for review. The PS study alone does not recreate the workstation. The [Stage40 extension](../src/ps16/src) and external signals provide the virtual handoff behavior. The offline checks never deploy to a controller or activate the field connection.
