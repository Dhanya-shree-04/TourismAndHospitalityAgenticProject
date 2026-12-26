from agents.replanner.agent import replanner_agent


current_plan = {
    "plan_name": "Budget Plan",
    "hotel": "Hotel Lakeview",
    "transport": "TNSTC Express Bus",
    "estimated_budget": "₹8,100",
    "itinerary": [
        {
            "day": 1,
            "activities": [
                "Ooty Lake",
                "Botanical Garden",
                "Doddabetta Peak",
                "Tea Factory"
            ]
        },
        {
            "day": 2,
            "activities": [
                "Coonoor",
                "Tea Garden"
            ]
        },
        {
            "day": 3,
            "activities": [
                "Rose Garden",
                "Shopping"
            ]
        }
    ]
}


trip_details = {
    "from_location": "Coimbatore",
    "destination": "Ooty",
    "number_of_travelers": 6,
    "duration": 3,
    "budget": "15000",
    "transport_preference": "bus",
    "hotel_preference": "comfortable"
}


user_feedback = (
    "Hotel is okay, places are okay. "
    "I don't like the transport. "
    "I want train instead of bus. "
    "Also Day 1 has too many places, "
    "so keep only 2 places on Day 1. "
    "Don't change the other days."
)


result = replanner_agent(
    current_plan=current_plan,
    user_feedback=user_feedback,
    trip_details=trip_details
)


print("\n================================")
print("       FINAL REPLANNER RESULT")
print("================================")

print(result)