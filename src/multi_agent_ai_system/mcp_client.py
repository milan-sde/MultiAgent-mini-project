import os
import asyncio

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')
# mcp client:

client = MultiServerMCPClient(
    {
        'tavily':{ # tavily is the name of the 'server' that we have given.
            'transport':'streamable_http',
            'url':f'https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}'
        }
    }
)


# intializing mcp:
search_tool = None

async def initialize_mcp():
    global search_tool
    if search_tool is not None:
        return

    tools = await client.get_tools()
    print('\nAvailable MCP tools:\n')

    for tool in tools:
        print(tool.name)

    search_tool = next(tool for tool in tools if tool.name == 'tavily_search')

async def tavily_mcp_search(query:str):
    await initialize_mcp()
    result = await search_tool.ainvoke(
        {
            'query':query
        }
    )
    return result