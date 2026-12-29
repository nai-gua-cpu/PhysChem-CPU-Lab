"""Water Lab's local-only stdio MCP. Each export owns a fresh Origin instance."""
import sys, os, json, asyncio, contextlib
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP

mcp=FastMCP('WaterLab Origin')

@mcp.tool()
async def waterlab_plot(result: dict) -> str:
    """Plot Water Lab /analyze output in a new Origin project and export to the job folder."""
    from origin_draw import draw
    return draw(result)

async def client():
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).resolve()),'server'],
                                  env=dict(os.environ,PYTHONUTF8='1'))
    async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
        await session.initialize()
        response=await session.call_tool('waterlab_plot',{'result':json.load(sys.stdin)})
        if response.isError:
            raise RuntimeError(response.content[0].text)

if __name__=='__main__':
    if sys.argv[1:]==['client']:asyncio.run(client())
    else:mcp.run()
