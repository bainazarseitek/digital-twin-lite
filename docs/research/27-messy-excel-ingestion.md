# Messy Excel: research and a measured prototype

- Round: 5
- Model: `claude-opus-5-5`
- Tool calls: Bash × 15, WebSearch × 13, WebFetch × 7, Write × 2, ToolSearch × 1
- Duration: 403 s
- Started: 2026-12-02T12:12:12.498Z

## Prompt given to the agent

```text
You are a data-engineering researcher for a hackathon team. The question: every small plant keeps a different Excel file — different columns, merged headers, Russian/Kazakh/English mixed, typos, units in headers or in cells, totals rows in the middle, dates as text, missing values, wrong numbers, no metadata. How does a product turn that into a trustworthy plant model without a programmer, and what can the team build in about 60 minutes today (deadline 19:30 local, now about 17:15)? Do not write or modify files in the repository; you may write experiments under /private/tmp/claude-501/messy/.

The product: QazTwin Lite (repo <repo>). Read qaztwin/importer.py and qaztwin/engine.py first: today the importer recognises sheets by fixed Russian header keywords and fails with a clear error on anything else. Read dataset/QazTwin_Lite_DataPack.xlsx with `uv run python` + openpyxl to see the reference format. The rule of the project: the LLM never computes numbers; Claude may propose mappings, a person confirms, code computes. The jury may have no API key, so every step needs a deterministic fallback.

Research (at least 10 web searches, open at least 6 pages, cite URLs): how Flatfile, OneSchema, Osmos, Microsoft Excel's "Clean data"/Copilot, Google Sheets smart cleanup, Tulip, Cognite contextualisation and academic table-understanding work (header detection, table segmentation, semantic column typing such as Sherlock/Sato/TURL, LLM column mapping) handle this; what reliability they report; which ideas are cheap.

Then design QazTwin's approach, concretely:
1. Detection: find the table inside a sheet (header row, multi-row and merged headers, title rows, totals rows, blank separators), without fixed keywords. Give the algorithm.
2. Column understanding: deterministic first (synonym dictionary in RU/KZ/EN, fuzzy match, value profiling: dates, shift labels, percentages vs fractions, units in header text), then optional Claude with structured output and a confidence per column; the user confirms in a mapping table.
3. "Wrong data" detection the plant will believe: physical and accounting checks such as defects ≤ output, output ≤ rated capacity × hours, engine hours monotonic, energy per unit within a band, percent vs fraction mix-ups, duplicated shifts, totals that do not add up. Each check must name the row and explain in one sentence.
4. Reconciliation: how to show the owner "your file says X, the physics says Y" without accusing anyone.
5. Build it small: write and run a prototype in /private/tmp/claude-501/messy/ that takes a deliberately messy variant of the data pack's shift-log sheet (create it: shuffle columns, rename headers with typos and English, add a title row and a merged header, put a totals row in the middle, write some percents as "7%" and some as 0.07, put one impossible row with defects > output and one engine-hours reset) and recovers the clean records plus a list of data-quality findings. Report what it recovered vs the clean sheet (44 shifts; month totals fact 35 100 m², defects 1 097 m²) and which findings it raised. Keep the prototype pure Python with openpyxl, stdlib only, under 250 lines, so the team can drop it into the repo.

Report under 1 000 words: findings with sources, the design, the prototype's path and its measured result, and the exact integration points in importer.py.
```

## Report handed back (verbatim)

## Messy-Excel research and prototype for QazTwin

**What I did.** I read `importer.py` (it classifies sheets by exact Russian header substrings, `_header_row`, at line 98) and `engine.py`, and dumped the data pack. I ran 13 web searches and opened 7 pages. I built and ran a prototype in `/private/tmp/claude-501/messy/`. Nothing in the repo was changed.

