from agents.traffic_route.tools import (
    get_coordinates,
    get_routes
)


def route_traffic_agent(start_place, destination):

    if not start_place or not start_place.strip():
        return {
            "error": "Starting location cannot be empty."
        }

    if not destination or not destination.strip():
        return {
            "error": "Destination cannot be empty."
        }

    start_place = start_place.strip()
    destination = destination.strip()

    # Get starting location coordinates
    start = get_coordinates(start_place)

    if not start:
        return {
            "error": "Starting location not found."
        }

    # Get destination coordinates
    end = get_coordinates(destination)

    if not end:
        return {
            "error": "Destination not found."
        }

    # Calculate routes
    routes = get_routes(
        start["latitude"],
        start["longitude"],
        end["latitude"],
        end["longitude"]
    )

    if not routes:
        return {
            "start": start,
            "destination": end,
            "routes": [],
            "error": "No routes found."
        }

    return {
        "start": start,
        "destination": end,
        "routes": routes
    }


def print_route_results(result):

    if "error" in result:
        print("\n========================================")
        print("        ROUTE & TRAFFIC ERROR")
        print("========================================")
        print(result["error"])
        return

    start = result["start"]
    destination = result["destination"]
    routes = result["routes"]

    print("\n========================================")
    print("       ROUTE & TRAFFIC RESULTS")
    print("========================================")

    print(f"\nFROM: {start['name']}")
    print(f"Latitude: {start['latitude']}")
    print(f"Longitude: {start['longitude']}")

    print(f"\nTO: {destination['name']}")
    print(f"Latitude: {destination['latitude']}")
    print(f"Longitude: {destination['longitude']}")

    print(f"\n{len(routes)} route(s) found! ✅")

    for route in routes:

        print("\n-----------------------------")

        print(f"Route {route['route_number']}")

        print(
            f"Distance: "
            f"{route['distance_km']} km"
        )

        print(
            f"Travel Time: "
            f"{route['travel_time_minutes']} minutes"
        )

        print(
            f"Traffic Delay: "
            f"{route['traffic_delay_minutes']} minutes"
        )

        print(
            f"Traffic Status: "
            f"{route['traffic_status']}"
        )

        print(
            f"Route Points: "
            f"{len(route['geometry'])}"
        )

    print("\n========================================")
    print("    ROUTE & TRAFFIC AGENT COMPLETE")
    print("========================================")


if __name__ == "__main__":

    print("\n========================================")
    print("      TOMTOM TRAFFIC & ROUTE TEST")
    print("========================================")

    start_place = input(
        "\nEnter starting place: "
    ).strip()

    destination = input(
        "Enter destination: "
    ).strip()

    result = route_traffic_agent(
        start_place,
        destination
    )

    print_route_results(result)