"""MCP server exposing CM GRIDS guideline search tools (stdio transport)."""
import json, math, re
from pathlib import Path
from mcp.server.fastmcp import FastMCP

BASE = Path(__file__).parent / "data"
DOCS = json.loads((BASE / "kb.json").read_text(encoding="utf-8")) + json.loads((BASE / "visual_notes.json").read_text(encoding="utf-8"))
STOP = set("the a an of to in on and or is are be for with by at as from it this that which what who when how do does should can must".split())

def tokens(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1]

# simple BM25 over chunks
DOC_TOKENS = [tokens(d["text"]) for d in DOCS]
AVG = sum(len(t) for t in DOC_TOKENS) / max(1, len(DOC_TOKENS))
DF = {}
for toks in DOC_TOKENS:
    for w in set(toks):
        DF[w] = DF.get(w, 0) + 1
N = len(DOCS)

def score(q_toks, idx, k1=1.5, b=0.75):
    toks = DOC_TOKENS[idx]; tf = {}
    for w in toks: tf[w] = tf.get(w, 0) + 1
    s = 0.0
    for w in q_toks:
        if w not in tf: continue
        idf = math.log(1 + (N - DF[w] + 0.5) / (DF[w] + 0.5))
        s += idf * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(toks) / AVG))
    return s

mcp = FastMCP("cmgrids-guidelines")

@mcp.tool()
def search_guidelines(query: str, max_results: int = 4) -> str:
    """Search the CM GRIDS Design Manual and Branding Guidelines. Returns the most relevant
    passages with document name and PDF page number so answers can be cited."""
    q = tokens(query)
    ranked = sorted(range(N), key=lambda i: score(q, i), reverse=True)[:max_results]
    hits = [i for i in ranked if score(q, i) > 0]
    if not hits:
        return "No matching passages found. Say the guideline does not cover this."
    return "\n\n".join(f"[{DOCS[i]['doc']} | PDF p.{DOCS[i]['pdf_page']}]\n{DOCS[i]['text']}" for i in hits)

@mcp.tool()
def get_page(doc: str, pdf_page: int) -> str:
    """Return all stored text for one page. doc is 'design_manual' or 'branding_manual'."""
    parts = [d["text"] for d in DOCS if d["doc"] == doc and d["pdf_page"] == pdf_page]
    return "\n".join(parts) if parts else "No stored text for that page."

if __name__ == "__main__":
    mcp.run()
