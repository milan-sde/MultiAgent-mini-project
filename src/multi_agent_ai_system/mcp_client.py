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


async def main():
    tools = await client.get_tools()

    # using the tavily_search tool from tavily mcp server:
    search_tool = next(tool for tool in tools if tool.name == 'tavily_search')
    result = await search_tool.ainvoke(
        {
            'query':'Best place in Ahmedabad?'
        }
    )

    print(result)


if __name__ == '__main__':
    asyncio.run(main())
