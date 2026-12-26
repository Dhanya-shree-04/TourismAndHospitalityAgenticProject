import json

from agents.destination.agent import destination_agent
from agents.weather.agent import weather_agent
from agents.hotel.agent import hotel_agent
from agents.transport.agent import transport_agent
from agents.traffic_route.agent import route_traffic_agent


# =========================================================
# TRAVEL ORCHESTRATOR / COORDINATOR AGENT
# =========================================================

def coordinator_agent(
    trip_details,
    coordinator_tasks=None,
    previous_result=None
):

    # =====================================================
    # GET ACTUAL USER DATA
    # =====================================================

    from_location = trip_details.get("from_location")
    destination = trip_details.get("destination")
    travel_date = trip_details.get("travel_date")

    number_of_travelers = trip_details.get(
        "number_of_travelers"
    )

    transport_preference = trip_details.get(
        "transport_preference"
    )

    hotel_preference = trip_details.get(
        "hotel_preference"
    )

    # =====================================================
    # VALIDATE REQUIRED DATA
    # =====================================================

    errors = []

    required_fields = {
        "from_location": from_location,
        "destination": destination,
        "travel_date": travel_date,
        "number_of_travelers": number_of_travelers,
        "transport_preference": transport_preference,
        "hotel_preference": hotel_preference
    }

    for field, value in required_fields.items():

        if value in [None, ""]:

            errors.append(
                f"Missing required field: {field}"
            )

    # =====================================================
    # FINAL RESULT
    # =====================================================

    final_result = {

        "trip_details": trip_details,

        "destination": None,

        "weather": None,

        "traffic_route": None,

        "hotel": None,

        "transport": None,

        "errors": [],

        "executed_tasks": []
    }

    # =====================================================
    # STOP IF REQUIRED DATA IS MISSING
    # =====================================================

    if errors:

        final_result["errors"] = errors

        return final_result

    # =====================================================
    # DETERMINE MODE
    # =====================================================

    is_replanning = (
        isinstance(coordinator_tasks, list)
        and len(coordinator_tasks) > 0
    )

    # =====================================================
    # NORMAL FIRST-TIME TRIP
    # =====================================================

    if not is_replanning:

        tasks_to_run = [
            "destination",
            "weather",
            "traffic_route",
            "hotel",
            "transport"
        ]

    # =====================================================
    # REPLANNING
    # =====================================================

    else:

        tasks_to_run = []

        for task in coordinator_tasks:

            if not isinstance(task, dict):
                continue

            agent_name = str(
                task.get("agent", "")
            ).strip().lower()

            if not agent_name:
                continue

            # ---------------------------------------------
            # NORMALIZE AGENT NAMES
            # ---------------------------------------------

            if agent_name in [
                "destination",
                "destination_agent"
            ]:

                agent_name = "destination"

            elif agent_name in [
                "weather",
                "weather_agent"
            ]:

                agent_name = "weather"

            elif agent_name in [
                "traffic",
                "traffic_route",
                "route",
                "route_traffic",
                "traffic_route_agent"
            ]:

                agent_name = "traffic_route"

            elif agent_name in [
                "hotel",
                "hotel_agent"
            ]:

                agent_name = "hotel"

            elif agent_name in [
                "transport",
                "transport_agent"
            ]:

                agent_name = "transport"

            elif agent_name in [
                "itinerary",
                "itinerary_agent"
            ]:

                agent_name = "itinerary"

            else:

                continue

            if agent_name not in tasks_to_run:

                tasks_to_run.append(
                    agent_name
                )

    # =====================================================
    # DESTINATION AGENT
    # =====================================================

    if "destination" in tasks_to_run:

        print(
            "\nRunning Destination Agent..."
        )

        try:

            final_result["destination"] = (
                destination_agent(
                    destination
                )
            )

            final_result["executed_tasks"].append(
                "destination"
            )

            print(
                "Destination Agent completed ✅"
            )

        except Exception as e:

            error = (
                f"Destination Agent error: {str(e)}"
            )

            final_result["errors"].append(
                error
            )

            print(error)

    # =====================================================
    # WEATHER AGENT
    # =====================================================

    if "weather" in tasks_to_run:

        print(
            "\nRunning Weather Agent..."
        )

        try:

            final_result["weather"] = (
                weather_agent(
                    destination
                )
            )

            final_result["executed_tasks"].append(
                "weather"
            )

            print(
                "Weather Agent completed ✅"
            )

        except Exception as e:

            error = (
                f"Weather Agent error: {str(e)}"
            )

            final_result["errors"].append(
                error
            )

            print(error)

    # =====================================================
    # ROUTE & TRAFFIC AGENT
    # =====================================================

    if "traffic_route" in tasks_to_run:

        print(
            "\nRunning Route & Traffic Agent..."
        )

        try:

            final_result["traffic_route"] = (
                route_traffic_agent(
                    from_location,
                    destination
                )
            )

            final_result["executed_tasks"].append(
                "traffic_route"
            )

            print(
                "Route & Traffic Agent completed ✅"
            )

        except Exception as e:

            error = (
                "Route & Traffic Agent error: "
                f"{str(e)}"
            )

            final_result["errors"].append(
                error
            )

            print(error)

    # =====================================================
    # HOTEL AGENT
    # =====================================================

    if "hotel" in tasks_to_run:

        print(
            "\nRunning Hotel Agent..."
        )

        try:

            final_result["hotel"] = (
                hotel_agent(
                    destination,
                    hotel_preference
                )
            )

            # =================================================
            # DEBUG HOTEL DATA
            # =================================================

            print(
                "\n===== COORDINATOR HOTEL DATA ====="
            )

            print(
                json.dumps(
                    final_result["hotel"],
                    indent=4,
                    ensure_ascii=False
                )
            )

            final_result["executed_tasks"].append(
                "hotel"
            )

            print(
                "Hotel Agent completed ✅"
            )

        except Exception as e:

            error = (
                f"Hotel Agent error: {str(e)}"
            )

            final_result["errors"].append(
                error
            )

            print(error)

    # =====================================================
    # TRANSPORT AGENT
    # =====================================================

    if "transport" in tasks_to_run:

        print(
            "\nRunning Transport Agent..."
        )

        try:

            final_result["transport"] = (
                transport_agent(
                    start=from_location,
                    destination=destination,
                    travel_date=travel_date,
                    transport_preference=transport_preference,
                    number_of_travelers=number_of_travelers
                )
            )

            final_result["executed_tasks"].append(
                "transport"
            )

            print(
                "Transport Agent completed ✅"
            )

        except Exception as e:

            error = (
                f"Transport Agent error: {str(e)}"
            )

            final_result["errors"].append(
                error
            )

            print(error)

    # =====================================================
    # REPLANNING INFORMATION
    # =====================================================

    if is_replanning:

        final_result["replanning"] = {

            "mode": True,

            "requested_tasks": coordinator_tasks,

            "executed_tasks":
                final_result["executed_tasks"]
        }

    else:

        final_result["replanning"] = {

            "mode": False,

            "requested_tasks": [],

            "executed_tasks":
                final_result["executed_tasks"]
        }

    # =====================================================
    # FINAL STATUS
    # =====================================================

    if not final_result["errors"]:

        if is_replanning:

            print(
                "\nRequested specialist agents "
                "completed successfully. ✅"
            )

        else:

            print(
                "\nAll specialist agents "
                "completed successfully. ✅"
            )

    else:

        print(
            "\nSome specialist agents "
            "reported errors."
        )

    return final_result