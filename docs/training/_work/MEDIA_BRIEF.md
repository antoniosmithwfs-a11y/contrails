# Media brief (Phase 1 image review)

Images were extracted from the "3P Gateway Vendor Documents" library (Amazon Air 3P Gateway
vendor documents) and laid out on numbered contact sheets:
`docs/training/_work/media_sheets/sheet_NNN.jpg` (12 images each, labelled `#k <SourceID> p<page>`).
`docs/training/_work/media_sheets/sheets.json` lists, for each sheet, every item `n` with its
media `id`, `source` file, `page`, `section` (Standard Work Manual only), `caption` (text found
next to the image on the page; may be empty or partly unrelated) and `page_heading`.

For each sheet in your range: open the sheet image with the Read tool, look at each numbered
cell, and write one JSON line per item to `docs/training/_work/media/<RANGE>.jsonl`:

`{"id": "<media id>", "shows": "<what the image shows, 5-25 words>", "type": "photo|screenshot|diagram|form|label|chart|table|logo|icon|qr_or_barcode|slide_graphic|other", "procedure": "<procedure/section it belongs to>", "training_use": "high|medium|low|none", "note": "<optional>"}`

Rules:
- Describe only what is visible. Do not guess equipment model names, part names or meanings that
  are not printed in the image or in the caption/page text. Use words printed in the image
  (screen titles, button names, label text) where you can.
- `procedure`: use the Standard Work Manual `section` when given. Otherwise take the procedure
  name from the page heading/caption or the source file name (PMV titles are procedure names).
  If you can't tell, grep `docs/training/source_text/<SourceID>.md` around that page. If still
  unclear, write "Unclear – ask".
- `training_use`: high = real photo/screenshot/form/label that shows a step, hazard, correct vs.
  wrong condition, or a form/label people must recognize; medium = supporting screenshot or
  diagram; low = decorative/stock/slide title art/people; none = logos, icons, blank, cropped
  fragment of a table.
- If a cell is a fragment of a table or mostly text, say so ("table fragment: …").
- Keep it short. One line per item. Valid JSON per line.

When done, reply with the number of lines written and any sheets you could not open.
