#!/usr/bin/env python3
"""Check quoted text against extracted source text.

A quote passes if, after normalizing whitespace, quote marks, dashes and bullets, every
segment of it (segments split on "..." / "…") is found in the cited source's text, in order.
Page check: passes if found on the cited page (or the page range); otherwise reported as
'found on other page'.

Usage:
  python3 tools/verify_quotes.py jsonl <file.jsonl> [...]      # objects with quote/source/page
  python3 tools/verify_quotes.py md <file.md> [...]            # inventory-style markdown
Prints a summary and writes <file>.quotecheck.json next to each input.
"""
import json, re, sys, os, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT = os.path.join(ROOT, "docs/training/source_text")
_cache = {}


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[–—−]", "-", s)
    s = re.sub(r"[•●▪■➢‣⁃◦·]", " ", s)
    s = s.replace(" ", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def load(sid):
    if sid not in _cache:
        p = os.path.join(TXT, sid + ".md")
        if not os.path.exists(p):
            _cache[sid] = None
        else:
            t = open(p, encoding="utf-8").read()
            parts = re.split(r"\n=== (?:Page (\d+)(?: \(section start\))?|Sheet: ([^\n]*?)) ===\n", t)
            pages = {}
            for i in range(1, len(parts), 3):
                key = parts[i] or parts[i + 1]
                pages[str(key)] = norm(parts[i + 2])
            _cache[sid] = (norm(t), pages)
    return _cache[sid]


def find(sid, quote, page):
    src = load(sid)
    if src is None:
        return "no_source"
    full, pages = src
    segs = [norm(x) for x in re.split(r"\s*(?:\.\.\.|…)\s*", quote) if norm(x)]
    if not segs:
        return "empty"

    def inorder(hay):
        pos = 0
        for s in segs:
            j = hay.find(s, pos)
            if j < 0:
                return False
            pos = j + len(s)
        return True

    wanted = []
    if page:
        nums = re.findall(r"\d+", str(page))
        if len(nums) >= 2 and re.search(r"\d+\s*[-–]\s*\d+", str(page)):
            a, b = int(nums[0]), int(nums[1])
            wanted = [str(x) for x in range(a, b + 1)] if b - a < 60 else []
        else:
            wanted = nums
    if wanted:
        hay = " ".join(pages.get(w, "") for w in wanted)
        if inorder(hay):
            return "ok"
        # quote may straddle a page break
        exp = []
        for w in wanted:
            for d in (-1, 0, 1):
                exp.append(str(int(w) + d))
        if inorder(" ".join(pages.get(w, "") for w in dict.fromkeys(exp))):
            return "ok_adjacent_page"
    sheetkeys = [k for k in pages if not k.isdigit()]
    if sheetkeys and inorder(" ".join(pages[k] for k in sheetkeys)):
        return "ok"
    if inorder(full):
        return "other_page" if wanted else "ok"
    return "NOT_FOUND"


def check_jsonl(path):
    res = []
    for ln, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            res.append(dict(line=ln, status="BAD_JSON"))
            continue
        for fld in ("quote", "definition"):
            q = o.get(fld)
            if q:
                res.append(dict(line=ln, field=fld, source=o.get("source"), page=o.get("page"),
                                quote=q[:160], status=find(str(o.get("source", "")).split(":")[0], q, o.get("page"))))
    return res


QRE = re.compile(r"[\"“]([^\"“”]{6,}?)[\"”]\s*\(([^)]*)\)")


def check_md(path):
    res, cur = [], None
    for ln, line in enumerate(open(path, encoding="utf-8"), 1):
        m = re.match(r"^#+\s*(S\d{3})\b", line)
        if m:
            cur = m.group(1)
        for q, ref in QRE.findall(line):
            sid = cur
            m2 = re.search(r"\b(S\d{3})\b", ref)
            if m2:
                sid = m2.group(1)
            if not sid:
                continue
            res.append(dict(line=ln, source=sid, page=ref, quote=q[:160], status=find(sid, q, ref)))
    return res


def main():
    mode, files = sys.argv[1], sys.argv[2:]
    for f in files:
        res = check_jsonl(f) if mode == "jsonl" else check_md(f)
        json.dump(res, open(f + ".quotecheck.json", "w"), indent=1)
        c = {}
        for r in res:
            c[r["status"]] = c.get(r["status"], 0) + 1
        print(f, c)


if __name__ == "__main__":
    main()
