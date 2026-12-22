[简体中文](simulation-record-template.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Manual PLCSIM result record

- Project name · `<project>`
- Operator · `<name>`
- Date and time · `<YYYY-MM-DD HH:MM>`
- TIA download · `<0 errors and 0 warnings, or actual messages>`
- PLCSIM · `<green RUN indicator verified or not run>`

| Case and step | Inputs | Expected | Observed | PASS / FAIL / NOT-RUN | Evidence path | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `<T01/step>` | `<inputs>` | `<expected>` | `<actual>` | `NOT-RUN` | `<file>` | |

## Exceptions and deviations

For compilation, download, license or logic issues, record the full error screenshot path and observed behavior for review. Leave licensing untouched and keep the test isolated from physical equipment.
