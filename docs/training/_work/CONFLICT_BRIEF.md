# Conflict-check brief

You compare documents from the "3P Gateway Vendor Documents" library (Amazon Air 3P Gateway
vendor documents), extracted to `docs/training/source_text/<ID>.md` with `=== Page N ===`
markers. The file registry is `docs/training/source_files.json`. Page images are under
`content/media/<ID>/` (`page-NNN.jpg` for short documents, `pNNN_imgKK.jpg` for embedded images).
Standard Work Manual = S188 (557 pages, Revision 2026-Q3, Date 01JUL26).

Your pairs are in `docs/training/_work/CONFLICT_PAIRS.md` under your group. For each pair, read
the relevant pages of BOTH sides in full and compare:
- steps (missing, extra, different order)
- numbers, limits, times, thresholds, weights, counts
- who does it / who is notified / who approves (role titles exactly as written)
- forms, labels, systems, screens named
- dates / revision / version (which one is newer, only if the documents show dates)
- scope differences (e.g. US vs Canada, A2G vs G2A) — note them, they are not conflicts by themselves

Rules:
- Only what the files say. No outside knowledge. Do not decide which one is right.
- Quotes must be copied character-for-character from the extracted text (they are machine-
  checked). Use " ... " only to shorten in the middle. Give source ID and page for every quote.
- If text extraction is jumbled (PMV tables), check the page image before calling something a
  difference.
- If a pair has no real differences, say "No conflict found" in one line.

Write `docs/training/_work/conflicts_<GROUP>.md`, one section per pair:

```
### <topic>
- Files: S188 §x.y pp. a–b; S0xx <file name> p. n
- Dates/versions: <as printed on each, quoted>
- C-<GROUP>-<n>: <what differs, one line>
  - S188 p. a: "<quote>"
  - S0xx p. n: "<quote>"
- (next difference ...)
```

Reply briefly when done with the number of differences recorded.