### Findings from research
- **Flatfile:** an AI matcher "trained on 5B+ mapping decisions", plus memory of past imports and a user review step. The 95% auto-match figure is a vendor claim and is not stated on the product page. https://flatfile.com/platform/mapping
- **OneSchema:** suggests mappings from the history of mappings across its users, saves them for reuse, validates against fixed rules, and exports an annotated Excel with the errors highlighted. Claims to automate about 90% of the workflow. https://oneschema.co/blog/transforms-advanced-validations, https://research2.contrary.com/company/oneschema
- **Osmos:** markets an "autonomous wrangler" agent for messy files. It publishes no method or accuracy figures. https://www.g2.com/products/osmos/discuss
- **Excel "Clean data" (Copilot):** finds only three kinds of problem: inconsistent text, text-vs-number formats and extra spaces. Works best up to 100 columns × 50k rows, works best in English, and Microsoft warns it "may not always give accurate suggestions". https://support.microsoft.com/en-us/excel/clean-data-in-excel
- **Google Sheets Cleanup suggestions:** shows per-column cards for duplicates, number formats, anomalies and inconsistencies. Hovering a card highlights the cells; anomalies are red, other suggestions green. https://support.google.com/docs/answer/10098582
- **Tulip:** header names must match exactly, it validates in the browser listing row, column and error, then shows a preview and asks for confirmation. Limit 10k rows. https://support.tulip.co/docs/import-a-spreadsheet-into-a-table.md
- **Cognite entity matching:** runs manual mappings first, then regex rules, then ML. The default model is unsupervised and deterministic. Its score "can't be interpreted as a probability", and items with no string similarity are missed silently. https://docs.cognite.com/cdf/integration/guides/contextualization/matching
- **Academic:**
  - Strudel classifies lines first, then cells, using content, context and arithmetic features. https://hpi.de/projects/data-preparation/structure-detection-in-verbose-csv-files.html
  - SpreadsheetLLM reaches only 78.9% F1 on table detection. https://arxiv.org/html/2407.09025v2
  - Sherlock: weighted F1 0.89 over 78 types. https://dspace.mit.edu/handle/1721.1/132281
  - Sato: weighted F1 0.925, macro 0.735. https://arxiv.org/pdf/1911.06311
  - ChatGPT column typing: F1 above 85% zero-shot when the label set is restricted. https://arxiv.org/abs/2306.00745
  - Matchmaker: routing the least certain matches to a person improves results. https://arxiv.org/pdf/2410.24105

**What this means for QazTwin:**
- Nobody reliably goes above roughly 85–90% with no person involved.
- Every product ends with a person confirming.
- The cheap wins are a synonym dictionary plus fuzzy matching, value profiling, saved mappings, and row-level findings with highlighting.
- No product checks plant physics. That is our edge.

### Design
1. **Table detection.**
   - Fill merged ranges from their top-left cell.
   - Type each cell as empty, number, date or text. Texts like "800 м2", "2,0 %" and "05.10.26" are parsed first.
   - The data start is the first run of 3 rows where at least 3 cells are filled and at least half are numbers or dates.
   - The header band is up to 3 text rows directly above it. Stop at a blank row or a row with one distinct value (a merged title, which becomes metadata).
   - Each column's header is parent text plus child text, with vertical-merge repeats removed.
   - Below the header: a row with no date and a total word (итог/всего/total/барлығы/жиыны) is a totals row and is kept for checks. Rows with no date are skipped with a note. Blank rows are separators.
2. **Column understanding.**
   - Score = max(child-row match × 1.0, parent-row match × 0.6) against RU/KZ/EN synonyms. Exact substring first, then token similarity of at least 0.8, which catches typos such as "плн" and "Коментарии".
   - Value-profile adjustments:
     - Date columns need at least 60% dates.
     - Energy columns need kWh somewhere in the header.
     - Defect rate needs %-strings or values ≤1, and defect m² must not be a column of fractions.
     - A mostly strictly increasing column suggests engine hours.
     - Long text suggests notes.
   - Columns are assigned one-to-one, highest score first.
   - Confidence of at least 0.8 is "auto"; anything lower is "check" for the person.
   - Optional Claude step: reuse the `map_device` pattern in `ai.py` (line 525): structured output with header, 10 sample values and the candidate scores. It returns `{canonical, col, confidence, reason}`, and only real columns are kept. The person confirms in the mapping table; save the confirmed mapping per plant, keyed by a header fingerprint.
3. **Wrong-data checks.** Each check names the row and gives one sentence:
   - defects ≤ output;
   - stated rate vs defect/fact (0.5 p.p.);
   - output ≤ capacity × shift hours, passed in from node config and params, not hard-coded;
   - engine hours monotonic, and each step ≤ shift hours + 1;
   - kWh/m² within median ± 3·MAD;
   - duplicate date+shift (an exact copy is counted once; differing copies are flagged);
   - optional fields missing means a gap, not zero;
   - %/fraction mix;
   - totals vs the sum of rows.
