from agents.hotel.agent import hotel_agent
from agents.hotel.booking import create_hotel_booking


print("===== HOTEL AGENT =====")

destination = input("Enter destination: ")

hotel_preference = input(
    "Enter hotel preference (budget/comfortable/premium): "
)

# Search hotels
hotels = hotel_agent(
    destination,
    hotel_preference
)

print("\n===== HOTEL OPTIONS =====")

for index, hotel in enumerate(hotels, start=1):

    print(f"\n{index}. {hotel['name']}")
    print(f"Description: {hotel['description']}")
    print(f"URL: {hotel['url']}")


# Select hotel
print("\n===== SELECT HOTEL =====")

while True:

    try:
        choice = int(input("Select a hotel (1-3): "))

        if 1 <= choice <= len(hotels):
            break

        print("Please select a valid number.")

    except ValueError:
        print("Please enter a number.")


selected_hotel = hotels[choice - 1]


print("\n===== SELECTED HOTEL =====")

print(f"Hotel: {selected_hotel['name']}")
print(f"Description: {selected_hotel['description']}")
print(f"URL: {selected_hotel['url']}")


# Confirmation
confirm = input("\nConfirm hotel booking? (yes/no): ").lower()


if confirm == "yes":

    booking = create_hotel_booking(
        selected_hotel,
        destination,
        hotel_preference
    )

    print("\n===== HOTEL BOOKING CONFIRMED =====")

    print(f"Booking ID : {booking['booking_id']}")
    print(f"Hotel      : {booking['hotel']}")
    print(f"Destination: {booking['destination']}")
    print(f"Type       : {booking['hotel_type']}")
    print(f"Status     : {booking['status']}")
    print(f"QR Code    : {booking['qr_path']}")

else:

    print("\n❌ Hotel booking cancelled.")