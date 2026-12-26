
import json

from agents.chatbot.agent import (
    chatbot_agent,
    generate_travel_plans
)

from agents.coordinator.agent import coordinator_agent

from agents.plan_validation.agent import (
    plan_validation_agent,
    print_validation_results
)


# =========================================================
# USER PROMPT
# =========================================================

user_prompt = """
I want to travel from Coimbatore to Ooty on 20 September 2026
for 3 days with 5 friends.

Our total budget is ₹15,000.

We prefer bus transport and comfortable hotels.

This is a friends trip.
"""


print("\n================================")
print("          CHATBOT AGENT")
print("================================")

print("\nUser Prompt:")
print(user_prompt)


# =========================================================
# STEP 1: CHATBOT COLLECTS TRIP DETAILS
# =========================================================

trip_data = {}

chatbot_result = chatbot_agent(
    user_prompt,
    trip_data
)

trip_data = chatbot_result["trip_data"]


print("\n===== CHATBOT OUTPUT =====")

print(
    json.dumps(
        chatbot_result,
        indent=4,
        ensure_ascii=False
    )
)


# =========================================================
# STEP 2: COMPLETE TEST VALUES
# =========================================================
# These are only for this fixed test.
# The actual chatbot can ask the user for them.

if not trip_data.get("preferences"):
    trip_data["preferences"] = "friends trip"

if not trip_data.get("special_requirements"):
    trip_data["special_requirements"] = "None"


print("\n================================")
print("       FINAL TRIP DETAILS")
print("================================")

print(
    json.dumps(
        trip_data,
        indent=4,
        ensure_ascii=False
    )
)


# =========================================================
# STEP 3: COORDINATOR / TRAVEL ORCHESTRATOR
# =========================================================

print("\n================================")
print("     TRAVEL ORCHESTRATOR AGENT")
print("================================")

print("\nSending trip details to Coordinator...")


# IMPORTANT:
# Coordinator receives trip_data.
# NOT planner_result.

coordinator_result = coordinator_agent(
    trip_data
)
print("\n===== DESTINATION DATA CHECK =====")
destination_data = coordinator_result.get("destination", {})

print("\n===== DESTINATION DATA CHECK =====")
print("TOURIST ATTRACTIONS:")
print(destination_data.get("tourist_attractions"))

print("\nACTIVITIES:")
print(destination_data.get("activities"))

print("\nOPENING HOURS:")
print(destination_data.get("opening_hours"))

print("\nLOCAL RECOMMENDATIONS:")
print(destination_data.get("local_recommendations"))

print(
    json.dumps(
        coordinator_result.get("destination"),
        indent=4,
        ensure_ascii=False
    )
)


print("\n===== COORDINATOR OUTPUT =====")

print(
    json.dumps(
        coordinator_result,
        indent=4,
        ensure_ascii=False
    )
)


# =========================================================
# STEP 4: CHECK COORDINATOR ERRORS
# =========================================================

errors = coordinator_result.get(
    "errors",
    []
)


if errors:

    print("\n================================")
    print("      SPECIALIST AGENT ERRORS")
    print("================================")

    for error in errors:
        print(f"❌ {error}")

    print(
        "\nPlanner will not run because "
        "specialist agents reported errors."
    )

    exit()


print(
    "\n✅ All specialist agents completed successfully."
)


# =========================================================
# STEP 5: PLANNER / PLAN GENERATOR
# =========================================================

print("\n================================")
print("          PLANNER AGENT")
print("================================")

print("\nSending specialist results to Planner...")


planner_result = generate_travel_plans(
    trip_data,
    coordinator_result
)


print("\n===== PLANNER OUTPUT =====")

print(
    json.dumps(
        planner_result,
        indent=4,
        ensure_ascii=False
    )
)


# =========================================================
# STEP 6: CHECK 3 PLANS
# =========================================================

plans = planner_result.get(
    "plans",
    []
)


if len(plans) != 3:

    print("\n================================")
    print("          FINAL STATUS")
    print("================================")

    print(
        "\n❌ Planner did not generate exactly 3 plans."
    )

    print(
        f"Number of plans received: {len(plans)}"
    )

    exit()


print(
    "\n✅ Planner successfully generated 3 plans."
)


# =========================================================
# STEP 7: PLAN VALIDATION AGENT
# =========================================================

print("\n================================")
print("      PLAN VALIDATION AGENT")
print("================================")

print("\nValidating all 3 travel plans...")


validation_result = plan_validation_agent(
    planner_result,
    trip_data,
    coordinator_result
)


print_validation_results(
    validation_result
)


# =========================================================
# STEP 8: FINAL STATUS
# =========================================================

print("\n================================")
print("          FINAL STATUS")
print("================================")


print("\nPlans generated:")

for index, plan in enumerate(
    plans,
    start=1
):

    print(
        f"\n{index}. "
        f"{plan.get('plan_name')}"
    )

    print(
        f"Description: "
        f"{plan.get('description')}"
    )

    print(
        f"Transport: "
        f"{plan.get('transport')}"
    )

    print(
        f"Hotel: "
        f"{plan.get('hotel')}"
    )

    print(
        f"Estimated Budget: "
        f"{plan.get('estimated_budget')}"
    )


print("\n================================")
print("       TEST COMPLETED")
print("================================")

