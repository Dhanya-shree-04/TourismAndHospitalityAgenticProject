# =========================================================
# CONFIRMATION AGENT
# =========================================================

import uuid


def confirmation_agent(
    selected_plan,
    booking_result
):
    """
    Generates the final booking confirmation
    after booking preparation is completed.

    This is a DEMO/MOCK confirmation flow.
    No real payment or real booking occurred.
    """

    if not isinstance(selected_plan, dict):
        return {
            "status": "error",
            "message": "Invalid selected plan.",
            "confirmation": None
        }

    if not isinstance(booking_result, dict):
        return {
            "status": "error",
            "message": "Invalid booking result.",
            "confirmation": None
        }

    valid_statuses = [
        "booking_ready",
        "ready_for_payment",
        "booking_prepared",
        "confirmed"
    ]

    if booking_result.get("status") not in valid_statuses:
        return {
            "status": "error",
            "message": (
                "Confirmation cannot be generated "
                "because booking preparation is not ready."
            ),
            "confirmation": None
        }

    booking = booking_result.get(
        "booking",
        {}
    )

    if not isinstance(booking, dict) or not booking:
        booking = booking_result

    booking_id = (
        "TRV-"
        + uuid.uuid4().hex[:8].upper()
    )

    plan_name = booking.get(
        "plan_name",
        selected_plan.get(
            "plan_name",
            "Selected Plan"
        )
    )

    hotel = booking.get(
        "hotel",
        {}
    )

    transport = booking.get(
        "transport",
        {}
    )

    total_price = booking.get(
        "total_price",
        "₹0"
    )

    hotel_name = hotel.get(
        "name",
        selected_plan.get("hotel", "N/A")
    )

    rooms_count = hotel.get(
        "rooms",
        1
    )

    transport_name = transport.get(
        "name",
        selected_plan.get("transport", "N/A")
    )

    seats_count = transport.get(
        "seats",
        1
    )

    confirmation = {
        "booking_id": booking_id,
        "booking_status": "CONFIRMED",
        "payment_status": "PENDING (Demo)",
        "plan_name": plan_name,

        "hotel_confirmation": {
            "hotel_name": hotel_name,
            "rooms": rooms_count,
            "status": "CONFIRMED (Demo)"
        },

        "transport_ticket": {
            "transport_name": transport_name,
            "seats": seats_count,
            "status": "CONFIRMED (Demo)"
        },

        "total_price": total_price,

        "travel_summary": {
            "booking_id": booking_id,
            "plan": plan_name,
            "hotel": hotel_name,
            "rooms": rooms_count,
            "transport": transport_name,
            "seats": seats_count,
            "total_price": total_price
        }
    }

    result = {
        "status": "confirmed",
        "message": "Booking confirmation generated successfully.",
        "confirmation": confirmation
    }

    print("\n================================")
    print("       CONFIRMATION AGENT")
    print("================================")

    print(f"\nBooking ID    : {booking_id}")
    print(f"Plan          : {plan_name}")
    print(f"Hotel         : {hotel_name} ({rooms_count} rooms)")
    print(f"Transport     : {transport_name} ({seats_count} seats)")
    print(f"Total Price   : {total_price}")
    print(f"Payment Status: PENDING (Demo)")
    print(f"Booking Status: CONFIRMED (Demo)")

    print("\nConfirmation generated successfully. ✅")

    return result


if __name__ == "__main__":

    print("\n================================")
    print("     CONFIRMATION AGENT TEST")
    print("================================")

    test_plan = {"plan_name": "Budget Plan", "hotel": "Test Hotel", "transport": "Test Bus"}
    test_booking = {
        "status": "booking_ready",
        "booking": {
            "plan_name": "Budget Plan",
            "hotel": {"name": "Test Hotel", "rooms": 2},
            "transport": {"name": "Test Bus", "seats": 4},
            "total_price": "₹15,000"
        }
    }

    confirmation_agent(test_plan, test_booking)