from agents.coordinator.agent import coordinator_agent

planner_result = {
    "destination": "Ooty",
    "duration": 3,
    "number_of_travelers": 5,
    "budget": "15000 rupees",
    "transport_preference": "bus",
    "hotel_preference": "comfortable",
    "trip_type": "friends",
    "interests": ["nature", "sightseeing"],
    "constraints": [],
    "missing_information": [],
    "required_tasks": [
        "find places",
        "find transport",
        "find hotel"
    ]
}

result = coordinator_agent(planner_result)

print("\n===== COORDINATOR AGENT OUTPUT =====")
print(result)