4. **Reconciliation.**
   - Phrase it as "в файле X, сумма строк/физика Y, ваша же колонка говорит Z", never "you made a mistake".
   - Each finding carries `file_value`, `expected` and a `quarantine` flag. The engine leaves out quarantined rows until the person accepts the fix or keeps the value.
   - Explain one finding with another: when a totals gap equals a row's (file − expected), say so ("разницу 1584 даёт строка 14").

### Prototype and measured result
The importer is `/private/tmp/claude-501/messy/messy_import.py` (249 lines, stdlib + openpyxl). Two helper scripts go with it: `make_messy.py`, which builds the messy file from the data pack (`make_messy.py <datapack.xlsx>`), and `run_check.py`, which compares against the clean sheet (`run_check.py <datapack.xlsx> <file> [sheet]`).

The messy file has:
- a merged title and a note row;
- a two-row merged header;
- shuffled columns with typo, EN and KZ headers;
- dates in 4 formats and shift labels as 1, I, "1-я" and "Смена 1";
- "800 м2" and "55,3" as text;
- defect rate as "7%", "2,0 %" and 0.07 mixed;
- a subtotal row mid-table, a blank separator and a grand total;
- a copy-pasted duplicate shift;
- 1600 m² defects on an 800 m² shift;
- an engine-hour counter reset (349 → 4 on 2026-10-20);
- two blank cells.

Results:
- **Header and mapping:** header rows 4–5 found; all 11 fields mapped. Ten are "auto"; defect m² (header "Брак / м2") is 0.6 "check", which is the right call.
- **Shifts:** 44 recovered, with the duplicate dropped.
- **Output:** fact 35 100 m², exact.
- **Defects:** 2 681 m² as written. After the proposed fix (1600 → 16) it is 1 097 m², exact.
- **Engine hours:** last value 341 as written, 485 after the offset fix.
- **Row match:** 43/44 records match the clean sheet exactly after fixes. The 44th differs only in the two cells I blanked.
- **Findings raised (8):**
  - error, row 14: defects 1600 > output 800, and the same row's 2% means 16 m²;
  - warning, row 35: engine-hour reset 341 → 4, proposed offset +345;
  - two totals warnings, rows 29 and 53: "в файле брак 352 / 1097, сумма строк 1936 / 2681; разницу 1584 даёт строка 14";
  - info: duplicate row 23 = row 22, gap in row 43 ("пропуск, а не ноль"), %/fraction mix normalised, footnote row skipped.
- **Clean data-pack sheet:** 44 records, 35 100 / 1 097, zero findings (no false alarms).
- **Kazakh-only headers** (Күні, Ауысым, Нақты, Ақау үлесі, Мотосағат, Бос жүріс…): 11/11 mapped, 0 findings.

### Where it plugs into `importer.py`
1. **`read_workbook`, line 67:** `read_only=True` loses merged ranges. Either reload xlsx without read-only to collect `ws.merged_cells.ranges` and fill them, or forward-fill blank header-band cells to the right, which also works for CSV. Formula cells arrive as "=…" strings; treat them as empty (the engine recomputes) or load once with `data_only=True` for cached totals.
2. **`classify`, line 106:** keep the keyword checks, then add a fallback. If `find_table` succeeds and the proposed mapping covers date, fact and defect, return `"concrete_log"` with the mapping attached. Do this before the `"unknown"` warning at line 423, and before the "No known sheet" error in `app.py` line 156.
3. **`parse_concrete_log`, line 260:** change the prototype's `import_log(path)` to take `(sheet.name, sheet.rows)`. Use its mapping in place of `_LOG_COLS`, and its records, which already have the keys the engine reads in `log_totals`/`loss_excess_defects`. Pass the confirmed `mapping=`, and `limits` taken from params (`shift_hours`) and the press node's throughput (rule 5).
4. **Return value:** add `findings` and `mapping` to the dict; `records` without `quarantine` feed the engine. The UI then needs a mapping table (header, field, confidence, confirm) and a findings list with "принять исправление / оставить как есть".

**Gaps:**
- No Excel serial-number dates and no day/night shift words beyond pass-through.
- Totals check covers only fact, plan and defect.
- A sheet with no header row at all relies on profiling alone, which covers date, rate, engine hours and notes only.
- The Claude mapping step is designed but not built.
