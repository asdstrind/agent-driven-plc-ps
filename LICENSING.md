[简体中文首页](README.md) · [English home](README.en.md) · [English below](#license-scope)

# 许可范围

[MIT 许可证](LICENSE)（SPDX 标识符 `MIT`）适用于本项目贡献者有权授权的原创代码和文档文字。复制或分发这些内容的全部或实质部分时，请保留版权声明和许可声明。

| 内容 | 适用范围 |
| --- | --- |
| Agent 开发工具 | [TIA V16 Skill](agents/tia-portal-v16)、[Openness 工具](agents/openness)、[开发脚本](development) 和 [PS16 兼容补丁](agents/ps16/ps16-mcp-compat.patch) 的原创部分适用 MIT。补丁中的上游代码保留原声明。 |
| 控制、仿真与复验 | [PLC 源码](src/plc)、[PS 扩展与回环程序](src/ps16)、[校验工具](verify.py)、[回放页面](replay.html) 的原创代码，以及 README 和 [项目文档](docs) 的原创文字适用 MIT。 |
| 上游组件 | Automation Engineering Workbench 保留 [bulaofen0036-coder 的许可声明](agents/tia-portal-v16/UPSTREAM-LICENSE)。PDPS_TxTools 保留 [SHUIYIN 的许可声明](agents/ps16/LICENSE) 和 [SDK 说明](agents/ps16/NOTICE.md)。[asyncua 补丁](src/ps16/lab/asyncua-1.1.8.patch) 与所依赖的 [FreeOpcUa 上游版本](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) 按其适用条款处理。 |
| 工程、数据与影像 | 根目录 MIT 许可不涵盖 [现场工程包](projects)、[回环模型](src/ps16/Warehouse40.psz)、课程及教师材料、组员模型、[影像](media)、[实验记录](evidence)、回放内嵌数据和第三方素材。再分发前请单独核实相关权利。 |

西门子软件、SDK 与使用授权由厂商提供。各文件已有的第三方许可和声明继续适用。详见[项目贡献和来源](docs/credits.zh.md)。

# License scope

The [MIT License](LICENSE) (SPDX identifier `MIT`) covers the original code and documentation text that the project contributors have the right to license. Keep the copyright and permission notices with all copies or substantial portions of that work.

| Material | Coverage |
| --- | --- |
| Agent tooling | MIT covers the original contributions to the [TIA V16 skill](agents/tia-portal-v16), [Openness tools](agents/openness), [development scripts](development) and [PS16 compatibility patch](agents/ps16/ps16-mcp-compat.patch). Upstream code in patches retains its notices. |
| Control, simulation and verification | MIT covers original code in the [PLC sources](src/plc), [PS extension and loopback](src/ps16), [verifier](verify.py) and [replay viewer](replay.html), plus original text in the READMEs and [project documentation](docs). |
| Upstream components | Retain the [bulaofen0036-coder notice](agents/tia-portal-v16/UPSTREAM-LICENSE) for Automation Engineering Workbench and the [SHUIYIN license](agents/ps16/LICENSE) and [SDK notice](agents/ps16/NOTICE.md) for PDPS_TxTools. The [asyncua patch](src/ps16/lab/asyncua-1.1.8.patch) and [FreeOpcUa dependency](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) remain subject to their applicable terms. |
| Engineering files, data and media | The root MIT grant excludes the [field project packages](projects), [loopback study](src/ps16/Warehouse40.psz), course and instructor materials, teammate models, [media](media), [test records](evidence), embedded replay data and third-party assets. Check permissions separately before redistribution. |

Siemens provides its own software, SDKs and licenses. Existing third-party licenses and notices continue to apply. See [contributions and attribution](docs/credits.en.md).
