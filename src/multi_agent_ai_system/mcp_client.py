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
            'url':f'https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"'
        }
    }
)


