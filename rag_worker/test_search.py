import asyncio
import json
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def test_search():
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                
                print("Searching for all pages...")
                # Try a broader search
                search_result = await session.call_tool("search_pages", arguments={"query": 'type="page"', "limit": 50})
                raw_text = search_result.content[0].text
                pages = json.loads(raw_text)
                if isinstance(pages, dict) and "results" in pages:
                    pages = pages["results"]
                
                print(f"Found {len(pages)} pages.")
                for page in pages:
                    print(f"ID: {page.get('id')}, Title: {page.get('title')}")
                    
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_search())
