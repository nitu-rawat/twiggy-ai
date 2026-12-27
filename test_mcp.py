
import asyncio
import os

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


load_dotenv()

TOKEN = os.getenv("TWIGGY_TOKEN")

if not TOKEN:
    raise RuntimeError(
        "TWIGGY_TOKEN is missing. Add it to your .env file."
    )


async def main():
    url = "http://127.0.0.1:8001/mcp"

    headers = {
        "Authorization": f"Bearer {TOKEN}"
    }

    print("Connecting to Twiggy Genie MCP server...")

    async with streamablehttp_client(
        url,
        headers=headers
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            result = await session.list_tools()

            print("\nMCP connection successful!")
            print("\nAvailable tools:")

            for tool in result.tools:
                print(f"- {tool.name}")

            print(f"\nTotal tools: {len(result.tools)}")


if __name__ == "__main__":
    asyncio.run(main())
