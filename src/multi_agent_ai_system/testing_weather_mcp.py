import os
import asyncio
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')

client = MultiServerMCPClient(
    {
        'weather':{
            'transport':'stdio',
            'command':r'D:\Multi-Agent AI System\.venv\Scripts\python.exe',
            'args':[r'D:\Multi-Agent AI System\src\multi_agent_ai_system\custom_weather_mcp_server.py'],
            'env':{
                'OPENWEATHER_API_KEY' : OPENWEATHER_API_KEY
            }
        }
    }
)


async def main():
    print("Loading tools:\n")
    tools = await client.get_tools()
    print('\nTools : \n')

    for tool in tools:
        print(tool.name)

if __name__ == '__main__':
    asyncio.run(main())