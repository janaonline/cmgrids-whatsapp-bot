"""Checks each piece of the setup and prints PASS/FAIL. Run: python check_setup.py"""
import asyncio, os, sys
import requests
from dotenv import load_dotenv
load_dotenv()

results = []
def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))

def _on(name):
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")
ECHO_MODE = _on("ECHO_MODE") or _on("FAQ_MODE")  # neither mode calls Claude
if ECHO_MODE:
    print("FAQ_MODE or ECHO_MODE is on: the bot doesn't call Claude, so the Claude check is skipped.\n")

# 1. environment
needed = ([] if ECHO_MODE else ["ANTHROPIC_API_KEY"]) + ["WA_TOKEN", "WA_PHONE_NUMBER_ID", "WA_VERIFY_TOKEN"]
missing = [k for k in needed if not os.getenv(k)]
check("env variables set", not missing, f"missing: {missing}" if missing else "")

# 2. guideline knowledge base + MCP server
try:
    import bot
    m = bot.Mcp()
    bot.run(m.start())
    out = bot.run(m.call("search_guidelines", {"query": "footpath utility", "max_results": 1}))
    check("MCP guideline server", "design_manual" in out or "branding_manual" in out)
except Exception as e:
    check("MCP guideline server", False, str(e))

# 3. Claude API key
if ECHO_MODE:
    print("[SKIP] Claude API key works - FAQ_MODE or ECHO_MODE is on")
elif os.getenv("ANTHROPIC_API_KEY"):
    try:
        from anthropic import Anthropic
        r = Anthropic().messages.create(model=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"),
                                        max_tokens=5, messages=[{"role": "user", "content": "ping"}])
        check("Claude API key works", bool(r.content))
    except Exception as e:
        check("Claude API key works", False, str(e)[:200])

# 4. WhatsApp token and phone number
if os.getenv("WA_TOKEN") and os.getenv("WA_PHONE_NUMBER_ID"):
    r = requests.get(f"https://graph.facebook.com/v21.0/{os.getenv('WA_PHONE_NUMBER_ID')}",
                     params={"fields": "display_phone_number,verified_name,quality_rating"},
                     headers={"Authorization": f"Bearer {os.getenv('WA_TOKEN')}"}, timeout=10)
    if r.ok:
        d = r.json()
        check("WhatsApp token and phone number", True,
              f"{d.get('display_phone_number')} ({d.get('verified_name')})")
    else:
        check("WhatsApp token and phone number", False, r.text[:200])

print("\nAll checks passed." if all(results) else "\nFix the FAIL items above, then re-run.")
sys.exit(0 if all(results) else 1)
