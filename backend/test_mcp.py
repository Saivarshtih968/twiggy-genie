
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    token = os.environ["TWIGGY_TEST_TOKEN"]

    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers={"Authorization": f"Bearer {token}"}
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            result = await session.call_tool(
                "get_menu",
                arguments={"restaurant_id": "R058"}
            )

            print("\nMENU RESULT:")
            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

asyncio.run(main())
