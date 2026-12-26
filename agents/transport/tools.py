import random


def search_transport(
    transport_type,
    start,
    destination,
    travel_date
):
    """
    Search transport options.

    Currently uses demo/mock transport data
    for project development and testing.
    """

    demo_data = {

        "Bus": [
            {
                "name": "TNSTC Express",
                "departure": "08:00 AM",
                "arrival": "02:30 PM",
                "price": 450,
                "seats": 23,
                "duration": "6 hours 30 minutes"
            },
            {
                "name": "SETC Super Deluxe",
                "departure": "09:30 AM",
                "arrival": "04:00 PM",
                "price": 520,
                "seats": 17,
                "duration": "6 hours 30 minutes"
            },
            {
                "name": "Tourist Express",
                "departure": "11:00 AM",
                "arrival": "05:30 PM",
                "price": 600,
                "seats": 12,
                "duration": "6 hours 30 minutes"
            }
        ],

        "Train": [
            {
                "name": "Intercity Express",
                "departure": "06:00 AM",
                "arrival": "01:00 PM",
                "price": 650,
                "seats": 45,
                "duration": "7 hours"
            },
            {
                "name": "Superfast Express",
                "departure": "08:30 AM",
                "arrival": "03:00 PM",
                "price": 780,
                "seats": 31,
                "duration": "6 hours 30 minutes"
            },
            {
                "name": "Chennai Express",
                "departure": "10:00 PM",
                "arrival": "05:30 AM",
                "price": 900,
                "seats": 18,
                "duration": "7 hours 30 minutes"
            }
        ],

        "Flight": [
            {
                "name": "Demo Airways 101",
                "departure": "07:00 AM",
                "arrival": "08:15 AM",
                "price": 3200,
                "seats": 15,
                "duration": "1 hour 15 minutes"
            },
            {
                "name": "Demo Airways 205",
                "departure": "11:30 AM",
                "arrival": "12:45 PM",
                "price": 3800,
                "seats": 9,
                "duration": "1 hour 15 minutes"
            },
            {
                "name": "Demo Airways 309",
                "departure": "06:00 PM",
                "arrival": "07:15 PM",
                "price": 4100,
                "seats": 6,
                "duration": "1 hour 15 minutes"
            }
        ],

        "Car": [
            {
                "name": "Rental Car",
                "departure": "Available anytime",
                "arrival": "Based on route",
                "price": 2500,
                "seats": 4,
                "duration": "Based on route"
            }
        ],

        "Bike": [
            {
                "name": "Rental Bike",
                "departure": "Available anytime",
                "arrival": "Based on route",
                "price": 800,
                "seats": 1,
                "duration": "Based on route"
            }
        ]
    }

    options = demo_data.get(transport_type, [])

    transport_options = []

    for option in options:

        transport_options.append({
            "transport_type": transport_type,
            "name": option["name"],
            "from": start,
            "to": destination,
            "travel_date": travel_date,
            "departure": option["departure"],
            "arrival": option["arrival"],
            "price": option["price"],
            "seats": option["seats"],
            "duration": option["duration"]
        })

    return transport_options


def get_all_transport_options(
    start,
    destination,
    travel_date
):
    """
    Get options for all supported transport types.

    Used when the user has not selected a specific
    transport preference.
    """

    transport_types = [
        "Bus",
        "Train",
        "Flight",
        "Car",
        "Bike"
    ]

    all_options = []

    for transport_type in transport_types:

        options = search_transport(
            transport_type,
            start,
            destination,
            travel_date
        )

        all_options.extend(options)

    return all_options