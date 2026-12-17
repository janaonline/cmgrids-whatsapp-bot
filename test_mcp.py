"""Call the MCP server over stdio with the four user questions to verify retrieval."""
import asyncio, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

QUESTIONS = [
    "footpath utility order which line property side road side",
    "all utilities under footpath or road allowed",
    "existing sewer line in middle of road shift under footpath compulsory",
    "utility both sides of road or one side allowed",
]

async def main():
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("Tools:", [t.name for t in tools.tools])
            for q in QUESTIONS:
                res = await s.call_tool("search_guidelines", {"query": q, "max_results": 2})
                print("\n### Q:", q)
                print(res.content[0].text[:700], "...")

asyncio.run(main())
