import asyncio
import json
import sys
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def run_diag():
    print("Connecting to MCP...")
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("MCP Initialized.")
                
                # 1. Get Spaces
                print("\n--- Listing Spaces ---")
                spaces_res = await session.call_tool("get_spaces", arguments={})
                print(f"Raw Spaces: {spaces_res.content[0].text[:500]}...")
                
                # 2. Search for 'known'
                print("\n--- Searching for 'known' ---")
                search_res = await session.call_tool("search_pages", arguments={"query": 'title ~ "known"'})
                print(f"Search Results: {search_res.content[0].text[:500]}...")
                
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_diag())
