import json

from .tools import (
    search_transport,
    get_all_transport_options
)

from .prompts import TRANSPORT_AGENT_PROMPT


SUPPORTED_TRANSPORT_TYPES = [
    "Bus",
    "Train",
    "Flight",
    "Car",
    "Bike"
]


def transport_agent(
    start,
    destination,
    travel_date,
    transport_preference=None,
    number_of_travelers=1
):
    """
    Transport Agent.

    This agent only searches and returns transport options.

    It does NOT:
    - make payments
    - book tickets
    - generate booking IDs
    - generate QR codes
    - confirm bookings
    """

    if not start or not start.strip():
        return {
            "error": "Starting location cannot be empty."
        }

    if not destination or not destination.strip():
        return {
            "error": "Destination cannot be empty."
        }

    if not travel_date or not travel_date.strip():
        return {
            "error": "Travel date cannot be empty."
        }

    start = start.strip()
    destination = destination.strip()
    travel_date = travel_date.strip()

    # Make sure traveler count is valid
    try:
        number_of_travelers = int(number_of_travelers)
    except (ValueError, TypeError):
        number_of_travelers = 1

    if number_of_travelers <= 0:
        number_of_travelers = 1

    # Normalize transport preference
    if transport_preference:
        transport_preference = transport_preference.strip().title()

    # If a valid preference is provided,
    # search only that transport type.
    if transport_preference in SUPPORTED_TRANSPORT_TYPES:

        options = search_transport(
            transport_preference,
            start,
            destination,
            travel_date
        )

    else:

        # If no preference is provided,
        # return all transport options.
        options = get_all_transport_options(
            start,
            destination,
            travel_date
        )

    # Check seat availability for the number of travelers
    for option in options:

        seats = option.get("seats", 0)

        option["sufficient_seats"] = (
            seats >= number_of_travelers
        )

    return {
        "start": start,
        "destination": destination,
        "travel_date": travel_date,
        "number_of_travelers": number_of_travelers,
        "transport_preference": transport_preference,
        "options": options
    }


def print_transport_results(result):

    if "error" in result:

        print("\nERROR:")
        print(result["error"])
        return

    print("\n========================================")
    print("       TRANSPORT OPTIONS")
    print("========================================")

    print(f"\nFrom: {result['start']}")
    print(f"To: {result['destination']}")
    print(f"Date: {result['travel_date']}")
    print(f"Travelers: {result['number_of_travelers']}")

    if result["transport_preference"]:
        print(
            f"Preferred Transport: "
            f"{result['transport_preference']}"
        )

    options = result["options"]

    if not options:

        print("\nNo transport options found.")
        return

    for index, option in enumerate(options, start=1):

        print(f"\n--------------- Option {index} ---------------")

        print(
            f"Transport: "
            f"{option['transport_type']}"
        )

        print(
            f"Service: "
            f"{option['name']}"
        )

        print(
            f"From: "
            f"{option['from']}"
        )

        print(
            f"To: "
            f"{option['to']}"
        )

        print(
            f"Date: "
            f"{option['travel_date']}"
        )

        print(
            f"Departure: "
            f"{option['departure']}"
        )

        print(
            f"Arrival: "
            f"{option['arrival']}"
        )

        print(
            f"Duration: "
            f"{option['duration']}"
        )

        print(
            f"Price: "
            f"₹{option['price']}"
        )

        print(
            f"Available Seats: "
            f"{option['seats']}"
        )

        if option["sufficient_seats"]:

            print(
                "Seat Requirement: "
                "Available for all travelers ✅"
            )

        else:

            print(
                "Seat Requirement: "
                "Not enough seats ❌"
            )


if __name__ == "__main__":

    print("\n========================================")
    print("         TRANSPORT AGENT TEST")
    print("========================================")

    start = input(
        "\nEnter starting place: "
    ).strip()

    destination = input(
        "Enter destination: "
    ).strip()

    travel_date = input(
        "Enter travel date: "
    ).strip()

    number_of_travelers = input(
        "Enter number of travelers: "
    ).strip()

    transport_preference = input(
        "Enter transport preference "
        "(Bus/Train/Flight/Car/Bike or blank for all): "
    ).strip()

    result = transport_agent(
        start=start,
        destination=destination,
        travel_date=travel_date,
        transport_preference=transport_preference,
        number_of_travelers=number_of_travelers
    )

    print_transport_results(result)

    print("\n========================================")
    print("      TRANSPORT AGENT TEST COMPLETE")
    print("========================================")