import json

from .tools import get_weather


def weather_agent(place):
    """
    Weather Agent.

    Input:
        place - destination name

    Output:
        City
        Current weather
        Forecast
        Weather alerts
    """

    if not place or not place.strip():
        return {
            "city": None,
            "current": None,
            "forecast": [],
            "alerts": [],
            "error": "Destination cannot be empty."
        }

    place = place.strip()

    try:
        weather = get_weather(place)

    except Exception as e:
        return {
            "city": None,
            "current": None,
            "forecast": [],
            "alerts": [],
            "error": f"Weather API error: {str(e)}"
        }

    if weather is None:
        return {
            "city": None,
            "current": None,
            "forecast": [],
            "alerts": [],
            "error": "Location not found."
        }

    return {
        "city": weather.get("city"),
        "country": weather.get("country"),

        "coordinates": weather.get("coordinates"),

        "current": weather.get("current"),

        "forecast": weather.get("forecast", []),

        "alerts": weather.get("weather_alerts", [])
    }


if __name__ == "__main__":

    print("\n========================================")
    print("           WEATHER AGENT TEST")
    print("========================================")

    place = input("\nEnter destination: ").strip()

    result = weather_agent(place)

    print("\n========== WEATHER INFORMATION ==========")

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )

    print("\n========================================")
    print("        WEATHER AGENT TEST COMPLETE")
    print("========================================")