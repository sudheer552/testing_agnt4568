import asyncio
import json
import os
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def run():
    # Use the same connection method as main.py
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    try:
        print("Connecting to MCP...", flush=True)
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("MCP Initialized.", flush=True)
                
                # 1. Search with type="page"
                print("Searching for type='page' with limit 100...", flush=True)
                res = await session.call_tool("search_pages", arguments={"query": 'type="page"', "limit": 100})
                data = json.loads(res.content[0].text)
                pages = data.get("pages", data.get("results", []))
                print(f"Found {len(pages)} pages with type='page'", flush=True)
                
                # 2. Check for "known issue" page
                known_page = next((p for p in pages if "known" in p.get("title", "").lower()), None)
                if known_page:
                    print(f"Found 'known issue' page in general search: {known_page}", flush=True)
                else:
                    print("'known issue' page NOT found in the first 100 type='page' results.", flush=True)
                
                # 3. Search specifically for "known"
                print("Searching specifically for 'known'...", flush=True)
                res_known = await session.call_tool("search_pages", arguments={"query": "known", "limit": 10})
                data_known = json.loads(res_known.content[0].text)
                pages_known = data_known.get("pages", data_known.get("results", []))
                print(f"Specific search found {len(pages_known)} results.", flush=True)
                for p in pages_known:
                    print(f" - ID: {p.get('id')}, Title: {p.get('title')}, Space: {p.get('spaceKey')}", flush=True)

    except Exception as e:
        print(f"Error during debug: {e}", flush=True)

if __name__ == "__main__":
    asyncio.run(run())
