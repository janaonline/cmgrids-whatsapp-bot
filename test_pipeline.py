"""Offline test: real MCP server + real tool dispatch; the Claude API is replaced by a stub
that asks for a search, then answers from what came back. Verifies the plumbing end to end."""
import types, bot

calls = []
def fake_create(model, max_tokens, system, tools, messages):
    if messages[-1]["role"] == "user" and isinstance(messages[-1]["content"], str):
        block = types.SimpleNamespace(type="tool_use", id="t1", name="search_guidelines",
                                      input={"query": "telecom electrical cable separation"})
        return types.SimpleNamespace(stop_reason="tool_use", content=[block])
    tool_out = messages[-1]["content"][0]["content"]
    calls.append(tool_out[:80])
    text = types.SimpleNamespace(type="text", text="Telecom aur electrical cable ke beech 1-1.2 m separation (Design Manual, PDF p.137).")
    return types.SimpleNamespace(stop_reason="end_turn", content=[text])

bot.claude.messages.create = fake_create
bot.MCP = bot.Mcp()
bot.run(bot.MCP.start())
print("reply:", bot.run(bot.answer(bot.MCP, "telecom aur electrical cable ki distance kitni honi chahiye?")))
print("tool result seen by model starts with:", calls[0])
