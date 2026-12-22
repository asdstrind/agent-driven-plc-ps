[中文首页](../README.md) · [English home](../README.en.md) · [验证 / Verification](../docs/reproduce.md)

# 现场终版与本机回环 · Field and loopback projects

操作人员指定了以下两份工作工程。现场版和回环版分别归档，不能只靠文件名或时间戳判断版本。

The operator identified these exact working copies. The field study and the local test study have separate identities. Use the hashes to distinguish them.

| 工程 / Artifact | 大小 / Bytes | 打开方式 / Open |
| --- | ---: | --- |
| [Stage40_Twin.zip](plc/Stage40_Twin.zip) | 10,367,392 | TIA Portal V16 · 完整解压，打开 `Stage40_Twin/Stage40_Twin.ap16`。Extract the full folder before opening the AP16 entry. |
| [Warehouse40_PLC.psz](ps/Warehouse40_PLC.psz) | 27,558,713 | Process Simulate 16.0 · 现场工作工程原件，316 个归档条目。Original field study, 316 archive entries. |
| [Warehouse40.psz](../src/ps16/Warehouse40.psz) | 27,519,685 | 另列的本机回环研究，与 32 单日志中的哈希一致。Separate local study matching the 32-order recording. |

## 现场来源 / Field provenance

- `D:\PLC\test_projects\Stage40_Twin\Stage40_Twin.ap16`
- `D:\Technomatic\warehouse_digital_twin\FinalDevelopment\Stage40\Warehouse40_PLC.psz`

PLC 的 AP16 是入口文件。我们将它所在的整个工作目录封装为普通 ZIP，保留 89 个文件、空目录和工程数据库。原有 `.zap16` 与工作副本存在差异。PS 交付目录也有一份同名但内容不同的文件。两份旧副本均未替代上述终版。

The AP16 file is only the project entry. The standard ZIP preserves 89 files, empty directories and the project databases. An older TIA ZAP archive and a same-named PSZ in the delivery folder differed from the working copies. Neither was selected for this field snapshot.

## SHA-256

- `Stage40_Twin.zip`  
  `ce82fcbf31f54dc4f3bd6ecd553d7733686d35c4d813cb7551cf0337fb5d1aa9`
- `Warehouse40_PLC.psz`  
  `fc8093e8ac86408dbb64fcb2f42697cc6b51406398a340c5a1cd65c5c3b8f383`
- `Warehouse40.psz`  
  `36aa18f4695c4e24b644f730d0ec9205f0b701950e716c559936932663ddbc7d`

[现场文件指纹 / Field checksums](SHA256SUMS) · [PLC 解压后逐文件指纹 / Extracted file hashes](plc/extracted.sha256)

终版工程用于留档和工程审阅。PS 工程本身不含完整的工作站运行环境。涉及虚拟交接的动作还依赖 [Stage40 扩展](../src/ps16/src) 和外部信号。仓库不提供无人值守下装、自动切换到现场端点或一键驱动设备的入口。

These archives preserve the projects for review. The PS study alone does not recreate the workstation. The [Stage40 extension](../src/ps16/src) and external signals provide the virtual handoff behavior. The offline checks never deploy to a controller or activate the field connection.
