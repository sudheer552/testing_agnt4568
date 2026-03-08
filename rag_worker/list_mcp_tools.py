import asyncio
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession

async def list_mcp_tools():
    server_params = StdioServerParameters(command="nc", args=["confluence_mcp", "8080"])
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                print("--- MCP Tools ---")
                for tool in tools_result.tools:
                    print(f"Tool: {tool.name}")
                    print(f"Description: {tool.description}")
                    print(f"Schema: {tool.inputSchema}")
                    print("-" * 20)
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    asyncio.run(list_mcp_tools())
