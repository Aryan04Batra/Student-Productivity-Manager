
import random
import requests
from datetime import datetime, date



# Weather API 

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


PLEASANT_CODES = {0, 1, 2}


def get_weather(city: str):
    """
    Fetch current weather for the given city using Open-Meteo's free
    geocoding + forecast APIs (no API key needed).

    Returns a dict with city, country, temperature (°C), windspeed (km/h),
    weathercode, and a human-readable description, or None if the lookup
    fails for any reason (no internet, unknown city, etc).
    """
    if not city or not city.strip():
        return None

    try:
        
        geo_resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city.strip(), "count": 1},
            timeout=6,
        )
        geo_data = geo_resp.json()
        results = geo_data.get("results")
        if not results:
            return None

        location = results[0]
        lat, lon = location["latitude"], location["longitude"]

    
        weather_resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current_weather": True},
            timeout=6,
        )
        weather_data = weather_resp.json()
        current = weather_data.get("current_weather")
        if not current:
            return None

        code = current.get("weathercode", -1)
        return {
            "city": location.get("name", city),
            "country": location.get("country", ""),
            "temperature": current.get("temperature"),
            "windspeed": current.get("windspeed"),
            "weathercode": code,
            "description": WMO_CODES.get(code, "Unknown conditions"),
        }
    except Exception:
        return None


def is_pleasant_weather(weather: dict) -> bool:
    """
    Decide whether the weather is 'pleasant' enough to recommend doing
    outdoor tasks: clear/mostly-clear skies, a comfortable temperature
    range (15-30°C), and not too windy.
    """
    if not weather or weather.get("temperature") is None:
        return False

    code_ok = weather.get("weathercode") in PLEASANT_CODES
    temp = weather.get("temperature")
    temp_ok = 15 <= temp <= 30
    wind_ok = (weather.get("windspeed") or 0) < 25

    return code_ok and temp_ok and wind_ok



# Motivational quote API 


FALLBACK_QUOTES = [
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("Success is the sum of small efforts repeated day in and day out.", "Robert Collier"),
    ("Don't watch the clock; do what it does — keep going.", "Sam Levenson"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("The future depends on what you do today.", "Mahatma Gandhi"),
    ("You don't have to be great to start, but you have to start to be great.", "Zig Ziglar"),
    ("Discipline is the bridge between goals and accomplishment.", "Jim Rohn"),
    ("Small steps every day lead to big results.", "Unknown"),
    ("Action is the foundational key to all success.", "Pablo Picasso"),
    ("Your future is created by what you do today, not tomorrow.", "Unknown"),
]


def get_daily_quote():
    """
    Fetch a motivational quote from the ZenQuotes API. Falls back to a
    local list of quotes if the API is unreachable.

    Returns a tuple: (quote_text, author).
    """
    try:
        resp = requests.get("https://zenquotes.io/api/random", timeout=6)
        data = resp.json()
        if isinstance(data, list) and data:
            return data[0].get("q", "").strip(), data[0].get("a", "Unknown").strip()
    except Exception:
        pass

    return random.choice(FALLBACK_QUOTES)


# Date / time helpers


def days_until(due_date_str: str):
    """Return the (signed) number of days from today until due_date_str (YYYY-MM-DD)."""
    try:
        due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    return (due - date.today()).days


def format_days_remaining(due_date_str: str) -> str:
    """Return a friendly human-readable string describing how soon a task is due."""
    delta = days_until(due_date_str)
    if delta is None:
        return "No due date"
    if delta < 0:
        return f"Overdue by {abs(delta)} day(s)"
    if delta == 0:
        return "Due today"
    if delta == 1:
        return "Due tomorrow"
    return f"Due in {delta} days"
