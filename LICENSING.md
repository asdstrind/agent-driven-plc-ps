**简体中文** · [English](LICENSING.en.md)　 · 　[首页](README.md) · [开发全记录](docs/development.zh.md) · [MCP 与 Skill](docs/credits.zh.md) · [影像馆](docs/gallery.md) · [终版工程](projects/README.md) · [复验与构建](docs/reproduce.md)

# 许可范围

[MIT 许可证](LICENSE)（SPDX 标识符 `MIT`）适用于本项目贡献者有权授权的原创代码和文档文字。复制或分发这些内容的全部或实质部分时，请保留版权声明和许可声明。

| 内容 | 适用范围 |
| --- | --- |
| Agent 开发工具 | [TIA V16 Skill](agents/tia-portal-v16/SKILL.md)、[Openness 工具](agents/openness)、[开发脚本](development) 和 [PS16 兼容补丁](agents/ps16/ps16-mcp-compat.patch) 的原创部分适用 MIT。补丁中的上游代码保留原声明。 |
| 控制、仿真与复验 | [PLC 源码](src/plc)、[PS 扩展与回环程序](src/ps16)、[校验工具](verify.py)、[回放页面](replay.html) 的原创代码，以及 README 和 [项目文档](docs) 的原创文字适用 MIT。 |
| 上游组件 | Automation Engineering Workbench 保留 [bulaofen0036-coder 的许可声明](agents/tia-portal-v16/UPSTREAM-LICENSE)。PDPS_TxTools 保留 [SHUIYIN 的许可声明](agents/ps16/LICENSE) 和 [SDK 说明](agents/ps16/NOTICE.md)。[asyncua 补丁](src/ps16/lab/asyncua-1.1.8.patch) 与所依赖的 [FreeOpcUa 上游版本](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) 按其适用条款处理。 |
| 工程、数据与影像 | 根目录 MIT 许可不涵盖 [现场工程包](projects)、[回环模型](src/ps16/Warehouse40.psz)、课程及教师材料、组员模型、[影像](media)、[实验记录](evidence)、回放内嵌数据和第三方素材。再分发前请单独核实相关权利。 |

西门子软件、SDK 与使用授权由厂商提供。各文件已有的第三方许可和声明继续适用。详见[项目贡献和来源](docs/credits.zh.md)。
