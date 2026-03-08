import asyncio
import json
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def diag():
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    try:
        async with stdio_client(server_params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                res = await s.call_tool("search_pages", arguments={"query": 'type="page"'})
                print(res.content[0].text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(diag())
