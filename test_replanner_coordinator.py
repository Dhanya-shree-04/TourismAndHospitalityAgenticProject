from agents.replanner.agent import replanner_agent
from agents.coordinator.agent import coordinator_agent


trip_details = {
    "from_location": "Chennai",
    "destination": "Ooty",
    "travel_date": "20 sep 2026",
    "duration": 5,
    "number_of_travelers": 5,
    "budget": "20000",
    "preferences": "vibe",
    "transport_preference": "bus",
    "hotel_preference": "budget",
    "trip_type": "friends",
    "special_requirements": "none"
}


current_plan = {
    "plan_name": "Budget Plan",
    "hotel": "Hotel Lakeview",
    "transport": "TNSTC Express bus",
    "estimated_budget": "₹11,250",
    "itinerary": [
        "Day 1: Visit Ooty Lake and enjoy a Boat ride.",
        "Day 2: Trek to Doddabetta Peak.",
        "Day 3: Explore the Botanical Garden.",
        "Day 4: Ride the Toy Train to Coonoor.",
        "Day 5: Shopping."
    ]
}


user_feedback = "switch bus to train"


# =========================================================
# REPLANNER
# =========================================================

print("\n================================")
print("          REPLANNER")
print("================================")

replanner_result = replanner_agent(
    current_plan=current_plan,
    user_feedback=user_feedback,
    trip_details=trip_details
)

print("\nReplanner Result:")
print(replanner_result)


# =========================================================
# GET UPDATED REQUIREMENTS
# =========================================================

updated_requirements = replanner_result.get(
    "updated_requirements",
    {}
)

if updated_requirements:

    trip_details.update(
        updated_requirements
    )


# =========================================================
# GET COORDINATOR TASKS
# =========================================================

coordinator_tasks = replanner_result.get(
    "coordinator_tasks",
    []
)

print("\n================================")
print("       COORDINATOR")
print("================================")

print("\nCoordinator Tasks:")
print(coordinator_tasks)


# =========================================================
# RUN ONLY REQUESTED AGENTS
# =========================================================

coordinator_result = coordinator_agent(
    trip_details,
    coordinator_tasks=coordinator_tasks
)


# =========================================================
# FINAL RESULT
# =========================================================

print("\n================================")
print("    COORDINATOR RESULT")
print("================================")

print(coordinator_result)