"""Quick end-to-end test: connect over Streamable HTTP, list tools, call each one.

Run while server.py is running:  python test_client.py
"""

import asyncio
import json
import os

from mcp.client.client import Client

URL = os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp")


def show(result) -> None:
    for block in result.content:
        text = getattr(block, "text", None)
        if text:
            try:
                print(json.dumps(json.loads(text), indent=2))
            except ValueError:
                print(text)


async def main() -> None:
    async with Client(URL) as client:
        print(f"Connected. Protocol version: {client.protocol_version}\n")

        tools = await client.list_tools()
        print("Tools:")
        for t in tools.tools:
            print(f"  - {t.name}: {t.description.splitlines()[0]}")

        print("\n== get_overdue_invoices(days=60) ==")
        show(await client.call_tool("get_overdue_invoices", {"days": 60}))

        print("\n== find_account(name='sunset') ==")
        show(await client.call_tool("find_account", {"name": "sunset"}))

        print("\n== get_accounts_by_region(region='cebu') ==")
        show(await client.call_tool("get_accounts_by_region", {"region": "cebu"}))

        print("\n== create_followup_task(account_id=2, ...) ==")
        show(await client.call_tool(
            "create_followup_task",
            {"account_id": 2, "note": "Call Jon about the 120-day overdue invoice"},
        ))

        print("\n== summarize_account(account_id=2) ==")
        show(await client.call_tool("summarize_account", {"account_id": 2}))

        print("\n== bad input: get_overdue_invoices(days=999) ==")
        r = await client.call_tool("get_overdue_invoices", {"days": 999})
        print("isError:", r.isError if hasattr(r, "isError") else getattr(r, "is_error", None))
        show(r)


if __name__ == "__main__":
    asyncio.run(main())
