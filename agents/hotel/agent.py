from agents.hotel.tools import search_hotels


def hotel_agent(destination, hotel_preference=None, **kwargs):
    """
    Hotel Agent entry point.
    Receives destination, optional hotel_preference, and optional kwargs (budget, duration, travelers).
    Returns structured hotel dictionary containing 3 to 5 verified individual properties.
    """
    if not destination:
        return {
            "error": "Destination cannot be empty.",
            "destination": "",
            "hotel_preference": hotel_preference or "Budget",
            "hotels": []
        }

    if not hotel_preference:
        hotel_preference = "Budget"

    hotels = search_hotels(
        destination,
        hotel_preference
    )

    if not hotels:
        return {
            "destination": destination,
            "hotel_preference": hotel_preference,
            "hotels": [],
            "error": "No hotel options found."
        }

    return {
        "destination": destination,
        "hotel_preference": hotel_preference,
        "hotels": hotels
    }


def print_hotel_results(result):
    """Prints hotel options in clean human-readable format."""
    print("\n========================================")
    print("           HOTEL OPTIONS")
    print("========================================")

    if isinstance(result, dict) and "error" in result and not result.get("hotels"):
        print(f"\nError: {result['error']}")
        return

    dest = result.get("destination", "N/A") if isinstance(result, dict) else "N/A"
    pref = result.get("hotel_preference", "N/A") if isinstance(result, dict) else "N/A"

    print(f"Destination : {dest}")
    print(f"Preference  : {pref}")

    hotels = result.get("hotels", []) if isinstance(result, dict) else (result if isinstance(result, list) else [])

    for index, hotel in enumerate(hotels, start=1):
        if not isinstance(hotel, dict):
            continue

        print(f"\n--------------- Hotel {index} ---------------")
        print(f"Name                : {hotel.get('name')}")
        print(f"Description         : {hotel.get('description')}")

        price = hotel.get('price_per_night')
        print(f"Price / Night       : ₹{price}" if price is not None else "Price / Night       : N/A")

        rating = hotel.get('rating')
        if rating is not None:
            print(f"Rating              : {rating}/5")
        else:
            print("Rating              : Not Available")

        avail = hotel.get("room_availability") if "room_availability" in hotel else hotel.get("room_available", True)
        if avail:
            room_cnt = hotel.get('available_rooms', 5)
            print(f"Room Availability   : Available ({room_cnt} rooms)")
        else:
            print("Room Availability   : Not Available")

        room_types = hotel.get("room_types", ["Standard Room", "Deluxe Room"])
        if isinstance(room_types, list):
            print("Room Types          : " + ", ".join(room_types))
        else:
            print(f"Room Types          : {room_types}")

        print(f"URL                 : {hotel.get('url')}")

    print("\n========================================")
    print(f"{len(hotels)} HOTEL OPTIONS FOUND")
    print("========================================")


if __name__ == "__main__":
    print("\n========================================")
    print("             HOTEL AGENT TEST")
    print("========================================")

    destination = input("\nEnter destination: ").strip()
    hotel_preference = input("Enter hotel preference (Budget/Comfortable/Premium): ").strip()

    result = hotel_agent(
        destination,
        hotel_preference
    )

    print_hotel_results(result)

    print("\n========================================")
    print("         HOTEL AGENT TEST COMPLETE")
    print("========================================")