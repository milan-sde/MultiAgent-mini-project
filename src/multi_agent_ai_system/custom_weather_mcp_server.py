import requests
import os
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP('Weather Server')

OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')


@mcp.tool()
def get_current_weather(city: str):
    response = requests.get(
        'https://api.openweathermap.org/data/2.5/weather',
        params={
            'q': city,
            'appid': OPENWEATHER_API_KEY,
            'units': 'metric'
        }
    )

    data = response.json()

    if response.status_code != 200:
        return data

    return {
        'city': data['name'],
        'temperature_c': data['main']['temp'],
        'feels_like_c': data['main']['feels_like'],
        'humidity': data['main']['humidity'],
        'condition': data['weather'][0]['description'],
        'wind_speed': data['wind']['speed']
    }


@mcp.tool()
def get_forecast(city: str):
    response = requests.get(
        'https://api.openweathermap.org/data/2.5/forecast',
        params={
            'q': city,
            'appid': OPENWEATHER_API_KEY,
            'units': 'metric'
        }
    )

    data = response.json()

    if response.status_code != 200:
        return data

    forecast = []
    entries = data.get('list', [])

    # one reading per day (3-hour steps -> every 8th entry), up to 5 days
    for item in entries[:40:8]:
        forecast.append({
            'datetime': item.get('dt_txt', ''),
            'temperature': item.get('main', {}).get('temp'),
            'weather': item.get('weather', [{}])[0].get('description', '')
        })

    return {
        'city': data.get('city', {}).get('name', city),
        'forecast': forecast
    }

if __name__ == "__main__":
    mcp.run()