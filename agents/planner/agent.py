import os
import json

from dotenv import load_dotenv
from groq import Groq

from .prompt import PLANNER_PROMPT


# =========================================================
# LOAD ENVIRONMENT
# =========================================================

load_dotenv()

api_key = os.getenv("GROQ_API_KEY_1") or os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "GROQ_API_KEY_1 or GROQ_API_KEY is missing in .env"
    )

client = Groq(
    api_key=api_key
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def _is_unavailable(value):

    if value is None:
        return True

    if not isinstance(value, str):
        return False

    text = value.strip().lower()

    unavailable_values = [
        "",
        "not available in specialist results",
        "not available",
        "unavailable"
    ]

    return text in unavailable_values


def _get_hotel_options(specialist_results):

    if not isinstance(specialist_results, dict):
        return []

    hotel_data = specialist_results.get("hotel", {})

    if not isinstance(hotel_data, dict):
        return []

    hotels = hotel_data.get("hotels", [])

    if not isinstance(hotels, list):
        return []

    return [
        hotel
        for hotel in hotels
        if isinstance(hotel, dict)
        and hotel.get("name")
    ]


def _get_transport_options(specialist_results):

    if not isinstance(specialist_results, dict):
        return []

    transport_data = specialist_results.get("transport", {})

    if not isinstance(transport_data, dict):
        return []

    transports = transport_data.get("options", [])

    if not isinstance(transports, list):
        return []

    return [
        transport
        for transport in transports
        if isinstance(transport, dict)
    ]


def _hotel_description(hotel):

    name = hotel.get(
        "name",
        "Not available in specialist results"
    )

    price = hotel.get("price_per_night")
    rating = hotel.get("rating")

    parts = [str(name)]

    if price is not None:
        parts.append(f"₹{price}/night")

    if rating is not None:
        parts.append(f"Rating {rating}/5")

    return " | ".join(parts)


def _transport_description(transport):

    name = transport.get("name")

    if not name:
        name = transport.get("transport_name")

    transport_type = transport.get("type")

    price = transport.get("price")

    departure = transport.get("departure_time")

    arrival = transport.get("arrival_time")

    parts = []

    if name:
        parts.append(str(name))

    if transport_type:
        parts.append(str(transport_type))

    if price is not None:
        parts.append(f"₹{price}")

    if departure:
        parts.append(f"Departure: {departure}")

    if arrival:
        parts.append(f"Arrival: {arrival}")

    if not parts:
        return "Not available in specialist results"

    return " | ".join(parts)


def _safe_int(value):

    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _parse_trip_details(user_prompt):

    if not isinstance(user_prompt, str):
        return {}

    try:
        payload = json.loads(user_prompt)
        if isinstance(payload, dict):
            trip_details = payload.get("trip_details")
            if isinstance(trip_details, dict):
                return trip_details
    except Exception:
        pass

    return {}


def _build_fallback_plan_result(user_prompt):

    planner_input = {}

    if isinstance(user_prompt, str):
        try:
            planner_input = json.loads(user_prompt)
        except Exception:
            planner_input = {}

    trip_details = planner_input.get("trip_details", {})

    if not isinstance(trip_details, dict):
        trip_details = {}

    if not trip_details:
        trip_details = {
            "from_location": "",
            "destination": "",
            "travel_date": "",
            "duration": 0,
            "number_of_travelers": 0,
            "budget": "",
            "preferences": "",
            "transport_preference": "",
            "hotel_preference": "",
            "trip_type": "",
            "special_requirements": ""
        }

    destination = str(
        trip_details.get("destination") or "Destination"
    ).strip()

    from_location = str(
        trip_details.get("from_location") or "Home"
    ).strip()

    duration = _safe_int(
        trip_details.get("duration") or 3
    )

    travel_date = str(
        trip_details.get("travel_date") or "Flexible dates"
    ).strip()

    total_budget = str(
        trip_details.get("budget") or "₹0"
    ).strip()

    hotel_pref = str(
        trip_details.get("hotel_preference") or "comfortable"
    ).strip().lower()

    transport_pref = str(
        trip_details.get("transport_preference") or "bus"
    ).strip().lower()

    trip_type = str(
        trip_details.get("trip_type") or "Trip"
    ).strip().title()

    specialist_results = planner_input.get(
        "specialist_agent_results",
        {}
    )

    hotel_options = []
    transport_options = []

    if isinstance(specialist_results, dict):

        hotel_section = specialist_results.get("hotel", {})
        transport_section = specialist_results.get("transport", {})

        if isinstance(hotel_section, dict):
            hotel_options = hotel_section.get("hotels", [])

        if isinstance(transport_section, dict):
            transport_options = transport_section.get("options", [])

    hotels = [
        hotel for hotel in hotel_options
        if isinstance(hotel, dict) and hotel.get("name")
    ]

    transports = [
        option for option in transport_options
        if isinstance(option, dict) and option.get("name")
    ]

    def normalize_amount(value):

        text = str(value or "0").replace("₹", "").replace(",", "")

        try:
            return float(text)
        except ValueError:
            return 0.0

    if hotels:
        hotels = sorted(
            hotels,
            key=lambda hotel: normalize_amount(
                hotel.get("price_per_night")
            )
        )

    if transports:
        transports = sorted(
            transports,
            key=lambda option: normalize_amount(
                option.get("price")
            )
        )

    def itinerary_for(plan_label):

        itinerary = [
            f"Day 1: Arrival and {destination} exploration",
            f"Day 2: Local sightseeing and food experience",
            f"Day 3: Relaxation and departure planning"
        ]

        if duration > 3:
            extra_days = []
            for day in range(4, duration + 1):
                extra_days.append(
                    f"Day {day}: Flexible local activity"
                )
            itinerary.extend(extra_days)

        return itinerary

    def build_plan(plan_name, description, hotel, transport, budget_value):

        return {
            "plan_name": plan_name,
            "description": description,
            "transport": transport,
            "hotel": hotel,
            "estimated_budget": f"₹{int(budget_value):,}",
            "itinerary": itinerary_for(plan_name)
        }

    comfort_hotel = hotels[len(hotels) // 2]["name"] if hotels else f"{hotel_pref.title()} stay in {destination}"
    comfort_transport = transports[len(transports) // 2] if transports else {"name": transport_pref.title()}
    comfort_transport_name = comfort_transport.get("name") or transport_pref.title()

    premium_hotel = hotels[-1]["name"] if hotels else f"Premium stay in {destination}"
    premium_transport = transports[-1] if transports else {"name": f"{transport_pref.title()} Premium Service"}
    premium_transport_name = premium_transport.get("name") or f"{transport_pref.title()} Premium Service"

    budget_hotel = hotels[0]["name"] if hotels else f"Budget stay in {destination}"
    budget_transport = transports[0] if transports else {"name": f"{transport_pref.title()} Budget Service"}
    budget_transport_name = budget_transport.get("name") or f"{transport_pref.title()} Budget Service"

    total_budget_value = max(0, normalize_amount(total_budget))

    if total_budget_value <= 0 and hotels and transports:
        total_budget_value = (
            normalize_amount(hotels[-1].get("price_per_night"))
            * duration
            + normalize_amount(transports[-1].get("price"))
            * _safe_int(trip_details.get("number_of_travelers") or 1)
        )

    comfort_budget = min(
        total_budget_value,
        max(
            1000,
            total_budget_value * 0.9
        )
    )
    premium_budget = min(
        total_budget_value * 1.2,
        max(total_budget_value, total_budget_value * 1.1)
    )
    budget_budget = min(
        total_budget_value,
        max(1000, total_budget_value * 0.75)
    )

    summary = (
        f"{trip_type} trip from {from_location} to {destination} on {travel_date} "
        f"for {duration} days."
    )

    plans = [
        build_plan(
            "Comfort Plan",
            f"Balanced {destination} trip with a comfortable stay and smooth travel.",
            comfort_hotel,
            f"{comfort_transport_name} travel with flexible timings",
            comfort_budget
        ),
        build_plan(
            "Premium Plan",
            f"More comfort and convenience for a premium {destination} experience.",
            premium_hotel,
            f"{premium_transport_name} with premium seating",
            premium_budget
        ),
        build_plan(
            "Budget Plan",
            f"Value-focused {destination} plan with practical stays and transport.",
            budget_hotel,
            f"{budget_transport_name} with low-cost travel",
            budget_budget
        )
    ]

    return {
        "summary": summary,
        "trip_details": trip_details,
        "plans": plans
    }


def _select_hotel_for_plan(plan_name, hotels):

    if not hotels:
        return None

    valid_hotels = []

    for hotel in hotels:

        price = hotel.get("price_per_night")

        try:
            numeric_price = float(price)
        except (TypeError, ValueError):
            numeric_price = None

        valid_hotels.append(
            (hotel, numeric_price)
        )

    hotels_with_price = [
        item
        for item in valid_hotels
        if item[1] is not None
    ]

    if not hotels_with_price:
        return hotels[0]

    hotels_with_price.sort(
        key=lambda item: item[1]
    )

    if plan_name == "Budget Plan":
        return hotels_with_price[0][0]

    if plan_name == "Premium Plan":
        return hotels_with_price[-1][0]

    # Comfort Plan
    middle_index = len(hotels_with_price) // 2

    return hotels_with_price[middle_index][0]


# =========================================================
# ENFORCE SPECIALIST DATA
# =========================================================

def _enforce_specialist_data(
    result,
    specialist_results
):

    if not isinstance(result, dict):
        return result

    plans = result.get("plans", [])

    if not isinstance(plans, list):
        return result

    hotels = _get_hotel_options(
        specialist_results
    )

    transports = _get_transport_options(
        specialist_results
    )

    plan_names = [
        "Comfort Plan",
        "Premium Plan",
        "Budget Plan"
    ]

    for index, plan_name in enumerate(plan_names):

        if index >= len(plans):
            break

        plan = plans[index]

        if not isinstance(plan, dict):
            continue

        # =================================================
        # HOTEL
        # =================================================

        if hotels:

            selected_hotel = _select_hotel_for_plan(
                plan_name,
                hotels
            )

            if selected_hotel:

                plan["hotel"] = _hotel_description(
                    selected_hotel
                )

                plan["hotel_details"] = {
                    "name": selected_hotel.get(
                        "name"
                    ),
                    "price_per_night": selected_hotel.get(
                        "price_per_night"
                    ),
                    "rating": selected_hotel.get(
                        "rating"
                    ),
                    "room_availability": selected_hotel.get(
                        "room_availability"
                    ),
                    "available_rooms": selected_hotel.get(
                        "available_rooms"
                    ),
                    "room_types": selected_hotel.get(
                        "room_types",
                        []
                    ),
                    "url": selected_hotel.get(
                        "url"
                    )
                }

        # =================================================
        # TRANSPORT
        # =================================================

        if transports and _is_unavailable(
            plan.get("transport")
        ):

            selected_transport = transports[0]

            plan["transport"] = _transport_description(
                selected_transport
            )

    return result


# =========================================================
# PLANNER AGENT
# =========================================================

def planner_agent(user_prompt):

    try:

        response = client.chat.completions.create(

            # Smaller model = lower token consumption
            model="openai/gpt-oss-20b",

            messages=[
                {
                    "role": "system",
                    "content": PLANNER_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            temperature=0.1,

            # Much smaller than 8192
            max_completion_tokens=3500,

            reasoning_effort="low",

            include_reasoning=False
        )

        # =================================================
        # DEBUG
        # =================================================

        choice = response.choices[0]

        raw_response = choice.message.content

        print(
            "\n===== PLANNER FINISH REASON ====="
        )

        print(
            choice.finish_reason
        )

        print(
            "\n===== RAW PLANNER RESPONSE ====="
        )

        print(raw_response)

        # =================================================
        # EMPTY RESPONSE
        # =================================================

        if not raw_response or not raw_response.strip():

            print(
                "\n❌ Planner returned an empty response."
            )

            print(
                "\n⚠️ Falling back to local planner output to keep the trip flow running."
            )

            return _build_fallback_plan_result(user_prompt)

    except Exception as e:

        print(
            "\n❌ Planner API Error"
        )

        print(e)

        print(
            "\n⚠️ Falling back to local planner output to keep the trip flow running."
        )

        return _build_fallback_plan_result(user_prompt)

    # =====================================================
    # PARSE JSON
    # =====================================================

    try:

        result = json.loads(
            raw_response
        )

    except json.JSONDecodeError:

        print(
            "\n❌ Planner returned invalid JSON."
        )

        print(
            "\nRaw response:"
        )

        print(raw_response)

        print(
            "\n⚠️ Falling back to local planner output to keep the trip flow running."
        )

        return _build_fallback_plan_result(user_prompt)

    # =====================================================
    # VALIDATE PLANS
    # =====================================================

    plans = result.get(
        "plans",
        []
    )

    if not isinstance(plans, list):

        print(
            "\n❌ Planner did not return a valid plans array."
        )

        result["plans"] = []

        return result

    # =====================================================
    # EXACTLY 3 PLANS
    # =====================================================

    if len(plans) != 3:

        print(
            f"\n❌ Planner returned {len(plans)} plans."
        )

        print(
            "\nExpected exactly 3 plans."
        )

        print(
            "\nPlanner result:"
        )

        print(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )

        return result

    # =====================================================
    # VALIDATE PLAN NAMES
    # =====================================================

    expected_names = [
        "Comfort Plan",
        "Premium Plan",
        "Budget Plan"
    ]

    actual_names = []

    for plan in plans:

        if isinstance(plan, dict):

            actual_names.append(
                plan.get("plan_name")
            )

        else:

            actual_names.append(None)

    if actual_names != expected_names:

        print(
            "\n❌ Incorrect plan names/order."
        )

        print(
            "Expected:"
        )

        print(
            expected_names
        )

        print(
            "Received:"
        )

        print(
            actual_names
        )

        return result

    # =====================================================
    # EXTRACT SPECIALIST RESULTS
    # =====================================================

    specialist_results = {}

    try:

        if isinstance(
            user_prompt,
            str
        ):

            planner_input = json.loads(
                user_prompt
            )

            specialist_results = (
                planner_input.get(
                    "specialist_agent_results",
                    {}
                )
            )

    except Exception as e:

        print(
            "\n⚠️ Could not extract specialist results:"
        )

        print(e)

    # =====================================================
    # ENFORCE SPECIALIST DATA
    # =====================================================

    result = _enforce_specialist_data(
        result,
        specialist_results
    )

    # =====================================================
    # DEBUG HOTEL
    # =====================================================

    print(
        "\n===== FINAL HOTEL DATA AFTER ENFORCEMENT ====="
    )

    for plan in result.get(
        "plans",
        []
    ):

        print(
            f"{plan.get('plan_name')} -> "
            f"{plan.get('hotel')}"
        )

    # =====================================================
    # SUCCESS
    # =====================================================

    print(
        "\n✅ Planner successfully generated 3 plans."
    )

    return result