import os
import requests
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Get OpenWeather API key
OPEN_WEATHER_API_KEY = os.getenv("OPEN_WEATHER_API_KEY")


def get_coordinates(place):
    """
    Convert a place name into latitude and longitude.
    """

    if not OPEN_WEATHER_API_KEY:
        raise ValueError(
            "OPEN_WEATHER_API_KEY is missing in the .env file."
        )

    url = "https://api.openweathermap.org/geo/1.0/direct"

    params = {
        "q": place,
        "limit": 1,
        "appid": OPEN_WEATHER_API_KEY
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if not data:
        return None

    return {
        "latitude": data[0]["lat"],
        "longitude": data[0]["lon"],
        "city": data[0]["name"],
        "country": data[0].get("country", "")
    }


def get_current_weather(latitude, longitude):
    """
    Get current weather information.
    """

    url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": OPEN_WEATHER_API_KEY,
        "units": "metric"
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return {
        "temperature": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "weather_condition": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"]
    }


def get_forecast(latitude, longitude):
    """
    Get 5-day forecast with data every 3 hours.

    OpenWeather's forecast response contains 'pop',
    which represents probability of precipitation.
    """

    url = "https://api.openweathermap.org/data/2.5/forecast"

    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": OPEN_WEATHER_API_KEY,
        "units": "metric"
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    forecast_list = []

    for item in data.get("list", []):
        rain_probability = item.get("pop", 0)

        forecast_list.append({
            "date_time": item.get("dt_txt", ""),
            "temperature": item["main"]["temp"],
            "weather_condition": item["weather"][0]["description"],
            "rain_probability": round(rain_probability * 100)
        })

    return forecast_list


def get_weather_alerts(latitude, longitude):
    """
    Get weather alerts through OpenWeather One Call API.

    One Call access may not be enabled for every API key.
    If unavailable, return an empty list instead of failing
    the entire Weather Agent.
    """

    url = "https://api.openweathermap.org/data/3.0/onecall"

    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": OPEN_WEATHER_API_KEY,
        "units": "metric",
        "exclude": "minutely,hourly,daily"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        alerts = []

        for alert in data.get("alerts", []):
            alerts.append({
                "sender_name": alert.get("sender_name", ""),
                "event": alert.get("event", ""),
                "start": alert.get("start"),
                "end": alert.get("end"),
                "description": alert.get("description", ""),
                "tags": alert.get("tags", [])
            })

        return alerts

    except requests.exceptions.RequestException:
        # One Call may not be enabled for the current API key.
        return []


def get_weather(place):
    """
    Complete Weather Agent data.

    User only provides the place name.
    Coordinates are obtained automatically.
    """

    location = get_coordinates(place)

    if location is None:
        return None

    latitude = location["latitude"]
    longitude = location["longitude"]

    current = get_current_weather(
        latitude,
        longitude
    )

    forecast = get_forecast(
        latitude,
        longitude
    )

    alerts = get_weather_alerts(
        latitude,
        longitude
    )

    return {
        "city": location["city"],
        "country": location["country"],

        "coordinates": {
            "latitude": latitude,
            "longitude": longitude
        },

        "current": current,

        "forecast": forecast,

        "weather_alerts": alerts
    }