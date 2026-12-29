import httpx
from pydantic import BaseModel, Field

from agent.tools.tool import Tool

# WMO weather interpretation codes returned by Open-Meteo.
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherArgs(BaseModel):
    city: str = Field(min_length=1, description="City name, e.g. 'Islamabad' or 'Karachi'")


def get_weather(args: WeatherArgs) -> str:
    try:
        with httpx.Client(timeout=10.0) as client:
            geo = client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": args.city, "count": 1, "language": "en", "format": "json"},
            )
            geo.raise_for_status()
            results = geo.json().get("results")
            if not results:
                return f"Could not find a location named '{args.city}'."

            place = results[0]
            lat, lon = place["latitude"], place["longitude"]
            location = f"{place['name']}, {place.get('country', '')}".strip(", ")

            forecast = client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
                },
            )
            forecast.raise_for_status()
            current = forecast.json()["current"]
    except httpx.HTTPError as error:
        return f"Could not fetch weather for '{args.city}': {error}"

    condition = WEATHER_CODES.get(current.get("weather_code"), "Unknown conditions")
    return (
        f"{location}: {condition}, {current['temperature_2m']}°C "
        f"(feels like {current['apparent_temperature']}°C), "
        f"humidity {current['relative_humidity_2m']}%, "
        f"wind {current['wind_speed_10m']} km/h"
    )


weather_tool = Tool(
    name="get_weather",
    description="Get the current weather for a city",
    args=WeatherArgs,
    execute=get_weather,
)
