# Multi-Agent AI Travel Planner

An end-to-end travel planning application built with LangGraph, LangChain, Streamlit, PostgreSQL, Groq, Tavily, OpenWeather, and Model Context Protocol (MCP) servers.

The system accepts a natural-language trip request and coordinates four specialized agents:

1. **Flight agent** - gathers airport and airline information from the Aviationstack MCP server.
2. **Hotel agent** - searches hotel and destination information with Tavily MCP.
3. **Weather agent** - extracts the destination and calls a custom OpenWeather MCP server for current weather and forecasts.
4. **Itinerary agent** - combines all agent results and generates a practical day-by-day plan with Groq.

The Streamlit interface shows planning progress and presents flights, hotels, weather, and the final itinerary. The command-line interface provides the same planning flow without the browser UI.

## Features

- Natural-language travel requests
- Flight, hotel, and weather research
- Weather-aware itinerary generation
- Streamlit dashboard with live agent progress
- Persistent conversation state through LangGraph and PostgreSQL
- Separate MCP integrations for Tavily, Aviationstack, and OpenWeather
- Multiple conversation threads

## Architecture

```text
User request
    |
    v
Streamlit UI or Python CLI
    |
    v
LangGraph travel workflow
    |
    +--> Flight agent --> Aviationstack MCP
    +--> Hotel agent  --> Tavily MCP
    +--> Weather agent --> destination extraction + OpenWeather MCP
    |
    v
Itinerary agent --> Groq LLM
    |
    v
Final itinerary
```

PostgreSQL is used as the LangGraph checkpointer, so each `thread_id` can keep its own planning state.

## Project Structure

```text
.
├── src/multi_agent_ai_system/
│   ├── main.py                    # LangGraph workflow and CLI entry point
│   ├── streamlit.py               # Streamlit interface
│   ├── mcp_client.py              # MCP client and tool wrappers
│   ├── custom_weather_mcp_server.py
│   └── aviationstack-mcp/         # Embedded Aviationstack MCP server
├── pyproject.toml                 # Root application dependencies
├── uv.lock                        # Locked root dependencies
├── .env                           # Local secrets (create this file)
└── README.md
```

## Prerequisites

Install the following before setup:

- Windows with PowerShell
- Python **3.12 or newer** for the root application
- Python **3.13 or newer** for the Aviationstack MCP server
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- PostgreSQL with a database available locally
- API keys:
  - Groq
  - Tavily
  - Aviationstack
  - OpenWeather

PostgreSQL must be running before you launch the application. The database URL and API keys are read from `.env`.

## 1. Create the Environment File

Create `.env` in the repository root:

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/langgraph_project
```

Never commit `.env` or real API keys. `.env` is excluded by `.gitignore`.

Create the PostgreSQL database. With `psql`, run:

```sql
CREATE DATABASE langgraph_project;
```

Adjust the username, password, host, port, and database name in `DATABASE_URL` to match your PostgreSQL installation.

## 2. Install the Root Application

Open PowerShell in the repository root:

```powershell
cd "C:\path\to\Multi-Agent-AI-System"
uv sync
```

This creates a root `.venv` and installs the dependencies declared in `pyproject.toml`.

## 3. Install the Aviationstack MCP Server

The Aviationstack server has its own Python environment and dependency set:

```powershell
cd "src\multi_agent_ai_system\aviationstack-mcp"
uv sync
cd "..\..\.."
```

The MCP client resolves the local `.venv` Python executables relative to the project, so it does not require a machine-specific path.

## 4. Run the Streamlit Application

From the repository root:

```powershell
uv run streamlit run src\multi_agent_ai_system\streamlit.py
```

Open the URL printed by Streamlit, usually:

```text
http://localhost:8501
```

Enter a request such as:

```text
Plan a 5-day trip to Singapore from Ahmedabad for 2 people under 2 lakh rupees
```

The interface includes:

- **Plan Trip** - submit a request and see planning progress
- **My Trips** - review conversation history for the current thread
- **Settings** - change or reset the conversation thread

## 5. Run the Command-Line Interface

From the repository root:

```powershell
uv run python -m multi_agent_ai_system.main
```

Enter the prompt when requested:

```text
Enter your travel request... Plan a 5-day trip to Dubai from Ahmedabad
```

The CLI prints the flight guidance, hotel results, weather data, and final itinerary.

## How the Workflow Works

The LangGraph workflow in `main.py` uses this fixed order:

```text
START
  -> flight_agent
  -> hotel_agent
  -> weather_agent
  -> itinerary_agent
  -> END
