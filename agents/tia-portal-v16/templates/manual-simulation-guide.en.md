[简体中文](manual-simulation-guide.md) · **English**　 · 　[TIA V16 Skill](../SKILL.en.md)

# Manual S7-PLCSIM V16 simulation guide

> `scripts/handover_pack.py` generates the operator guide from the project specification and tag map. Use the virtual controller only. Never select a physical adapter or CPU.

## 1. Verify the virtual target

- Project · `<absolute path.ap16>`
- Device and CPU · `<device>` / `<CPU model and order number>`
- Local virtual interface · `PLCSIM` or `PLCSIM S7-1200` with `<virtual IP>`
- Project setting · `IsSimulationDuringBlockCompilationEnabled = true`

## 2. Start simulation

1. Open the AP16 in TIA Portal V16 and switch to project view.
2. Select the CPU and start simulation. The original workflow accepted the prompt disabling other online interfaces.
3. Wait for S7-PLCSIM V16 Compact. Check the extended download dialogue for the virtual `PLCSIM` target. **Cancel if a physical adapter or real CPU appears.**
4. Proceed only when the preview explicitly identifies the simulated PLC. Record the download outcome. The expected result is zero errors and warnings.
5. In Compact, select RUN and verify the green indicator and device name.
6. Go online in TIA and confirm the status bar identifies the virtual CPU.

## 3. Read the virtual controller and apply input cases

- **Watch table.** Open the delivered watch table and monitor all tags including the diagnostic DB. If automatic import failed, add the entries using `io-and-tag-map.csv`.
- **Method A, virtual force table.** The example uses peripheral byte `%IB0:P` in hexadecimal. In the simulated controller only, enter the byte and apply all forces. When a case requires a continuous high level, change the forced byte and check the virtual target in the replacement prompt. Stopping between updates can produce an unwanted zero.
- **Method B, SIM table.** In PLCSIM project view add the symbols and addresses from `sim-table.csv`. Enter Boolean or numeric inputs in Modify Value.

## 4. Record each case

1. Follow `test-cases.md`. Wait at least one scan after each change, typically 0.2 s or longer for manual checks. Follow the stated window for timer tests.
2. Enter observed outputs, DB readings and evidence paths in `simulation-record-template.md` and `simulation-record-template.json`.
3. Compare the returned JSON with `python -B scripts/handover_pack.py verify --cases test-cases.json --results <filled.json>`.

## 5. End the session

1. If the virtual force table was used, restore `16#00`, stop forcing and confirm the `F` marker disappears.
2. Go offline in TIA.
3. Select STOP in PLCSIM Compact and confirm before closing. Avoid saving unintended offline changes.
