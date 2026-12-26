import os
import requests
from dotenv import load_dotenv

# Load .env
load_dotenv()

# TomTom API key
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")

BASE_URL = "https://api.tomtom.com"


# =========================================================
# 1. GEOCODING
# =========================================================

def get_coordinates(place):
    """
    Convert a place name into latitude and longitude.
    """

    url = (
        f"{BASE_URL}/search/2/geocode/"
        f"{requests.utils.quote(place)}.json"
    )

    params = {
        "key": TOMTOM_API_KEY,
        "limit": 1
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    results = data.get("results", [])

    if not results:
        return None

    position = results[0]["position"]

    return {
        "name": results[0]["address"].get(
            "freeformAddress",
            place
        ),
        "latitude": position["lat"],
        "longitude": position["lon"]
    }


# =========================================================
# 2. TRAFFIC STATUS
# =========================================================

def get_traffic_status(delay_minutes):
    """
    Convert traffic delay into a simple traffic status.
    """

    if delay_minutes <= 5:
        return "LOW"

    elif delay_minutes <= 15:
        return "MEDIUM"

    else:
        return "HIGH"


# =========================================================
# 3. ROUTE CALCULATION + GEOMETRY
# =========================================================

def get_routes(
    start_lat,
    start_lon,
    end_lat,
    end_lon
):
    """
    Get multiple routes between two locations
    including route geometry.
    """

    locations = (
        f"{start_lat},{start_lon}:"
        f"{end_lat},{end_lon}"
    )

    url = (
        f"{BASE_URL}/routing/1/"
        f"calculateRoute/{locations}/json"
    )

    params = {
        "key": TOMTOM_API_KEY,
        "traffic": "true",
        "maxAlternatives": 2,
        "routeRepresentation": "polyline"
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    routes = data.get("routes", [])

    if not routes:
        return []

    route_options = []

    for index, route in enumerate(
        routes,
        start=1
    ):

        summary = route["summary"]

        # -------------------------------------------------
        # Traffic delay
        # -------------------------------------------------

        traffic_delay = round(
            summary.get(
                "trafficDelayInSeconds",
                0
            ) / 60,
            2
        )

        # -------------------------------------------------
        # Traffic status
        # -------------------------------------------------

        traffic_status = get_traffic_status(
            traffic_delay
        )

        # -------------------------------------------------
        # Route geometry
        # -------------------------------------------------

        geometry = []

        legs = route.get(
            "legs",
            []
        )

        for leg in legs:

            points = leg.get(
                "points",
                []
            )

            for point in points:

                geometry.append([
                    point["latitude"],
                    point["longitude"]
                ])

        # -------------------------------------------------
        # Store route
        # -------------------------------------------------

        route_options.append({

            "route_number": index,

            "distance_km": round(
                summary["lengthInMeters"] / 1000,
                2
            ),

            "travel_time_minutes": round(
                summary["travelTimeInSeconds"] / 60,
                2
            ),

            "traffic_delay_minutes":
                traffic_delay,

            "traffic_status":
                traffic_status,

            "geometry":
                geometry
        })

    return route_options