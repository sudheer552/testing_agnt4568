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
            print("Fetching Batch for space = '1EE' (ordered)...")
            res1 = await s.call_tool('search_pages', arguments={'query': 'space = "1EE" order by lastmodified desc', 'limit': 10})
            data1 = json.loads(res1.content[0].text)
            pages1 = data1.get('pages', [])
            print(f"Space 1EE ordered batch received {len(pages1)} pages.")
            for p in pages1:
                print(f" - ID: {p.get('id')}, Title: {p.get('title')}")
                if "dataproc" in p.get("title", "").lower():
                    print("FOUND DATAPROC in the ordered space search!")

if __name__ == "__main__":
    asyncio.run(run())
