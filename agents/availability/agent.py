
# =========================================================
# AVAILABILITY AGENT
# =========================================================

def availability_agent(
    selected_plan,
    coordinator_result
):
    """
    Re-checks live/current availability after the user
    selects a travel plan.

    Checks:
    - Hotel availability
    - Room availability
    - Transport availability
    - Seat availability

    Also passes:
    - Hotel price per night
    - Selected room
    - Trip duration

    to the Booking Agent for final price calculation.
    """

    result = {
        "status": "available",
        "selected_plan": selected_plan,
        "hotel": {},
        "room": {},
        "transport": {},
        "seats": {},
        "trip": {},
        "errors": []
    }

    # =====================================================
    # BASIC VALIDATION
    # =====================================================

    if not isinstance(selected_plan, dict):
        return {
            "status": "error",
            "message": "Invalid selected plan.",
            "errors": ["Selected plan must be a dictionary."]
        }

    if not isinstance(coordinator_result, dict):
        return {
            "status": "error",
            "message": "Invalid coordinator result.",
            "errors": ["Coordinator result must be a dictionary."]
        }

    # =====================================================
    # GET TRIP DETAILS
    # =====================================================

    trip_details = coordinator_result.get(
        "trip_details",
        {}
    )

    if not isinstance(trip_details, dict):
        trip_details = {}

    # -----------------------------------------------------
    # NUMBER OF TRAVELERS
    # -----------------------------------------------------

    number_of_travelers = trip_details.get(
        "number_of_travelers",
        0
    )

    try:
        number_of_travelers = int(
            number_of_travelers
        )
    except (ValueError, TypeError):
        number_of_travelers = 0

    # -----------------------------------------------------
    # TRIP DURATION
    # -----------------------------------------------------

    duration = trip_details.get(
        "duration",
        selected_plan.get("duration", 1)
    )

    try:
        duration = int(duration)
    except (ValueError, TypeError):
        duration = 1

    if duration <= 0:
        duration = 1

    # Store trip details for Booking Agent
    result["trip"] = {
        "duration": duration,
        "number_of_travelers": number_of_travelers,
        "travel_date": trip_details.get(
            "travel_date"
        ),
        "from_location": trip_details.get(
            "from_location"
        ),
        "destination": trip_details.get(
            "destination"
        )
    }

    # =====================================================
    # GET HOTEL DATA
    # =====================================================

    hotel_data = coordinator_result.get(
        "hotel",
        {}
    )

    if not isinstance(hotel_data, dict):
        hotel_data = {}

    hotels = hotel_data.get(
        "hotels",
        []
    )

    if not isinstance(hotels, list):
        hotels = []

    selected_hotel_name = selected_plan.get(
        "hotel",
        ""
    )

    # =====================================================
    # FIND HOTEL
    # =====================================================

    selected_hotel = None

    selected_name = str(
        selected_hotel_name
    ).lower()

    if isinstance(hotels, list):

        for hotel in hotels:

            if not isinstance(hotel, dict):
                continue

            hotel_name = str(
                hotel.get("name", "")
            ).lower()

            # Match the hotel name even if the plan
            # contains additional room/price information.
            if hotel_name and hotel_name in selected_name:
                selected_hotel = hotel
                break

    # =====================================================
    # HOTEL AVAILABILITY
    # =====================================================

    if selected_hotel is None:

        result["errors"].append(
            f"Hotel '{selected_hotel_name}' "
            "was not found in Hotel Agent results."
        )

    else:

        room_available = selected_hotel.get(
            "room_availability",
            False
        )

        available_rooms = selected_hotel.get(
            "available_rooms",
            0
        )

        # -------------------------------------------------
        # HOTEL PRICE
        # -------------------------------------------------

        price_per_night = selected_hotel.get(
            "price_per_night",
            0
        )

        try:
            price_per_night = float(
                price_per_night
            )
        except (ValueError, TypeError):
            price_per_night = 0

        result["hotel"] = {
            "name": selected_hotel.get(
                "name"
            ),
            "description": selected_hotel.get(
                "description",
                ""
            ),
            "price_per_night": price_per_night,
            "rating": selected_hotel.get(
                "rating"
            ),
            "available": bool(
                room_available
            ),
            "available_rooms": available_rooms,
            "room_types": selected_hotel.get(
                "room_types",
                []
            ),
            "url": selected_hotel.get(
                "url",
                ""
            )
        }

        if not room_available:

            result["errors"].append(
                f"Hotel '{selected_hotel.get('name')}' "
                "is currently unavailable."
            )

    # =====================================================
    # ROOM AVAILABILITY
    # =====================================================

    # Assume maximum 2 travelers per room.
    required_rooms = (
        (number_of_travelers + 1) // 2
        if number_of_travelers > 0
        else 0
    )

    if selected_hotel is not None:

        available_rooms = selected_hotel.get(
            "available_rooms",
            0
        )

        try:
            available_rooms = int(
                available_rooms
            )
        except (ValueError, TypeError):
            available_rooms = 0

        rooms_available = (
            available_rooms >= required_rooms
        )

        # -------------------------------------------------
        # SELECTED ROOM
        # -------------------------------------------------

        selected_room = selected_plan.get(
            "selected_room",
            ""
        )

        # If Selection Agent stored the room in
        # availability input, use it.
        if not selected_room:

            selected_room = selected_plan.get(
                "room",
                ""
            )

        result["room"] = {
            "name": selected_room,
            "required_rooms": required_rooms,
            "available_rooms": available_rooms,
            "available": rooms_available
        }

        if not rooms_available:

            result["errors"].append(
                f"Only {available_rooms} room(s) available, "
                f"but {required_rooms} room(s) required."
            )

    # =====================================================
    # GET TRANSPORT DATA
    # =====================================================

    transport_data = coordinator_result.get(
        "transport",
        {}
    )

    if not isinstance(transport_data, dict):
        transport_data = {}

    transport_options = transport_data.get(
        "options",
        []
    )

    if not isinstance(transport_options, list):
        transport_options = []

    selected_transport_name = selected_plan.get(
        "transport",
        ""
    )

    # =====================================================
    # FIND TRANSPORT
    # =====================================================

    selected_transport = None

    selected_transport_name_lower = str(
        selected_transport_name
    ).lower()

    if isinstance(transport_options, list):

        for option in transport_options:

            if not isinstance(option, dict):
                continue

            transport_name = str(
                option.get("name", "")
            ).lower()

            if (
                transport_name
                and transport_name
                in selected_transport_name_lower
            ):
                selected_transport = option
                break

    # =====================================================
    # TRANSPORT AVAILABILITY
    # =====================================================

    if selected_transport is None:

        result["errors"].append(
            f"Transport '{selected_transport_name}' "
            "was not found in Transport Agent results."
        )

    else:

        transport_price = selected_transport.get(
            "price",
            0
        )

        try:
            transport_price = float(
                transport_price
            )
        except (ValueError, TypeError):
            transport_price = 0

        result["transport"] = {
            "name": selected_transport.get(
                "name"
            ),
            "transport_type": selected_transport.get(
                "transport_type"
            ),
            "available": True,
            "travel_date": selected_transport.get(
                "travel_date"
            ),
            "from": selected_transport.get(
                "from"
            ),
            "to": selected_transport.get(
                "to"
            ),
            "departure": selected_transport.get(
                "departure"
            ),
            "arrival": selected_transport.get(
                "arrival"
            ),
            "duration": selected_transport.get(
                "duration"
            ),
            "price": transport_price,
            "seats": selected_transport.get(
                "seats",
                0
            )
        }

    # =====================================================
    # SEAT AVAILABILITY
    # =====================================================

    if selected_transport is not None:

        available_seats = selected_transport.get(
            "seats",
            0
        )

        try:
            available_seats = int(
                available_seats
            )
        except (ValueError, TypeError):
            available_seats = 0

        seats_available = (
            available_seats >= number_of_travelers
        )

        result["seats"] = {
            "required_seats": number_of_travelers,
            "available_seats": available_seats,
            "available": seats_available
        }

        if not seats_available:

            result["errors"].append(
                f"Only {available_seats} seat(s) available, "
                f"but {number_of_travelers} seat(s) required."
            )

    # =====================================================
    # FINAL STATUS
    # =====================================================

    if result["errors"]:

        result["status"] = "unavailable"

        result["message"] = (
            "Selected plan is not currently available."
        )

    else:

        result["status"] = "available"

        result["message"] = (
            "Selected plan availability confirmed."
        )

    # =====================================================
    # DISPLAY RESULT
    # =====================================================

    print("\n================================")
    print("       AVAILABILITY AGENT")
    print("================================")

    print(
        f"\nSelected Plan: "
        f"{selected_plan.get('plan_name')}"
    )

    print(
        f"Hotel Available: "
        f"{result['hotel'].get('available', False)}"
    )

    print(
        f"Hotel Price: "
        f"₹{result['hotel'].get('price_per_night', 0):,.0f}/night"
    )

    print(
        f"Rooms Available: "
        f"{result['room'].get('available', False)}"
    )

    print(
        f"Selected Room: "
        f"{result['room'].get('name', '')}"
    )

    print(
        f"Required Rooms: "
        f"{result['room'].get('required_rooms', 0)}"
    )

    print(
        f"Trip Duration: "
        f"{result['trip'].get('duration', 1)} days"
    )

    print(
        f"Transport Available: "
        f"{result['transport'].get('available', False)}"
    )

    print(
        f"Seats Available: "
        f"{result['seats'].get('available', False)}"
    )

    print(
        f"\nFinal Status: "
        f"{result['status']}"
    )

    return result


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print("\n================================")
    print("      AVAILABILITY AGENT TEST")
    print("================================")

    print(
        "\nThis agent will be tested "
        "through the FastAPI flow."
    )

