import os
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
    model='openai/gpt-oss-120b'
)

DATABASE_URL = os.getenv('DATABASE_URL')


# shared state


class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinenary: str
    llm_calls: str
    weather_results: str


# nodes
FLIGT_AGENT_PROMPT = '''
You are a travel flight expert.

User query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airport_data}

Generate:
1. Likely departure airport
2. Likely arrival airport
3. Airlines serving this route
4. Typical flight duration
5. Estimated airfare range
6. Peak season pricing warning
7. Booking price

return concise travel guidance.
'''


def flight_agent(state: TravelState):
    query = state['user_query']

    try:
        airports = asyncio.run(
            aviation_mcp_call('list_airports')
        )
        airlines = asyncio.run(
            aviation_mcp_call('list_airlines')
        )

        prompt = FLIGT_AGENT_PROMPT.format(
            query=query,
            airport_data=str(airports)[:3000],
            airline_data=str(airlines)[:3000]
        )

        response = llm.invoke([
            SystemMessage(
                content='You are an expert travel flight planner.'
            ),
            HumanMessage(content=prompt)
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


# weather agent;
def weather_agent(state: TravelState):
    city = extract_destination(state['user_query'])

    weather_data = asyncio.run(weather_mcp_search(city))
    forecast_data = asyncio.run(forecast_mcp_search(city))

    return {
        'weather_results': f'''
        Current Weather: {weather_data}

        Forecast: {forecast_data}
        ''',
        'messages': [
            AIMessage(content='Weather information fetched.')
        ]
    }


def itinerary_agent(state: TravelState):
    prompt = f'''
    Create a travel itinerary.
    User query:
    {state['user_query']}
    
    Flight Results:
    {state['flight_results']}

    Hotel Results:
    {state['hotel_results']}

    Weather Information:
    {state['weather_results']}
    '''

    response = llm.invoke([
        SystemMessage(content='You are a expert travel planner.'),
        HumanMessage(content=prompt)
    ])

    return {
        'itinerary': response.content,
        'messages': [response],
        'llm_calls': state.get('llms_calls', 0) + 1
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
graph.add_edge('hotel_agent', 'itinerary_agent')
graph.add_edge('weather_agent','weather_agent')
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
            'llm_calls': 0
        },
        config=config
    )

    print('\n FINAL RESPONSE \n')

    for msg in result['messages']:
        print(msg.content)
