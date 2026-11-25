#!/usr/bin/env python3
"""Phase 1 extractor: text (per page), OCR for image-only pages, embedded images.

Usage: python3 tools/extract/extract_all.py <repo_root> <conv_dir> <zip_dir>
  conv_dir: LibreOffice PDF renders of .docx/.pptx (one subdir per file, named md5(relpath)[:10])
  zip_dir:  extracted contents of .zip files in the repo

Outputs (relative to repo root):
  docs/training/source_files.json      registry: id, path, type, sha256, pages
  docs/training/source_text/<id>.md    page-marked text for each file
  content/media/<id>/...               extracted images and page renders
  content/media/index.json             one record per saved image
"""
import hashlib, io, json, os, re, subprocess, sys, csv, zipfile
from concurrent.futures import ProcessPoolExecutor
import pymupdf as fitz
import openpyxl
from PIL import Image

ROOT = os.path.abspath(sys.argv[1])
CONV = os.path.abspath(sys.argv[2])
ZIPD = os.path.abspath(sys.argv[3])
DOCROOT = os.path.join(ROOT, "3P Gateway Vendor Documents")
OUT_TXT = os.path.join(ROOT, "docs/training/source_text")
OUT_MEDIA = os.path.join(ROOT, "content/media")
NO_PAGE_RENDER = ("TSA Approved",)
OCR_MIN_CHARS = 80


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ocr_png(png_bytes):
    try:
        r = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "3"], input=png_bytes,
                           capture_output=True, timeout=600, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        return r.stdout.decode("utf-8", "ignore").strip()
    except subprocess.TimeoutExpired:
        return "[OCR timed out on this page; read the page image]"


def nearby_text(page, rect):
    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    below = [b for b in blocks if b[1] >= rect.y1 - 2 and b[1] - rect.y1 < 50 and b[0] < rect.x1 and b[2] > rect.x0]
    above = [b for b in blocks if b[3] <= rect.y0 + 2 and rect.y0 - b[3] < 40 and b[0] < rect.x1 and b[2] > rect.x0]
    inside = [b for b in blocks if fitz.Rect(b[:4]).intersects(rect)]
    pick = sorted(below, key=lambda b: b[1])[:2] or sorted(above, key=lambda b: -b[3])[:1] or inside[:2]
    return " ".join(re.sub(r"\s+", " ", b[4]).strip() for b in pick)[:300]


def do_pdf(fid, pdf_path, label_path):
    doc = fitz.open(pdf_path)
    mdir = os.path.join(OUT_MEDIA, fid)
    os.makedirs(mdir, exist_ok=True)
    lines, media = [], []
    render_pages = doc.page_count <= 5 and not any(k in label_path for k in NO_PAGE_RENDER)
    seen_hash = {}
    # count image xref recurrence to spot logos/headers
    xref_pages = {}
    for pno, page in enumerate(doc):
        for img in page.get_images(full=True):
            xref_pages.setdefault(img[0], set()).add(pno)
    for pno, page in enumerate(doc):
        n = pno + 1
        txt = page.get_text("text", sort=True).strip()
        ocr = ""
        if len(txt) < OCR_MIN_CHARS and not any(k in label_path for k in NO_PAGE_RENDER):
            pix = page.get_pixmap(dpi=200)
            ocr = ocr_png(pix.tobytes("png"))
        lines.append(f"\n\n=== Page {n} ===\n")
        lines.append(txt)
        if ocr:
            lines.append(f"\n[OCR of page {n} (image-only or low-text page; verify against page image)]\n{ocr}")
        if render_pages or ocr:
            pix = page.get_pixmap(dpi=110)
            fn = f"page-{n:03d}.jpg"
            Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(os.path.join(mdir, fn), quality=75)
            media.append(dict(id=f"{fid}/{fn}", file=f"content/media/{fid}/{fn}", source=label_path, page=n,
                              kind="page_render", caption=txt.splitlines()[0][:200] if txt else "",
                              nearby_text="", width=pix.width, height=pix.height))
        k = 0
        for img in page.get_images(full=True):
            xref = img[0]
            recurring = len(xref_pages.get(xref, ())) > 3 and doc.page_count > 3
            for rect in page.get_image_rects(xref):
                if rect.width < 36 or rect.height < 36:
                    continue
                if recurring and pno != min(xref_pages[xref]):
                    continue
                clip = rect & page.rect
                if clip.is_empty:
                    continue
                zoom = min(2.0, 1600 / max(clip.width, clip.height))
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip)
                if pix.width < 60 or pix.height < 60:
                    continue
                h = hashlib.md5(pix.samples).hexdigest()
                if h in seen_hash:
                    continue
                seen_hash[h] = True
                k += 1
                fn = f"p{n:03d}_img{k:02d}.jpg"
                im = Image.frombytes("RGB" if pix.n < 4 else "RGBA", (pix.width, pix.height), pix.samples).convert("RGB")
                im.save(os.path.join(mdir, fn), quality=80)
                media.append(dict(id=f"{fid}/{fn}", file=f"content/media/{fid}/{fn}", source=label_path, page=n,
                                  kind="embedded_image", recurring_logo_or_header=recurring,
                                  bbox=[round(v, 1) for v in rect], caption=nearby_text(page, rect),
                                  page_heading=(txt.splitlines()[0][:150] if txt else ""),
                                  width=pix.width, height=pix.height, md5=h))
    return "".join(lines), doc.page_count, media


