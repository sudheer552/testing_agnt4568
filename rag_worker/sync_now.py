import asyncio
from main import sync_confluence, init_qdrant

async def run_sync():
    print("Initializing Qdrant...")
    init_qdrant()
    print("Starting manual sync...")
    await sync_confluence()
    print("Manual sync completed.")

if __name__ == "__main__":
    asyncio.run(run_sync())
