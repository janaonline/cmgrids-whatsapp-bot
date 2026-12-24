# CM GRIDS WhatsApp guideline bot

WhatsApp message -> Flask webhook -> Claude (tool use) -> MCP server -> CM GRIDS PDFs -> cited reply on WhatsApp.

## Files
- `bot.py`: WhatsApp webhook, MCP client, Claude tool loop. `python bot.py --cli` chats in the terminal.
- `mcp_server.py`: MCP server with `search_guidelines(query)` and `get_page(doc, pdf_page)`.
- `data/kb.json`: page-referenced text from both PDFs. Rebuild with `build_kb.py` only if the PDFs change.
- `data/visual_notes.json`: utility passages transcribed from image-only pages (Design Manual PDF p.133-138). Check against the PDF.
- `data/pages/`: Design Manual pages as JPEG images, sent on WhatsApp with the answers that cite them.
- `faq.py`: the 5 demo questions and answers, in English and Hindi, for `FAQ_MODE`.
- `check_setup.py`: checks each part of the setup and prints PASS/FAIL.
- `test_mcp.py`, `test_pipeline.py`, `test_webhook.py`: offline tests (no keys needed).
- `Dockerfile`, `requirements.txt`, `.env.example`: deployment.

## Setup (7 steps)

1. **Claude key.** Create a key at console.anthropic.com, add credits, and put it in `.env` as `ANTHROPIC_API_KEY`.
2. **Meta app.** At developers.facebook.com, create a Business app and add the WhatsApp product. Under API Setup, copy the **Phone Number ID** into `WA_PHONE_NUMBER_ID` and the temporary token into `WA_TOKEN`.
3. **Permanent token.** In Meta Business Settings, create a System User with WhatsApp messaging permission and generate a permanent token. Replace `WA_TOKEN` with it.
4. **Verify token.** Pick any string (for example `cmgrids-test-123`) and set it as `WA_VERIFY_TOKEN`.
5. **Public HTTPS address.** Start the bot (step 7 below), then run `ngrok http 8000` in another terminal and note the https address.
6. **Connect the webhook.** In the Meta app, under WhatsApp → Configuration, set the callback URL to `https://<ngrok-address>/webhook`, enter the verify token, and subscribe to the **messages** field.
7. **Run and test.** Run `cp .env.example .env`, fill it in, then `pip install -r requirements.txt` and `python check_setup.py` until every check passes. Start the server with `gunicorn -w 1 -k gthread --threads 4 -b 0.0.0.0:8000 bot:app` (or `docker build -t cmgrids-bot . && docker run --env-file .env -p 8000:8000 cmgrids-bot`). Add your phone as a test recipient in API Setup and message the test number.

## Going live
- Complete Meta business verification and register your own phone number. The test number only reaches recipients you've added.
- Deploy the Docker image to a host with HTTPS (Render, Railway, Cloud Run, or a VPS behind Caddy or Nginx), then point the Meta webhook to that address.
- Keep one gunicorn worker. The MCP server runs once per process.

## Notes
- Replies cite the PDF page and say when the guidelines don't cover a question.
- **Hindi:** a question written in Hindi (Devanagari) gets a Hindi reply; English or Hinglish gets English. A bare number keeps the sender's last language. Typing `hindi` / `हिंदी` or `english` switches it. The Hindi menu and answers are in `faq.py`; with Claude on, the language rule is in `SYSTEM` in `bot.py`.
- **Manual pages as images:** after an answer, the bot sends up to 2 Design Manual pages it cites, from `data/pages/design_manual_p<N>.jpg`. The captions give the PDF page and the printed page (one higher). The images cover every Design Manual page the search index holds; to add one, render that page of the PDF to `data/pages/` with the same name.
- Model defaults to `claude-haiku-5-5`; change `CLAUDE_MODEL` in `.env`.
- Retrieval is keyword-based (BM25). For a larger document set, add embeddings.
- Never commit `.env`.
- **Testing without Claude credits:** set `ECHO_MODE=true` in `.env`. The bot then replies `Echo: <your message>` without calling Claude, and `check_setup.py` skips the Claude check. If a reply doesn't arrive, the bot's terminal prints Meta's error. Set it back to `false` once the Console account has credits.
- On Windows, start the bot with `python bot.py` for local testing; gunicorn doesn't run on Windows.
- **Demo without Claude credits:** set `FAQ_MODE=true` in `.env`. On "hi" the bot sends a JUSP welcome and asks for a language (1 = English, 2 = Hindi); once one is picked it sends the menu of the 5 set questions ("menu" shows it straight away). It answers them from `faq.py` (written from Design Manual PDF p.133-138), and for any other question replies with the closest manual passage. `FAQ_MODE` wins over `ECHO_MODE`. With Claude on (`FAQ_MODE=false`) the same welcome, language choice and menu run first without calling Claude; a number from the menu sends that question to Claude, and Claude replies in the language the user picked.
- `/privacy` serves a short privacy policy page; Meta asks for its URL before the app can be published. Set `PRIVACY_CONTACT_EMAIL` to change the contact address on it.