def cellstr(v):
    if v is None:
        return ""
    return str(v).replace("\n", " / ")


def do_xlsx(fid, path, label_path):
    out, media = [], []
    try:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    except Exception as e:
        return f"[openpyxl failed: {e}]", 0, []
    for ws in wb.worksheets:
        out.append(f"\n\n=== Sheet: {ws.title} (dims {ws.dimensions}, state {ws.sheet_state}) ===\n")
        rows = 0
        for row in ws.iter_rows():
            vals = [(c.coordinate, cellstr(c.value)) for c in row if c.value not in (None, "")]
            if vals:
                out.append(" | ".join(f"{a}: {b}" for a, b in vals) + "\n")
                rows += 1
                if rows > 4000:
                    out.append("[... truncated after 4000 non-empty rows ...]\n")
                    break
    mdir = os.path.join(OUT_MEDIA, fid)
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith("xl/media/"):
                os.makedirs(mdir, exist_ok=True)
                data = z.read(name)
                try:
                    im = Image.open(io.BytesIO(data)).convert("RGB")
                except Exception:
                    continue
                if im.width < 60 or im.height < 60:
                    continue
                fn = os.path.splitext(os.path.basename(name))[0] + ".jpg"
                im.save(os.path.join(mdir, fn), quality=80)
                media.append(dict(id=f"{fid}/{fn}", file=f"content/media/{fid}/{fn}", source=label_path,
                                  page=None, sheet_part=name, kind="embedded_image", caption="",
                                  width=im.width, height=im.height))
    return "".join(out), len(wb.worksheets), media


def do_csv(fid, path, label_path):
    txt = open(path, encoding="utf-8", errors="ignore").read()
    return "\n=== CSV ===\n" + txt[:200000], 1, []


def do_png(fid, path, label_path):
    mdir = os.path.join(OUT_MEDIA, fid)
    os.makedirs(mdir, exist_ok=True)
    im = Image.open(path).convert("RGB")
    fn = "image.jpg"
    im.save(os.path.join(mdir, fn), quality=85)
    buf = io.BytesIO(); im.save(buf, "PNG")
    ocr = ocr_png(buf.getvalue())
    media = [dict(id=f"{fid}/{fn}", file=f"content/media/{fid}/{fn}", source=label_path, page=1,
                  kind="standalone_image", caption="", width=im.width, height=im.height)]
    return f"\n=== Image (OCR; verify against image) ===\n{ocr}", 1, media


