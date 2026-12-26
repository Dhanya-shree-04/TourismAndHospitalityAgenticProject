from .tools import (
    get_coordinates,
    get_routes
)


print(
    "===== TOMTOM TRAFFIC & ROUTE TEST ====="
)


# =========================================================
# USER INPUT
# =========================================================

start_place = input(
    "Enter starting place: "
)

destination = input(
    "Enter destination: "
)


# =========================================================
# GET START LOCATION
# =========================================================

start = get_coordinates(
    start_place
)


# =========================================================
# GET DESTINATION
# =========================================================

end = get_coordinates(
    destination
)


# =========================================================
# CHECK LOCATIONS
# =========================================================

if not start:

    print(
        "\nStarting location not found ❌"
    )

    exit()


if not end:

    print(
        "\nDestination not found ❌"
    )

    exit()


print(
    "\nLocations found! ✅"
)


# =========================================================
# DISPLAY START
# =========================================================

print(
    f"\nFROM: {start['name']}"
)

print(
    f"Latitude: {start['latitude']}"
)

print(
    f"Longitude: {start['longitude']}"
)


# =========================================================
# DISPLAY DESTINATION
# =========================================================

print(
    f"\nTO: {end['name']}"
)

print(
    f"Latitude: {end['latitude']}"
)

print(
    f"Longitude: {end['longitude']}"
)


# =========================================================
# CALCULATE ROUTES
# =========================================================

print(
    "\nCalculating routes... 🚗"
)


routes = get_routes(

    start["latitude"],
    start["longitude"],

    end["latitude"],
    end["longitude"]
)


# =========================================================
# CHECK ROUTES
# =========================================================

if not routes:

    print(
        "\nNo routes found ❌"
    )

    exit()


print(
    f"\n{len(routes)} route(s) found! ✅"
)


# =========================================================
# DISPLAY ROUTES
# =========================================================

for route in routes:

    print(
        "\n-----------------------------"
    )

    print(
        f"Route "
        f"{route['route_number']}"
    )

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


# =========================================================
# COMPLETED
# =========================================================

print(
    "\n===== ROUTE GEOMETRY TEST COMPLETED ====="
)