"""WhatsApp bot: WhatsApp Cloud API webhook -> Claude (tool use) -> MCP guideline server.

Modes:
  python bot.py            run the Flask webhook server (needs WhatsApp + Anthropic env vars)
  python bot.py --cli      chat in the terminal, same pipeline, no WhatsApp needed

Without Claude credits:
  FAQ_MODE=true    answers the 5 demo questions from the manual (faq.py), no Claude calls
  ECHO_MODE=true   replies "Echo: <message>" (webhook plumbing test only)

Questions in Hindi get Hindi replies. After an answer, the bot sends the Design Manual pages it
cites as images, from data/pages/design_manual_p<N>.jpg (at most 2 per answer).
"""
import asyncio, os, re, sys, threading
from collections import deque
from contextlib import AsyncExitStack
from pathlib import Path
import requests
from dotenv import load_dotenv
from flask import Flask, request
from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import faq

load_dotenv()  # read .env when started with `python bot.py`; real environment variables still win
if hasattr(sys.stdout, "reconfigure"):  # Hindi text in the terminal and in logs on Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
WA_TOKEN = os.getenv("WA_TOKEN", "")
WA_PHONE_ID = os.getenv("WA_PHONE_NUMBER_ID", "")
WA_VERIFY = os.getenv("WA_VERIFY_TOKEN", "change-me")
GRAPH = "https://graph.facebook.com/v21.0"
# Testing only: true = reply with the incoming text and never call Claude.
ECHO_MODE = os.getenv("ECHO_MODE", "").strip().lower() in ("1", "true", "yes", "on")
# Demo without credits: true = answer the 5 set questions from faq.py and never call Claude.
FAQ_MODE = os.getenv("FAQ_MODE", "").strip().lower() in ("1", "true", "yes", "on")
PRIVACY_CONTACT = os.getenv("PRIVACY_CONTACT_EMAIL", "haji.sheriff@janaagraha.org")

SYSTEM = """You answer questions about the CM GRIDS Design Manual (Volume 01: Street Design) and the CM GRIDS Branding Guidelines.
Rules:
- Always call search_guidelines before answering a guideline question. Use get_page if you need a whole page.
- Answer only from the retrieved text. If the guidelines do not say, reply that the guidelines do not cover it and suggest checking with the Nagar Nigam or URIDA. Never guess.
- Cite every answer with the document and PDF page, e.g. (Design Manual, PDF p.133).
- Distinguish a rule ("must") from a recommendation ("recommended").
- Reply in the language of the question: Hindi (Devanagari script) for a Hindi question, Hinglish for Hinglish, otherwise English. Keep citations in this exact form even in Hindi: (Design Manual, PDF p.133).
- Keep replies short enough for WhatsApp (under 1000 characters)."""

app = Flask(__name__)
claude = Anthropic()  # reads ANTHROPIC_API_KEY

class Mcp:
    """Holds one MCP session to the guideline server for the life of the process."""
    def __init__(self):
        self.stack = AsyncExitStack()
        self.session = None
        self.tools = []

    async def start(self):
        params = StdioServerParameters(command=sys.executable, args=[os.path.join(os.path.dirname(__file__), "mcp_server.py")])
        r, w = await self.stack.enter_async_context(stdio_client(params))
        self.session = await self.stack.enter_async_context(ClientSession(r, w))
        await self.session.initialize()
        listed = await self.session.list_tools()
        self.tools = [{"name": t.name, "description": t.description, "input_schema": t.inputSchema} for t in listed.tools]

    async def call(self, name, args):
        res = await self.session.call_tool(name, args)
        return "\n".join(c.text for c in res.content if hasattr(c, "text"))

LANG_RULE = {
    "en": "\n- The user chose English: reply in English, even if the question is in Hinglish or Hindi.",
    "hi": "\n- The user chose Hindi: reply in Hindi (Devanagari script), even if the question is in English or Hinglish.",
}

