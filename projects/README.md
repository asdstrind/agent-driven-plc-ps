**简体中文** · [English](README.en.md)　 · 　[首页](../README.md) · [开发全记录](../docs/development.zh.md) · [MCP 与 Skill](../docs/credits.zh.md) · [影像馆](../docs/gallery.md) · [复验与构建](../docs/reproduce.md) · [许可范围](../LICENSING.md)

# 现场终版与本机回环

操作人员指定了以下两份工作工程。现场版和回环版分别归档，不能只靠文件名或时间戳判断版本。

| 工程 | 字节 | 打开方式 |
| --- | ---: | --- |
| [Stage40_Twin.zip](plc/Stage40_Twin.zip) | 10,367,392 | TIA Portal V16 · 完整解压，打开 `Stage40_Twin/Stage40_Twin.ap16`。 |
| [Warehouse40_PLC.psz](ps/Warehouse40_PLC.psz) | 27,558,713 | Process Simulate 16.0 · 现场工作工程原件，316 个归档条目。 |
| [Warehouse40.psz](../src/ps16/Warehouse40.psz) | 27,519,685 | 另列的本机回环研究，与 32 单日志中的哈希一致。 |

## 现场来源

- `D:\PLC\test_projects\Stage40_Twin\Stage40_Twin.ap16`
- `D:\Technomatic\warehouse_digital_twin\FinalDevelopment\Stage40\Warehouse40_PLC.psz`

PLC 的 AP16 是入口文件。我们将它所在的整个工作目录封装为普通 ZIP，保留 89 个文件、空目录和工程数据库。原有 `.zap16` 与工作副本存在差异。PS 交付目录也有一份同名但内容不同的文件。两份旧副本均未替代上述终版。

[模型、信号与控制说明](../src/plc/模型与控制说明.md) · [信号表](../src/plc/PLC_PS_26点.csv) · [库位标定](../src/plc/16库位与两端标定.csv)

## SHA-256

- `Stage40_Twin.zip`  
  `ce82fcbf31f54dc4f3bd6ecd553d7733686d35c4d813cb7551cf0337fb5d1aa9`
- `Warehouse40_PLC.psz`  
  `fc8093e8ac86408dbb64fcb2f42697cc6b51406398a340c5a1cd65c5c3b8f383`
- `Warehouse40.psz`  
  `36aa18f4695c4e24b644f730d0ec9205f0b701950e716c559936932663ddbc7d`

[现场文件指纹](SHA256SUMS) · [PLC 解压后逐文件指纹](plc/extracted.sha256)

终版工程用于留档和工程审阅。PS 工程本身不含完整的工作站运行环境。涉及虚拟交接的动作还依赖 [Stage40 扩展](../src/ps16/src) 和外部信号。仓库不提供无人值守下装、自动切换到现场端点或一键驱动设备的入口。
