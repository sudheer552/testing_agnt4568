import asyncio
import json
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def test_spaces():
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                
                print("Getting spaces...")
                spaces_result = await session.call_tool("get_spaces", arguments={})
                raw_text = spaces_result.content[0].text
                spaces_data = json.loads(raw_text)
                
                # AnswerAI might return results in a 'results' key or directly
                spaces = spaces_data.get("results", []) if isinstance(spaces_data, dict) else spaces_data
                
                print(f"Found {len(spaces)} spaces.")
                for s in spaces:
                    print(f"Key: {s.get('key')}, Name: {s.get('name')}")
                    
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_spaces())
