
# =========================================================
# PRICE / BOOKING AGENT
# =========================================================


def booking_agent(
    selected_plan,
    availability_result
):
    """
    Handles price calculation and booking preparation
    after availability has been confirmed.

    This is currently a DEMO booking flow.
    No real payment or external booking is performed.

    Final price is calculated using:
    - Actually selected hotel
    - Selected room
    - Required rooms
    - Actual trip duration
    - Actually selected transport
    - Required seats

    estimated_budget from the original plan is NOT used
    for the final booking price.
    """

    # =====================================================
    # BASIC VALIDATION
    # =====================================================

    if not isinstance(selected_plan, dict):

        return {
            "status": "error",
            "message": "Invalid selected plan.",
            "booking": None
        }

    if not isinstance(availability_result, dict):

        return {
            "status": "error",
            "message": "Invalid availability result.",
            "booking": None
        }

    # =====================================================
    # CHECK AVAILABILITY
    # =====================================================

    if availability_result.get(
        "status"
    ) != "available":

        return {
            "status": "error",
            "message": (
                "Booking cannot continue because "
                "availability was not confirmed."
            ),
            "booking": None
        }

    # =====================================================
    # PLAN DETAILS
    # =====================================================

    plan_name = selected_plan.get(
        "plan_name",
        "Selected Plan"
    )

    # =====================================================
    # TRIP DETAILS
    # =====================================================

    trip_data = availability_result.get(
        "trip",
        {}
    )

    if not isinstance(trip_data, dict):
        trip_data = {}

    # -----------------------------------------------------
    # DURATION
    # -----------------------------------------------------

    duration = trip_data.get(
        "duration",
        selected_plan.get(
            "duration",
            1
        )
    )

    # If duration is still missing, try selected plan
    # trip details if present.
    if not duration:

        plan_trip_details = selected_plan.get(
            "trip_details",
            {}
        )

        if isinstance(
            plan_trip_details,
            dict
        ):

            duration = plan_trip_details.get(
                "duration",
                1
            )

    try:
        duration = int(
            duration
        )
    except (ValueError, TypeError):
        duration = 1

    if duration <= 0:
        duration = 1

    # =====================================================
    # HOTEL DETAILS
    # =====================================================

    hotel_data = availability_result.get(
        "hotel",
        {}
    )

    if not isinstance(hotel_data, dict):
        hotel_data = {}

    hotel_name = hotel_data.get(
        "name",
        ""
    )

    if not hotel_name:

        hotel_name = selected_plan.get(
            "hotel",
            "Selected Hotel"
        )

    # -----------------------------------------------------
    # HOTEL PRICE
    # -----------------------------------------------------

    hotel_price = hotel_data.get(
        "price_per_night",
        0
    )

    # If availability result does not contain price,
    # try selected plan hotel data.
    if not hotel_price:

        selected_hotel = selected_plan.get(
            "selected_hotel",
            {}
        )

        if isinstance(
            selected_hotel,
            dict
        ):

            hotel_price = selected_hotel.get(
                "price_per_night",
                0
            )

    # =====================================================
    # ROOM DETAILS
    # =====================================================

    room_data = availability_result.get(
        "room",
        {}
    )

    if not isinstance(room_data, dict):
        room_data = {}

    required_rooms = room_data.get(
        "required_rooms",
        0
    )

    selected_room = room_data.get(
        "name",
        ""
    )

    if not selected_room:

        selected_room = selected_plan.get(
            "selected_room",
            ""
        )

    if not selected_room:

        selected_room = selected_plan.get(
            "room",
            ""
        )

    # =====================================================
    # TRANSPORT DETAILS
    # =====================================================

    transport_data = availability_result.get(
        "transport",
        {}
    )

    if not isinstance(
        transport_data,
        dict
    ):
        transport_data = {}

    transport_name = transport_data.get(
        "name",
        "Selected Transport"
    )

    transport_price = transport_data.get(
        "price",
        0
    )

    # =====================================================
    # SEAT DETAILS
    # =====================================================

    seat_data = availability_result.get(
        "seats",
        {}
    )

    if not isinstance(
        seat_data,
        dict
    ):
        seat_data = {}

    required_seats = seat_data.get(
        "required_seats",
        0
    )

    # =====================================================
    # SAFE NUMBER CONVERSION
    # =====================================================

    try:
        hotel_price = float(
            hotel_price
        )
    except (ValueError, TypeError):
        hotel_price = 0

    try:
        transport_price = float(
            transport_price
        )
    except (ValueError, TypeError):
        transport_price = 0

    try:
        required_rooms = int(
            required_rooms
        )
    except (ValueError, TypeError):
        required_rooms = 0

    try:
        required_seats = int(
            required_seats
        )
    except (ValueError, TypeError):
        required_seats = 0

    # =====================================================
    # CALCULATE HOTEL COST
    # =====================================================

    hotel_total = (
        hotel_price
        * duration
        * required_rooms
    )

    # =====================================================
    # CALCULATE TRANSPORT COST
    # =====================================================

    transport_total = (
        transport_price
        * required_seats
    )

    # =====================================================
    # FINAL TOTAL
    # =====================================================

    calculated_total = (
        hotel_total
        + transport_total
    )

    total_price = (
        f"₹{calculated_total:,.0f}"
    )

    # =====================================================
    # CREATE BOOKING
    # =====================================================

    booking = {

        "plan_name": plan_name,

        "hotel": {
            "name": hotel_name,
            "price_per_night": hotel_price,
            "rooms": required_rooms,
            "duration": duration,
            "total": f"₹{hotel_total:,.0f}"
        },

        "room": {
            "name": selected_room
        },

        "transport": {
            "name": transport_name,
            "seats": required_seats,
            "price_per_person": transport_price,
            "total": f"₹{transport_total:,.0f}"
        },

        "total_price": total_price,

        "payment_status": "PENDING",

        "booking_status": "READY_FOR_PAYMENT"
    }

    # =====================================================
    # FINAL RESULT
    # =====================================================

    result = {

        "status": "booking_ready",

        "message": (
            "Availability confirmed. "
            "Booking is ready for payment."
        ),

        "booking": booking
    }

    # =====================================================
    # DISPLAY
    # =====================================================

    print("\n================================")
    print("       PRICE / BOOKING AGENT")
    print("================================")

    print(
        f"\nPlan: {plan_name}"
    )

    print(
        f"Hotel: {hotel_name}"
    )

    print(
        f"Hotel Price: "
        f"₹{hotel_price:,.0f}/night"
    )

    print(
        f"Rooms: {required_rooms}"
    )

    print(
        f"Duration: {duration} days"
    )

    print(
        f"Hotel Total: "
        f"₹{hotel_total:,.0f}"
    )

    print(
        f"\nRoom: {selected_room}"
    )

    print(
        f"\nTransport: {transport_name}"
    )

    print(
        f"Transport Price: "
        f"₹{transport_price:,.0f}/person"
    )

    print(
        f"Seats: {required_seats}"
    )

    print(
        f"Transport Total: "
        f"₹{transport_total:,.0f}"
    )

    print(
        f"\nTOTAL PRICE: {total_price}"
    )

    print(
        "\nPayment Status: PENDING"
    )

    print(
        "Booking Status: READY_FOR_PAYMENT"
    )

    print(
        "\nBooking preparation completed. ✅"
    )

    return result


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print("\n================================")
    print("      PRICE / BOOKING AGENT")
    print("================================")

    print(
        "\nThis agent will be tested "
        "through the FastAPI flow."
    )



