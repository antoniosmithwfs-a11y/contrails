# Reader brief (Phase 1 source reading)

You are reading part of a document library to build a training-system inventory. The library is
the "3P Gateway Vendor Documents" export (Amazon Air documents for 3P Gateway vendors). The
client runs a 3P Gateway operation and has six positions: WH/Ramp Agent, Controller, Supervisor,
MOD, Senior Manager, GM.

## Absolute rules
1. **Only what is in the file.** Do not add anything from your own knowledge: no procedures,
   regulations, definitions, "industry standard" practice, or expansions of acronyms the file
   does not give. If the file uses a term without defining it, say so.
2. **Exact quotes.** Every quote must be copied character-for-character from the extracted text
   (`docs/training/source_text/<ID>.md`). Keep the original spelling, capitals, punctuation and
   typos. You may shorten a quote only with " ... " in the middle. Do not paraphrase inside
   quote marks. Quotes are machine-checked against the text afterward; a quote that does not
   match is treated as an error.
3. **Page references.** Use the `=== Page N ===` markers (for Excel: the sheet name and cell).
   Write `p. N`. For the Standard Work Manual (S188) the PDF page number equals the printed page
   number; also give the section number (e.g. "§2.21").
4. **Roles exactly as written.** Record every job title or role exactly as the file writes it
   ("Admin", "Site Leadership", "Ramp supervisor", "MOD", "Load Planner", "Waterspider",
   "associate", "Yard agent", "Station Manager", "AM", "PA", ...). Do NOT map them to the six
   client positions and do not guess who does an unassigned step. If a procedure does not say
   who does it, write "Not stated – ask."
5. **OCR text** (marked `[OCR of page N ...]`) can contain recognition errors. If you rely on
   OCR text, mark the item `(OCR)` so it is re-checked against the page image
   (`content/media/<ID>/page-NNN.jpg`). You may open page images or embedded images with the
   Read tool when the text is unclear or when a page is mostly pictures (PMVs, flowcharts).
6. **Read everything assigned.** Read each assigned file completely (use Read with offset/limit
   for long files). Do not skim or sample. Large tables (rate sheets, lists) may be summarized,
   but every limit/threshold/time in them must still be listed.
7. Exact duplicates are noted in the batch list; read one copy and write "Exact duplicate of
   Sxxx (identical file hash)" for the other.

## What to write
Write into `docs/training/_work/<BATCH>/` (create it). Four files:

### 1. `inventory.md` — one entry per assigned file, in this exact format
```
## S0xx — <file path as given in the batch list>
- **Type:** PDF / Word (rendered to PDF for page numbers) / Excel / PowerPoint / image / CSV
- **Pages:** N
- **Covers:** 2–4 sentences, plain words, only what the file says.
- **Procedures / tasks / topics:**
  - <name as the file calls it> (p. N) — one line on what it is
- **Numbers, limits, times, thresholds:**
  - "<exact quote containing the number>" (p. N)
- **Safety-related content:**
  - ⚠ SAFETY: "<exact quote>" (p. N)
  (Safety = anything about injury, hazards, PPE, dangerous goods/hazmat, aircraft/vehicle/
  equipment hazards, spills, fire, lithium batteries, radioactive material, security/AvSec
  screening, weight/balance and load securing limits, lockout, emergency. If none: "None found.")
- **Positions / roles named:**
  - <Role as written> — <what the file says they do> — "<exact quote>" (p. N)
  - If no role is named for the file's procedures: "Not stated – ask." List each procedure
    that has no assigned role.
- **Forms, logs, labels, checklists, systems referenced:** names exactly as written, with p. N
- **Version / date info:** revision, date, version number as printed (quote it)
- **Notes for conflicts:** anything that looks like it disagrees with another document,
  or an older/newer version of a procedure you know exists in your batch (quote both sides).
```
List EVERY number/limit/time/threshold (weights, counts, minutes, hours, days, percentages,
temperatures, distances, heights, dollar amounts, fines, rates, SLA/KPI targets, dates that set a
deadline). For the Standard Work Manual, organize the entry by section (§x.y) with sub-bullets,
because it is one file but many procedures.

### 2. `terms.jsonl` — one JSON object per line
`{"term": "...", "kind": "acronym|term|form|equipment|area|system|label|role|code", "definition": "<exact quote of the definition or expansion the file gives, or null>", "source": "S0xx", "page": "p. N", "note": "optional"}`
Include every acronym, form name, log name, label name, equipment name (models too), area
name, system/app/tool name, code (delay codes, flag codes, exception codes), and operational
term. If the file uses a term without defining it, set `"definition": null`. One line per
(term, source) — if a term appears in several of your files, record each file once.

### 3. `roles.jsonl` — one JSON object per line, one per responsibility statement
`{"role_as_written": "...", "action": "does|responsible|decides|approves|signs|checks|audits|reports|escalates|notifies|receives_escalation|trains|other", "procedure": "<procedure/section name>", "quote": "<exact quote>", "source": "S0xx", "page": "p. N", "escalates_to": "<role as written, if the quote says>", "when": "<trigger as written, if any>"}`
Capture every sentence that says a role does, owns, approves, signs, checks, audits, reports,
escalates or is notified of something, including sign-off lines on forms ("Supervisor: ____"),
escalation matrices and contact lists.

### 4. `notes.md`
- **Unassigned procedures:** procedures/steps with no role named (file, page, procedure name).
- **Gaps:** things the file refers to but that are not in it (another document, a form, a
  link, a video, a system screen not shown), missing pages, illegible pages, referenced
  attachments.
- **Conflicts / versions:** possible disagreements between files in your batch (quote both,
  give both file IDs and pages). Do not decide which is right.
- **Photos/diagrams worth using in training:** page + what it shows (short).

## Finish
When done, reply with: files covered (IDs), count of terms, roles lines, and anything you could
not read. Keep the reply short; the files are the deliverable.
