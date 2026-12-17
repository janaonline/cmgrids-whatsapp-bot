"""Extract text from the CM GRIDS PDFs into a chunked, page-referenced knowledge base."""
import json, re, subprocess, sys
from pathlib import Path

DOCS = {
    "design_manual": "/mnt/user-data/uploads/30_09_25_design_manual__1_.pdf",
    "branding_manual": "/mnt/user-data/uploads/f96bc421-CM_GRIDS_Branding_manual_2.pdf",
}
CHUNK = 1200

def page_count(path):
    out = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", out).group(1))

def page_text(path, p):
    out = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", path, "-"],
                         capture_output=True, text=True).stdout
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", out)).strip()

chunks = []
for name, path in DOCS.items():
    for p in range(1, page_count(path) + 1):
        txt = page_text(path, p)
        # keep only pages with real words (skip image-only pages)
        if len(re.findall(r"[A-Za-z]{3,}", txt)) < 8:
            continue
        for i in range(0, len(txt), CHUNK):
            piece = txt[i:i + CHUNK]
            chunks.append({"doc": name, "pdf_page": p, "text": piece})
Path("data").mkdir(exist_ok=True)
Path("data/kb.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(chunks)} chunks written to data/kb.json")
