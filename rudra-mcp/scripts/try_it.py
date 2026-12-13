"""Talk to the server the way an AI client would. Starts it over stdio, lists the tools, calls one.

    uv run python scripts/try_it.py                              # list tools, explain Kafka
    uv run python scripts/try_it.py explain_capability '{"name": "kubernetes"}'
    uv run python scripts/try_it.py evaluate_job_description '{"text": "Requirements:\\n- Python\\n- Kafka"}'
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main(tool: str, args: dict) -> None:
    params = StdioServerParameters(command="uv", args=["run", "rudra-mcp"], cwd=str(ROOT))
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        print(f"{len(tools.tools)} tools:", ", ".join(t.name for t in tools.tools), "\n")
        result = await session.call_tool(tool, args)
        print(f"{tool}({json.dumps(args)}) ->")
        print(json.dumps(json.loads(result.content[0].text), indent=2)[:3000])


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "explain_capability"
    arguments = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {"name": "kafka"}
    asyncio.run(main(name, arguments))