def work(item):
    fid, label, real, conv_pdf, ftype = item
    try:
        if ftype in ("pdf",):
            t, n, m = do_pdf(fid, real, label)
        elif ftype in ("docx", "pptx"):
            t, n, m = do_pdf(fid, conv_pdf, label)
            t = f"[Page numbers are from a LibreOffice PDF render of the {ftype}; Word/PowerPoint pagination may differ slightly]\n" + t
        elif ftype in ("xlsx", "xlsm"):
            t, n, m = do_xlsx(fid, real, label)
        elif ftype == "csv":
            t, n, m = do_csv(fid, real, label)
        elif ftype == "png":
            t, n, m = do_png(fid, real, label)
        elif ftype == "zip":
            t, n, m = "[Archive. Its contents are extracted and listed as separate entries with this path as prefix.]", 0, []
        else:
            t, n, m = f"[no extractor for {ftype}]", 0, []
    except Exception as e:
        t, n, m = f"[EXTRACTION ERROR: {e!r}]", 0, []
    header = f"# {label}\n\nSource ID: {fid}\nType: {ftype}\nUnits: {n} {'sheets' if ftype in ('xlsx','xlsm') else 'pages'}\n"
    with open(os.path.join(OUT_TXT, fid + ".md"), "w") as f:
        f.write(header + t + "\n")
    return fid, n, m, len(t)


def main():
    os.makedirs(OUT_TXT, exist_ok=True)
    os.makedirs(OUT_MEDIA, exist_ok=True)
    files = []
    for r, ds, fs in os.walk(DOCROOT):
        for f in fs:
            files.append(os.path.join(r, f))
    for r, ds, fs in os.walk(ZIPD):
        for f in fs:
            files.append(os.path.join(r, f))
    files.sort()
    items, registry = [], []
    i = 0
    for p in files:
        name = os.path.basename(p)
        if name.startswith("manifest-") and name.endswith(".json"):
            continue
        if p.startswith(ZIPD):
            label = "3P Gateway Vendor Documents/3P Cargo (non-AFN) Documents/Dangerous Goods Documents/UN2915/3P Air SOP Radioactive G2A Piece Level ULD.zip :: " + os.path.relpath(p, ZIPD)
            relkey = os.path.join(".", os.path.relpath(p, ZIPD))
            convkey = p
        else:
            label = os.path.relpath(p, ROOT)
            convkey = "./" + os.path.relpath(p, DOCROOT)
        ext = name.rsplit(".", 1)[-1].lower()
        i += 1
        fid = f"S{i:03d}"
        conv_pdf = None
        if ext in ("docx", "pptx"):
            d = os.path.join(CONV, hashlib.md5(convkey.encode()).hexdigest()[:10])
            pdfs = [x for x in os.listdir(d) if x.endswith(".pdf")] if os.path.isdir(d) else []
            conv_pdf = os.path.join(d, pdfs[0]) if pdfs else None
        registry.append(dict(id=fid, path=label, type=ext, sha256=sha(p), bytes=os.path.getsize(p)))
        items.append((fid, label, p, conv_pdf, ext))
    allmedia = []
    stats = {}
    with ProcessPoolExecutor(4) as ex:
        for fid, n, m, tl in ex.map(work, items):
            stats[fid] = (n, tl)
            allmedia.extend(m)
            print(fid, n, len(m), tl, flush=True)
    for r in registry:
        r["units"], r["text_chars"] = stats[r["id"]]
    # duplicates by hash
    byhash = {}
    for r in registry:
        byhash.setdefault(r["sha256"], []).append(r["id"])
    for r in registry:
        r["exact_duplicates"] = [x for x in byhash[r["sha256"]] if x != r["id"]]
    json.dump(registry, open(os.path.join(ROOT, "docs/training/source_files.json"), "w"), indent=1)
    json.dump(allmedia, open(os.path.join(OUT_MEDIA, "index.json"), "w"), indent=1)
    print("files", len(registry), "media", len(allmedia))


if __name__ == "__main__":
    main()