async def answer(mcp: Mcp, question: str, lang=None) -> str:
    """Claude's answer. `lang` ("en"/"hi") is the language the user picked, if they picked one."""
    system = SYSTEM + LANG_RULE.get(lang, "")
    messages = [{"role": "user", "content": question}]
    for _ in range(5):  # tool-use loop, capped
        resp = claude.messages.create(model=MODEL, max_tokens=800, system=system,
                                      tools=mcp.tools, messages=messages)
        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type == "text").strip()
        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if block.type == "tool_use":
                out = await mcp.call(block.name, block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": out})
        messages.append({"role": "user", "content": results})
    return "Sorry, I could not find an answer. Please rephrase the question."

def send_whatsapp(to: str, text: str):
    r = requests.post(f"{GRAPH}/{WA_PHONE_ID}/messages", timeout=10,
                      headers={"Authorization": f"Bearer {WA_TOKEN}"},
                      json={"messaging_product": "whatsapp", "to": to, "type": "text",
                            "text": {"body": text[:4000]}})
    if not r.ok:  # e.g. the number isn't an allowed test recipient; Meta's error text holds no token
        print(f"WhatsApp send failed ({r.status_code}): {r.text[:300]}", flush=True)
    else:
        print(f"WhatsApp send ok ({r.status_code})", flush=True)

# ---- manual pages as images ---------------------------------------------------
PAGES_DIR = Path(__file__).parent / "data" / "pages"
MEDIA_IDS = {}  # page -> WhatsApp media id; uploaded once per run (Meta keeps uploads for 30 days)

def page_image(page: int):
    path = PAGES_DIR / f"design_manual_p{page}.jpg"
    return path if path.exists() else None

def upload_image(path: Path):
    with open(path, "rb") as f:
        r = requests.post(f"{GRAPH}/{WA_PHONE_ID}/media", timeout=30,
                          headers={"Authorization": f"Bearer {WA_TOKEN}"},
                          data={"messaging_product": "whatsapp", "type": "image/jpeg"},
                          files={"file": (path.name, f, "image/jpeg")})
    if r.ok and r.json().get("id"):
        return r.json()["id"]
    print(f"WhatsApp image upload failed ({r.status_code}): {r.text[:300]}", flush=True)
    return None

def send_page(to: str, page: int, caption: str):
    """Send one Design Manual page as an image. Pages without an image file are skipped."""
    path = page_image(page)
    if not path:
        print(f"No image for Design Manual page {page}; skipped", flush=True)
        return
    media_id = MEDIA_IDS.get(page) or upload_image(path)
    if not media_id:
        return
    MEDIA_IDS[page] = media_id
    r = requests.post(f"{GRAPH}/{WA_PHONE_ID}/messages", timeout=10,
                      headers={"Authorization": f"Bearer {WA_TOKEN}"},
                      json={"messaging_product": "whatsapp", "to": to, "type": "image",
                            "image": {"id": media_id, "caption": caption}})
    if not r.ok:
        print(f"WhatsApp image send failed ({r.status_code}): {r.text[:300]}", flush=True)
    else:
        print(f"WhatsApp image sent (page {page})", flush=True)

def cited_pages(text: str):
    """Design Manual pages cited in a Claude answer, e.g. (Design Manual, PDF p.133), first two."""
    pages = []
    for m in re.finditer(r"Design Manual,\s*PDF p\.?\s*(\d+)", text):
        if int(m.group(1)) not in pages:
            pages.append(int(m.group(1)))
    return pages[:2]

# ---- WhatsApp webhook -------------------------------------------------------
MCP = None
LOOP = asyncio.new_event_loop()
# One background loop owns the MCP session; Flask threads submit work to it.
threading.Thread(target=LOOP.run_forever, daemon=True).start()

def run(coro):
    return asyncio.run_coroutine_threadsafe(coro, LOOP).result()

def get_mcp():
    """Start the MCP guideline server once, on first use (works under gunicorn too)."""
    global MCP
    if MCP is None:
        MCP = Mcp()
        run(MCP.start())
    return MCP

def search_manual(text: str) -> str:
    """Closest manual passage for a question, straight from the MCP search tool (no Claude)."""
    return run(get_mcp().call("search_guidelines", {"query": text, "max_results": 1}))

def reply_for(text: str, user=None):
    """Reply to one incoming message: (reply text, Design Manual pages to send as images, language).
    FAQ_MODE and ECHO_MODE never call Claude."""
    if FAQ_MODE:
        return faq.respond(text, search=search_manual, user=user)
    if ECHO_MODE:
        return f"Echo: {text}", [], "en"
    # Same welcome, language choice and menu as FAQ mode; those steps never call Claude.
    step = faq.preamble(text, user, demo=False)
    if step:
        return step
    lang = faq.chosen_language(user)
    i = faq.pick(text)
    if i is not None:  # a number from the menu: ask Claude that question
        lang = lang or faq.last_language(user)
        text = faq.QUESTIONS[lang][i]
    reply = run(answer(get_mcp(), text, lang))
    return reply, cited_pages(reply), faq.language(reply, user)

@app.get("/webhook")
def verify():
    if request.args.get("hub.verify_token") == WA_VERIFY:
        return request.args.get("hub.challenge", ""), 200
    return "forbidden", 403

@app.get("/privacy")
def privacy():
    """Public privacy policy page; Meta needs its URL before the app can be published."""
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Privacy policy - JUSP Chat Bot</title></head>
<body style="font-family:sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem;line-height:1.5">
<h1>Privacy policy: JUSP Chat Bot</h1>
<p>JUSP Chat Bot is a WhatsApp bot run by Janaagraha. It answers questions about the CM GRIDS
Design Manual and Branding Guidelines.</p>
<h2>What we receive</h2>
<p>When you message the bot, Meta passes us your WhatsApp number and the text of your message so the bot can reply.</p>
<h2>How we use it</h2>
<p>Only to send you a reply. We don't sell or share it, use it for advertising, or store it in a database.</p>
<h2>Contact and deletion</h2>
<p>For questions, or to ask us to delete anything about you, email
<a href="mailto:{PRIVACY_CONTACT}">{PRIVACY_CONTACT}</a>.</p>
<p>Last updated: 12 December 2026</p>
</body></html>"""
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}

@app.post("/webhook")
def incoming():
    for entry in (request.get_json(silent=True, force=True) or {}).get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            # Diagnostics: what Meta sent. No phone numbers or message text are logged.
            kinds = [k for k in ("messages", "statuses") if k in value] or ["neither"]
            print(f"webhook change: field={change.get('field')} holds={'+'.join(kinds)} "
                  f"messages={len(value.get('messages', []))} statuses={len(value.get('statuses', []))}", flush=True)
            for st in value.get("statuses", []):
                print(f"  status: {st.get('status')}", flush=True)
                for err in st.get("errors", []):
                    print(f"  status error: code={err.get('code')} title={err.get('title')} "
                          f"message={err.get('message')} details={(err.get('error_data') or {}).get('details')}", flush=True)
            for msg in value.get("messages", []):
                print(f"  message: type={msg.get('type')}", flush=True)
                mid = msg.get("id")
                if mid and mid in SEEN:  # Meta re-sends a message when it gets no quick reply
                    print("  already answered; skipped", flush=True)
                    continue
                if mid:
                    SEEN.append(mid)
                # Answer in the background so Meta gets its 200 at once, even while images upload.
                threading.Thread(target=handle_message, args=(msg,), daemon=True).start()
    return "ok", 200

SEEN = deque(maxlen=1000)  # ids of messages already answered

def handle_message(msg: dict):
    to = msg["from"]
    try:
        if msg.get("type") != "text":
            send_whatsapp(to, "Please send your question as text.\nकृपया अपना सवाल लिखकर भेजें।")
            return
        reply, pages, lang = reply_for(msg["text"]["body"], to)
        send_whatsapp(to, reply)
        for page in pages[:2]:
            send_page(to, page, faq.caption(page, lang))
    except Exception as e:  # keep the server up; the error text holds no token
        print(f"Could not answer a message: {type(e).__name__}: {e}", flush=True)

# ---- terminal mode for testing -------------------------------------------------
def cli():
    print("CM GRIDS guideline bot (terminal). Type a question, empty line to quit.")
    while True:
        q = input("you> ").strip()
        if not q:
            break
        reply, pages, _ = reply_for(q)
        shown = [f"PDF p.{p}" + ("" if page_image(p) else " (no image file)") for p in pages[:2]]
        print("bot>", reply, f"\n[images: {', '.join(shown)}]" if shown else "", "\n")

if __name__ == "__main__":
    if FAQ_MODE:
        print("FAQ_MODE is on: the bot answers the 5 demo questions and Claude is not called.", flush=True)
        get_mcp()  # used to find the closest manual text for other questions
    elif ECHO_MODE:
        print("ECHO_MODE is on: replies repeat the incoming message and Claude is not called.", flush=True)
    else:
        get_mcp()
    if "--cli" in sys.argv:
        cli()
    else:
        app.run(port=int(os.getenv("PORT", 8000)))
