import os
import ast
import json
import operator
import psycopg
import uuid

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AnyMessage, HumanMessage, AIMessage, SystemMessage

from langchain_groq import ChatGroq
# from tools.flight_tool import search_flights
# from mcp_client import tavily_mcp_search
from mcp_client import (
    tavily_mcp_search,
    aviation_mcp_call,
    get_airports,
    get_airlines,
    weather_mcp_search,
    forecast_mcp_search,
    extract_destination
)

from dotenv import load_dotenv
import asyncio

load_dotenv()


llm = ChatGroq(
    model='openai/gpt-oss-120b',
    temperature=0.5,
)

DATABASE_URL = os.getenv('DATABASE_URL')


# shared state


class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: str
    weather_results: str


# nodes

FLIGHT_AGENT_PROMPT = """You are a flight expert. Given the user query and airport/airline data, provide flight guidance covering:
1. Likely departure & arrival airports
2. Airlines serving this route & typical duration
3. Estimated airfare range & peak-season warning
4. Quick booking tips

Use bullet points. Be specific and practical.

User query: {query}
Airport data: {airport_data}
Airline data: {airline_data}"""


def flight_agent(state: TravelState):
    query = state['user_query']

    try:
        airports = asyncio.run(
            aviation_mcp_call('list_airports')
        )
        airlines = asyncio.run(
            aviation_mcp_call('list_airlines')
        )

        prompt = FLIGHT_AGENT_PROMPT.format(
            query=query,
            airport_data=str(airports)[:1500],
            airline_data=str(airlines)[:1500]
        )

        response = llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content='Provide the flight guidance now.')
        ])

        flight_data = response.content

    except Exception as e:
        flight_data = f'Flight information unavailable: {str(e)}'

    return {
        'flight_results': flight_data,
        'messages': [
            AIMessage(
                content='Flight recommendation generated.'
            )
        ],
        'llm_calls': state.get('llm_calls', 0) + 1
    }


def hotel_agent(state: TravelState):
    query = f"Best hotels for {state['user_query']}"
    # hotel_results = tavily_search(query)
    hotel_results = asyncio.run(
        tavily_mcp_search(query)
    )

    return {
        'hotel_results': hotel_results,
        'messages': [
            AIMessage(content='Hotel information fetched.')
        ],
        'llm_calls': state.get('llm_calls', 0) + 1
    }


def _normalize_tool_result(value):
    """Convert MCP tool output (JSON string / python repr / content blocks) into python objects."""
    if isinstance(value, list) and value and all(isinstance(v, dict) and "text" in v for v in value):
        value = "\n".join(str(v["text"]) for v in value)
    if isinstance(value, str):
        s = value.strip()
        try:
            return json.loads(s)
        except Exception:
            pass
        try:
            return ast.literal_eval(s)
        except Exception:
            pass
    return value


# weather agent;
def weather_agent(state: TravelState):
    city = extract_destination(state['user_query'])

    try:
        weather_data = asyncio.run(weather_mcp_search(city))
    except Exception as e:
        weather_data = {'error': str(e)}

    try:
        forecast_data = asyncio.run(forecast_mcp_search(city))
    except Exception as e:
        forecast_data = {'error': str(e)}

    weather_payload = {
        'city': city,
        'current': _normalize_tool_result(weather_data),
        'forecast': _normalize_tool_result(forecast_data),
    }

    return {
        'weather_results': json.dumps(weather_payload, default=str),
        'messages': [
            AIMessage(content='Weather information fetched.')
        ],
        'llm_calls': state.get('llm_calls', 0) + 1
    }


def itinerary_agent(state: TravelState):
    prompt = """You are an expert travel planner. Create a day-by-day travel itinerary using the data below.

User query: {query}

Flights: {flight_results}
Hotels: {hotel_results}
Weather: {weather_results}

Output format:
Day 1: [activities, dining, notes]
Day 2: [activities, dining, notes]
...

Be specific, practical, and include practical timing where helpful.""".format(
        query=state['user_query'],
        flight_results=state['flight_results'],
        hotel_results=state['hotel_results'],
        weather_results=state['weather_results'],
    )

    response = llm.invoke([
        SystemMessage(content='You are an expert travel planner. Create detailed, practical itineraries.'),
        HumanMessage(content=prompt)
    ])

    return {
        'itinerary': response.content,
        'messages': [response],
        'llm_calls': state.get('llm_calls', 0) + 1
    }




# Create the state graph

graph = StateGraph(TravelState)
graph.add_node('flight_agent', flight_agent)
graph.add_node('hotel_agent', hotel_agent)
graph.add_node('weather_agent',weather_agent)
graph.add_node('itinerary_agent', itinerary_agent)



# connection establishement:

graph.add_edge(START, 'flight_agent')
graph.add_edge('flight_agent', 'hotel_agent')
graph.add_edge('hotel_agent', 'weather_agent')
graph.add_edge('weather_agent', 'itinerary_agent')
graph.add_edge('itinerary_agent', END)

# memory: postgress db

_conn = psycopg.connect(DATABASE_URL, autocommit=True)
checkpointer = PostgresSaver(_conn)
checkpointer.setup()


app = graph.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    # config = {
    #     'configurable':{
    #         'thread_id':'user_milan'
    #     }
    # }

    config = {
        'configurable': {
            'thread_id': str(uuid.uuid4())
        }
    }

    user_input = input("Enter your travel request... ")

    result = app.invoke(
        {
            'messages': [HumanMessage(content=user_input)],
            'user_query': user_input,
            'flight_results': '',
            'hotel_results': '',
            'weather_results':'',
            'itinerary':'',
            'llm_calls': 0
        },
        config=config
    )

    print('\n FINAL RESPONSE \n')

    for msg in result['messages']:
        print(msg.content)
