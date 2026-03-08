import asyncio
import json
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def run():
    server_params = StdioServerParameters(command='nc', args=['confluence_mcp', '8080'])
    async with stdio_client(server_params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            
            # Test if start/offset is supported
            print("Testing search_pages with start=10...")
            res = await s.call_tool('search_pages', arguments={'query': 'type="page"', 'limit': 10, 'start': 10})
            print(res.content[0].text[:500])

if __name__ == "__main__":
    asyncio.run(run())
