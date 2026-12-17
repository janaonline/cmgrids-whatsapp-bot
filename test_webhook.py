"""Offline test of the WhatsApp webhook: verification handshake and an incoming message.
Nothing is sent to WhatsApp: the text and image senders are replaced by stand-ins."""
import time
import bot, test_pipeline  # reuses the stubbed Claude client and started MCP session
sent, images = [], []
bot.send_whatsapp = lambda to, text: sent.append((to, text))
bot.send_page = lambda to, page, caption: images.append((page, caption))
c = bot.app.test_client()
print("verify:", c.get("/webhook?hub.verify_token=change-me&hub.challenge=123").data)
payload = {"entry": [{"changes": [{"value": {"messages": [
    {"id": "test-1", "from": "919999999999", "type": "text", "text": {"body": "telecom ki distance?"}}]}}]}]}
print("post:", c.post("/webhook", json=payload).status_code)
for _ in range(100):  # the bot answers in a background thread: wait for the text, then the images
    if sent:
        break
    time.sleep(0.1)
time.sleep(0.5)
print("sent to", sent[0][0], "->", sent[0][1][:80])
print("page images:", images)
