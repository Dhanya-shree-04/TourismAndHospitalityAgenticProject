import json
from agents.planner.agent import planner_agent


def main():

    print("\n========================================")
    print("          PLANNER AGENT TEST")
    print("========================================")

    user_prompt = """
I want to travel from Chennai to Ooty on 20 September 2026.
I want to stay for 4 days.
We are 3 people.
Our total budget is 20000.
Our travel preferences are peaceful and comfortable.
I prefer bus transport.
I prefer a budget hotel.
This is a friends trip.
There are no special requirements.
"""

    print("\nUser Trip Request:")
    print(user_prompt)

    print("\nGenerating travel plans...\n")

    result = planner_agent(user_prompt)

    print("========================================")
    print("             PLANNER OUTPUT")
    print("========================================")

    print(json.dumps(result, indent=4, ensure_ascii=False))

    print("\n========================================")
    print("              TEST CHECK")
    print("========================================")

    if "trip_details" not in result:
        print("❌ trip_details missing")
        return

    if "plans" not in result:
        print("❌ plans missing")
        return

    plans = result["plans"]

    if len(plans) != 3:
        print(f"❌ Expected 3 plans, but got {len(plans)}")
        return

    expected_names = [
        "Comfort Plan",
        "Premium Plan",
        "Budget Plan"
    ]

    actual_names = [
        plan.get("plan_name")
        for plan in plans
    ]

    if actual_names != expected_names:
        print("❌ Plan names/order are incorrect")
        print("Expected:", expected_names)
        print("Got:", actual_names)
        return

    print("✅ Exactly 3 plans generated")
    print("✅ Comfort Plan present")
    print("✅ Premium Plan present")
    print("✅ Budget Plan present")

    trip_details = result["trip_details"]

    print("\nChecking chatbot fields...")

    required_fields = [
        "from_location",
        "destination",
        "travel_date",
        "duration",
        "number_of_travelers",
        "budget",
        "preferences",
        "transport_preference",
        "hotel_preference",
        "trip_type",
        "special_requirements"
    ]

    for field in required_fields:
        if field in trip_details:
            print(f"✅ {field}")
        else:
            print(f"❌ {field} missing")

    print("\n========================================")
    print("        PLANNER TEST COMPLETED")
    print("========================================")


if __name__ == "__main__":
    main()