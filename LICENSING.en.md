[简体中文](LICENSING.md) · **English**　 · 　[Home](README.en.md) · [Development](docs/development.en.md) · [MCP & skills](docs/credits.en.md) · [Gallery](docs/gallery.en.md) · [Projects](projects/README.en.md) · [Reproduction](docs/reproduce.en.md)

# License scope

The [MIT License](LICENSE) (SPDX identifier `MIT`) covers the original code and documentation text that the project contributors have the right to license. Keep the copyright and permission notices with all copies or substantial portions of that work.

| Material | Coverage |
| --- | --- |
| Agent tooling | MIT covers the original contributions to the [TIA V16 skill](agents/tia-portal-v16/SKILL.en.md), [Openness tools](agents/openness), [development scripts](development) and [PS16 compatibility patch](agents/ps16/ps16-mcp-compat.patch). Upstream code in patches retains its notices. |
| Control, simulation and verification | MIT covers original code in the [PLC sources](src/plc), [PS extension and loopback](src/ps16), [verifier](verify.py) and [replay viewer](replay.html#en), plus original text in the READMEs and [project documentation](docs). |
| Upstream components | Retain the [bulaofen0036-coder notice](agents/tia-portal-v16/UPSTREAM-LICENSE) for Automation Engineering Workbench and the [SHUIYIN license](agents/ps16/LICENSE) and [SDK notice](agents/ps16/NOTICE.en.md) for PDPS_TxTools. The [asyncua patch](src/ps16/lab/asyncua-1.1.8.patch) and [FreeOpcUa dependency](https://github.com/FreeOpcUa/opcua-asyncio/tree/v1.1.8) remain subject to their applicable terms. |
| Engineering files, data and media | The root MIT grant excludes the [field project packages](projects), [loopback study](src/ps16/Warehouse40.psz), course and instructor materials, teammate models, [media](media), [test records](evidence), embedded replay data and third-party assets. Check permissions separately before redistribution. |

Siemens provides its own software, SDKs and licenses. Existing third-party licenses and notices continue to apply. See [contributions and attribution](docs/credits.en.md).