```

Each node writes its result into the shared `TravelState`:

| Field | Purpose |
|---|---|
| `messages` | Conversation and agent messages |
| `user_query` | Original natural-language request |
| `flight_results` | Flight and airport guidance |
| `hotel_results` | Tavily hotel or stay search results |
| `weather_results` | Extracted destination plus current weather and forecast |
| `itinerary` | Final itinerary generated by the LLM |
| `llm_calls` | Number of agent LLM calls made |

The application creates a unique thread ID for each CLI run or Streamlit session. PostgreSQL persists the graph state for that thread.

## MCP Integrations

| Integration | Server source | Purpose |
|---|---|---|
| Tavily | Hosted MCP URL | Hotel and destination web search |
| Aviationstack | `aviationstack-mcp` subproject | Airports, airlines, and aviation reference data |
| OpenWeather | `custom_weather_mcp_server.py` | Current weather and five-day forecast |

The MCP tools are initialized by `mcp_client.py`. The client discovers available tools and invokes only the tools required by the workflow.

The embedded Aviationstack server documentation is available in [src/multi_agent_ai_system/aviationstack-mcp/README.md](src/multi_agent_ai_system/aviationstack-mcp/README.md).

## Verification and Troubleshooting

### Test the weather MCP server

```powershell
uv run python src\multi_agent_ai_system\testing_weather_mcp.py
```

This should print the MCP tool discovery results and confirm that `get_current_weather` and `get_forecast` are available.

### PostgreSQL connection errors

Confirm:

- PostgreSQL is running.
- The database exists.
- `DATABASE_URL` has the correct host, port, username, password, and database name.
- The PostgreSQL port is reachable.

Example connection URL:

```text
postgresql://postgres:your_password@localhost:5432/langgraph_project
```

### Invalid or missing API key

Confirm the key names in `.env` exactly match:

- `GROQ_API_KEY`
- `TAVILY_API_KEY`
- `AVIATIONSTACK_API_KEY`
- `OPENWEATHER_API_KEY`

Restart the application after changing `.env`.

### Aviationstack MCP cannot start

From the subproject directory:

```powershell
cd "src\multi_agent_ai_system\aviationstack-mcp"
uv sync
uv run python -m aviationstack_mcp
```

Confirm Python 3.13 or newer is available to `uv`. The root MCP client resolves the subproject's own `.venv` automatically.

### Import or module errors

From the repository root:

```powershell
uv sync
```

Then use `uv run` rather than an unrelated global Python installation. This ensures the project virtual environment and dependency versions are used.

## Development

Run the CLI for an end-to-end graph test:

```powershell
uv run python -m multi_agent_ai_system.main
```

Run the Streamlit app while iterating on the interface:

```powershell
uv run streamlit run src\multi_agent_ai_system\streamlit.py
```

Main files to edit:

- `main.py` - agents, graph flow, state, and CLI behavior
- `streamlit.py` - UI and streamed results
- `mcp_client.py` - MCP connections and tool wrappers
- `custom_weather_mcp_server.py` - weather tools

## Security

- Do not share `.env`.
- Rotate keys immediately if they have been exposed.
- Use separate keys for development and production.
- Verify external flight, hotel, visa, and weather information before making real travel decisions.
