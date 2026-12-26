
import os
import json
import re

from dotenv import load_dotenv
from groq import Groq

from .prompt import CHATBOT_PROMPT

from agents.planner.agent import planner_agent
from agents.coordinator.agent import coordinator_agent
from agents.replanner.agent import replanner_agent
from agents.revised_plan.agent import revised_plan_agent

from agents.plan_validation.agent import (
    plan_validation_agent,
    print_validation_results
)

from agents.selection.agent import selection_agent
from agents.availability.agent import availability_agent
from agents.booking.agent import booking_agent
from agents.confirmation.agent import confirmation_agent


# =========================================================
# LOAD ENVIRONMENT
# =========================================================

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


# =========================================================
# QUESTIONS
# =========================================================

QUESTIONS = {

    "from_location":
        "Where are you travelling from?",

    "destination":
        "Where do you want to travel to?",

    "travel_date":
        "What date do you want to travel?",

    "duration":
        "How many days will you stay?",

    "number_of_travelers":
        "How many people are travelling?",

    "budget":
        "What is your total budget for the trip?",

    "preferences":
        "What are your travel preferences?",

    "transport_preference":
        "Which transport do you prefer: bus, train, flight, car, or bike?",

    "hotel_preference":
        "What type of hotel do you prefer: budget, comfortable, or premium?",

    "trip_type":
        "Is this a family trip, friends trip, or solo trip?",

    "special_requirements":
        "Do you have any special requirements for the trip? If none, say 'none'."
}


# =========================================================
# CHECK WHETHER FIELD IS MISSING
# =========================================================

def is_field_missing(field, trip_data):

    if field not in trip_data:
        return True

    value = trip_data[field]

    if value in [None, ""]:
        return True

    if field in [
        "duration",
        "number_of_travelers"
    ]:

        if value in [0, "0"]:
            return True

    return False


# =========================================================
# LOCAL VALIDATION HELPERS
# =========================================================

def normalize_text_value(value):

    if value is None:
        return None

    clean = re.sub(
        r"\s+",
        " ",
        str(value).strip()
    )

    return clean


# =========================================================
# EXTRACT TRIP DETAILS
# =========================================================

def extract_trip_details(
    user_message,
    trip_data
):

    text = user_message.strip()
    lower_text = text.lower()
    previous_trip_data = dict(trip_data)

    missing_fields = [
        field
        for field in QUESTIONS
        if is_field_missing(
            field,
            trip_data
        )
    ]

    current_field = (
        missing_fields[0]
        if missing_fields
        else None
    )

    # =====================================================
    # FRIEND COUNT
    # =====================================================

    friend_match = re.search(
        r"\b(\d+)\s*(?:friend|friends)\b",
        lower_text
    )

    if friend_match:

        friends_count = int(
            friend_match.group(1)
        )

        trip_data["number_of_travelers"] = (
            friends_count + 1
        )

        trip_data["trip_type"] = "friends"

    # =====================================================
    # EXPLICIT TOTAL TRAVELERS
    # =====================================================

    traveler_patterns = [

        r"\b(\d+)\s*(?:people|persons|travelers|travellers)\b",

        r"\bwe are\s+(\d+)\b",

        r"\bthere are\s+(\d+)\b"
    ]

    for pattern in traveler_patterns:

        match = re.search(
            pattern,
            lower_text
        )

        if match:

            trip_data["number_of_travelers"] = int(
                match.group(1)
            )

            break

    # =====================================================
    # FROM LOCATION / DESTINATION
    # =====================================================

    from_match = re.search(
        r"\bfrom\s+([A-Za-z][A-Za-z\s'-]*?)(?=(?:\s+(?:for|on|with|to|and)|$))",
        text,
        re.IGNORECASE
    )

    if from_match:

        trip_data["from_location"] = (
            normalize_text_value(
                from_match.group(1)
            )
        ).title()

    destination_patterns = [
        r"\b(?:travel(?:ling)?\s+to|go(?:ing)?\s+to|visit(?:ing)?\s+|destination\s+is)\s+([A-Za-z][A-Za-z\s'-]*?)(?=(?:\s+(?:for|on|with|from|and)|$))",
        r"\bgo\s+(?!to\b)([A-Za-z][A-Za-z\s'-]*?)(?=(?:\s+(?:for|on|with|from|and)|$))"
    ]

    for pattern in destination_patterns:

        destination_match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if destination_match:

            trip_data["destination"] = (
                normalize_text_value(
                    destination_match.group(1)
                )
            ).title()

            break

    # =====================================================
    # DURATION
    # =====================================================

    duration_match = re.search(
        r"\b(\d+)\s*(?:day|days)\b",
        lower_text
    )

    if duration_match:

        trip_data["duration"] = int(
            duration_match.group(1)
        )

    if current_field == "duration":

        if re.fullmatch(
            r"\d+",
            text
        ):

            trip_data["duration"] = int(text)

    # =====================================================
    # DIRECT FIELD ANSWERS
    # =====================================================

    if current_field == "from_location":

        if text and not re.search(
            r"\b(?:want|go|travel|to|for|with|on|from)\b",
            lower_text
        ):

            trip_data["from_location"] = (
                normalize_text_value(text)
            ).title()

    if current_field == "destination":

        if text and not re.search(
            r"\b(?:want|go|travel|to|for|with|on|from)\b",
            lower_text
        ):

            trip_data["destination"] = (
                normalize_text_value(text)
            ).title()

    if current_field == "travel_date":

        date_match = re.search(
            r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\b|\b\d{1,2}-\d{1,2}-\d{4}\b|\b\d{1,2}/\d{1,2}/\d{4}\b",
            text,
            re.IGNORECASE
        )

        if date_match and len(text.split()) <= 4:

            trip_data["travel_date"] = date_match.group(0)

    if current_field == "number_of_travelers":

        if re.fullmatch(
            r"\d+",
            text
        ):

            trip_data["number_of_travelers"] = int(text)

    if current_field == "budget":

        if re.fullmatch(
            r"[\d,]+",
            text
        ):

            trip_data["budget"] = (
                text.replace(
                    ",",
                    ""
                )
            )

    if current_field == "preferences":

        if text and len(text.split()) <= 5:

            trip_data["preferences"] = text

    if current_field == "transport_preference":

        lower_answer = text.lower().strip()

        if lower_answer in [
            "flight",
            "train",
            "bus",
            "car",
            "bike"
        ]:

            trip_data["transport_preference"] = lower_answer

    if current_field == "hotel_preference":

        lower_answer = text.lower().strip()

        if lower_answer in [
            "premium",
            "comfortable",
            "budget"
        ]:

            trip_data["hotel_preference"] = lower_answer

    if current_field == "trip_type":

        lower_answer = text.lower().strip()

        if lower_answer in [
            "family",
            "friends",
            "solo"
        ]:

            trip_data["trip_type"] = lower_answer

    if current_field == "special_requirements":

        lower_answer = text.lower().strip()

        if lower_answer in [
            "none",
            "no",
            "no special requirements",
            "n/a",
            "na"
        ]:

            trip_data["special_requirements"] = "none"
        elif text and len(text.split()) <= 5:

            trip_data["special_requirements"] = text

    # =====================================================
    # BUDGET
    # =====================================================

    budget_patterns = [

        r"(?:₹|rs\.?|inr)\s*([\d,]+)",

        r"\bbudget\s*(?:is|of)?\s*₹?\s*([\d,]+)",

        r"\b([\d,]+)\s*(?:rupees|rs)\b"
    ]

    for pattern in budget_patterns:

        match = re.search(
            pattern,
            lower_text
        )

        if match:

            trip_data["budget"] = (
                match.group(1).replace(
                    ",",
                    ""
                )
            )

            break

    if current_field == "budget":

        if re.fullmatch(
            r"[\d,]+",
            text
        ):

            trip_data["budget"] = (
                text.replace(
                    ",",
                    ""
                )
            )

    # =====================================================
    # TRANSPORT
    # =====================================================

    transports = [
        "flight",
        "train",
        "bus",
        "car",
        "bike"
    ]

    for transport in transports:

        if re.search(
            r"\b" + transport + r"\b",
            lower_text
        ):

            trip_data["transport_preference"] = transport

            break

    # =====================================================
    # HOTEL PREFERENCE
    # =====================================================

    hotel_types = [
        "premium",
        "comfortable",
        "budget"
    ]

    for hotel_type in hotel_types:

        if hotel_type in lower_text:

            trip_data["hotel_preference"] = hotel_type

            break

    # =====================================================
    # TRIP TYPE
    # =====================================================

    if "family" in lower_text:

        trip_data["trip_type"] = "family"

    elif (
        "friends" in lower_text
        or "friend" in lower_text
    ):

        trip_data["trip_type"] = "friends"

    elif "solo" in lower_text:

        trip_data["trip_type"] = "solo"

    # =====================================================
    # DATE
    # =====================================================

    date_patterns = [

        r"\b\d{1,2}\s+"
        r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
        r"\s+\d{4}\b",

        r"\b\d{1,2}\s+"
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\s+\d{4}\b",

        r"\b\d{1,2}-\d{1,2}-\d{4}\b",

        r"\b\d{1,2}/\d{1,2}/\d{4}\b"
    ]

    for pattern in date_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            trip_data["travel_date"] = match.group(0)

            break

    # =====================================================
    # PREFERENCES
    # =====================================================

    if current_field == "preferences":

        if text:

            trip_data["preferences"] = text

    # =====================================================
    # SPECIAL REQUIREMENTS
    # =====================================================

    if current_field == "special_requirements":

        if text:

            trip_data["special_requirements"] = text

    # =====================================================
    # REMAINING MISSING FIELDS
    # =====================================================

    missing_fields = [
        field
        for field in QUESTIONS
        if is_field_missing(
            field,
            trip_data
        )
    ]

    changed_fields = [
        field
        for field in QUESTIONS
        if field in trip_data
        and trip_data.get(field) not in [None, ""]
        and (
            field not in previous_trip_data
            or previous_trip_data.get(field) != trip_data.get(field)
        )
    ]

    # =====================================================
    # GROQ EXTRACTION
    # =====================================================

    if missing_fields and not changed_fields:

        previous_information = json.dumps(
            trip_data,
            ensure_ascii=False
        )

        prompt = (

            CHATBOT_PROMPT

            + "\n\n"

            + "You are the information extraction part "
              "of a tourism chatbot.\n\n"

            + "Previously collected information:\n"

            + previous_information

            + "\n\n"

            + "Current missing field:\n"

            + str(current_field)

            + "\n\n"

            + "New user message:\n"

            + text

            + "\n\n"

            + "Extract any travel information clearly "
              "mentioned in the new user message.\n\n"

            + "Possible fields:\n"

            + "from_location\n"
            + "destination\n"
            + "travel_date\n"
            + "duration\n"
            + "number_of_travelers\n"
            + "budget\n"
            + "preferences\n"
            + "transport_preference\n"
            + "hotel_preference\n"
            + "trip_type\n"
            + "special_requirements\n\n"

            + "Rules:\n"

            + "Do not invent information.\n"

            + "Do not ask questions.\n"

            + "Do not ask for latitude or longitude.\n"

            + "Do not extract activities or interests.\n"

            + "Extract multiple fields if the user provides them.\n"

            + "If the user says '5 friends', total travelers = 6.\n"

            + "If the user says '5 people', total travelers = 5.\n"

            + "If the user says they have no special requirements, "
              "set special_requirements to 'None'.\n"

            + "For duration, return the number of days as an integer.\n"

            + "For number_of_travelers, return the total number as an integer.\n"

            + "Do not return 0 for duration or number_of_travelers.\n"

            + "Return ONLY valid JSON."
        )

        try:

            response = client.chat.completions.create(

                model="openai/gpt-oss-20b",

                messages=[

                    {
                        "role": "system",
                        "content": prompt
                    }
                ],

                response_format={
                    "type": "json_object"
                }
            )

            extracted = json.loads(
                response.choices[0].message.content
            )

            for key, value in extracted.items():

                if key not in QUESTIONS:
                    continue

                if value in [None, ""]:
                    continue

                if key not in trip_data:

                    trip_data[key] = value

        except Exception as e:

            print(
                f"\nChatbot extraction warning: {e}"
            )

    # =====================================================
    # FINAL FRIEND COUNT FIX
    # =====================================================

    friend_match = re.search(
        r"\b(\d+)\s*(?:friend|friends)\b",
        lower_text
    )

    if friend_match:

        friends_count = int(
            friend_match.group(1)
        )

        trip_data["number_of_travelers"] = (
            friends_count + 1
        )

        trip_data["trip_type"] = "friends"

    # =====================================================
    # FINAL PROTECTION
    # =====================================================

    if trip_data.get("duration") in [
        0,
        "0"
    ]:

        trip_data.pop(
            "duration",
            None
        )

    if trip_data.get("number_of_travelers") in [
        0,
        "0"
    ]:

        trip_data.pop(
            "number_of_travelers",
            None
        )

    return trip_data


# =========================================================
# GET MISSING FIELDS
# =========================================================

def get_missing_fields(trip_data):

    return [

        field

        for field in QUESTIONS

        if is_field_missing(
            field,
            trip_data
        )
    ]


# =========================================================
# CHATBOT AGENT
# =========================================================

def chatbot_agent(
    user_message,
    trip_data
):

    trip_data = extract_trip_details(
        user_message,
        trip_data
    )

    missing_fields = get_missing_fields(
        trip_data
    )

    if missing_fields:

        next_field = missing_fields[0]

        return {

            "status": "collecting",

            "message": QUESTIONS[next_field],

            "trip_data": trip_data,

            "missing_fields": missing_fields
        }

    return {

        "status": "complete",

        "message": "All travel information collected.",

        "trip_data": trip_data,

        "missing_fields": []
    }


# =========================================================
# COMPACT SPECIALIST RESULTS
# =========================================================

def create_compact_specialist_results(
    coordinator_result
):

    compact = {

        "destination": {},

        "weather": {},

        "traffic_route": {},

        "hotel": {},

        "transport": {}
    }

    # =====================================================
    # DESTINATION
    # =====================================================

    destination = coordinator_result.get(
        "destination",
        {}
    )

    if isinstance(
        destination,
        dict
    ):

        compact["destination"] = {

            "destination":
                destination.get(
                    "destination"
                ),

            "tourist_attractions":
                destination.get(
                    "tourist_attractions",
                    []
                )[:5],

            "activities":
                destination.get(
                    "activities",
                    []
                )[:5],

            "opening_hours":
                destination.get(
                    "opening_hours",
                    []
                )[:5],

            "local_recommendations":
                destination.get(
                    "local_recommendations",
                    []
                )[:5],

            "best_places":
                destination.get(
                    "best_places",
                    []
                )[:5],

            "hidden_gems":
                destination.get(
                    "hidden_gems",
                    []
                )[:5],

            "nature_spots":
                destination.get(
                    "nature_spots",
                    []
                )[:5],

            "temples_historical":
                destination.get(
                    "temples_historical",
                    []
                )[:5],

            "famous_food":
                destination.get(
                    "famous_food",
                    []
                )[:5],

            "shopping_places":
                destination.get(
                    "shopping_places",
                    []
                )[:5],

            "photo_spots":
                destination.get(
                    "photo_spots",
                    []
                )[:5],

            "local_events":
                destination.get(
                    "local_events",
                    []
                )[:5]
        }

        # =================================================
        # BUILD VERIFIED ITINERARY SOURCES
        # =================================================

        itinerary_sources = []

        # -------------------------------------------------
        # TOURIST ATTRACTIONS
        # -------------------------------------------------

        attractions = destination.get(
            "tourist_attractions",
            []
        )

        if isinstance(
            attractions,
            list
        ):

            for item in attractions[:5]:

                if not isinstance(
                    item,
                    dict
                ):

                    continue

                name = item.get(
                    "name"
                )

                if not name:
                    continue

                itinerary_sources.append({

                    "type":
                        "tourist_attraction",

                    "name":
                        name,

                    "description":
                        item.get(
                            "short_description",
                            ""
                        ),

                    "why_visit":
                        item.get(
                            "why_it_is_worth_visiting",
                            ""
                        )
                })

        # -------------------------------------------------
        # ACTIVITIES
        # -------------------------------------------------

        activities = destination.get(
            "activities",
            []
        )

        if isinstance(
            activities,
            list
        ):

            for item in activities[:5]:

                if not isinstance(
                    item,
                    dict
                ):

                    continue

                name = item.get(
                    "name"
                )

                if not name:
                    continue

                itinerary_sources.append({

                    "type":
                        "activity",

                    "name":
                        name,

                    "description":
                        item.get(
                            "short_description",
                            ""
                        )
                })

        # -------------------------------------------------
        # LOCAL RECOMMENDATIONS
        # -------------------------------------------------

        recommendations = destination.get(
            "local_recommendations",
            []
        )

        if isinstance(
            recommendations,
            list
        ):

            for item in recommendations[:5]:

                if not isinstance(
                    item,
                    dict
                ):

                    continue

                name = item.get(
                    "name"
                )

                if not name:
                    continue

                itinerary_sources.append({

                    "type":
                        "local_recommendation",

                    "name":
                        name,

                    "description":
                        item.get(
                            "short_description",
                            ""
                        )
                })

        compact["destination"]["itinerary_sources"] = (
            itinerary_sources
        )

    # =====================================================
    # WEATHER
    # =====================================================

    weather = coordinator_result.get(
        "weather",
        {}
    )

    if isinstance(
        weather,
        dict
    ):

        compact["weather"] = {

            "city":
                weather.get("city"),

            "current":
                weather.get("current"),

            "forecast":
                weather.get(
                    "forecast",
                    []
                )[:5],

            "alerts":
                weather.get(
                    "alerts",
                    []
                )
        }

    # =====================================================
    # TRAFFIC / ROUTE
    # =====================================================

    traffic_route = coordinator_result.get(
        "traffic_route",
        {}
    )

    if isinstance(
        traffic_route,
        dict
    ):

        compact_routes = []

        routes = traffic_route.get(
            "routes",
            []
        )

        if isinstance(
            routes,
            list
        ):

            for route in routes[:3]:

                if isinstance(
                    route,
                    dict
                ):

                    compact_routes.append({

                        "distance":
                            route.get(
                                "distance"
                            ),

                        "travel_time":
                            route.get(
                                "travel_time"
                            ),

                        "duration":
                            route.get(
                                "duration"
                            ),

                        "traffic_delay":
                            route.get(
                                "traffic_delay"
                            ),

                        "status":
                            route.get(
                                "status"
                            )
                    })

        compact["traffic_route"] = {

            "start":
                traffic_route.get(
                    "start"
                ),

            "destination":
                traffic_route.get(
                    "destination"
                ),

            "routes":
                compact_routes
        }

    # =====================================================
    # HOTEL
    # =====================================================

    hotel = coordinator_result.get(
        "hotel",
        {}
    )

    if isinstance(
        hotel,
        dict
    ):

        hotels = hotel.get(
            "hotels",
            []
        )

        compact_hotels = []

        if isinstance(
            hotels,
            list
        ):

            for item in hotels[:5]:

                if isinstance(
                    item,
                    dict
                ):

                    compact_hotels.append({

                        "name":
                            item.get(
                                "name"
                            ),

                        "description":
                            item.get(
                                "description"
                            ),

                        "price_per_night":
                            item.get(
                                "price_per_night"
                            ),

                        "rating":
                            item.get(
                                "rating"
                            ),

                        "room_availability":
                            item.get(
                                "room_availability"
                            ),

                        "available_rooms":
                            item.get(
                                "available_rooms"
                            ),

                        "room_types":
                            item.get(
                                "room_types",
                                []
                            ),

                        "url":
                            item.get(
                                "url"
                            )
                    })

        compact["hotel"] = {

            "destination":
                hotel.get(
                    "destination"
                ),

            "hotel_preference":
                hotel.get(
                    "hotel_preference",
                    hotel.get(
                        "preference"
                    )
                ),

            "hotels":
                compact_hotels
        }

    # =====================================================
    # TRANSPORT
    # =====================================================

    transport = coordinator_result.get(
        "transport",
        {}
    )

    if isinstance(
        transport,
        dict
    ):

        options = transport.get(
            "options",
            []
        )

        compact_options = []

        if isinstance(
            options,
            list
        ):

            for item in options[:5]:

                if isinstance(
                    item,
                    dict
                ):

                    compact_options.append({

                        "transport_type":
                            item.get(
                                "transport_type"
                            ),

                        "name":
                            item.get(
                                "name"
                            ),

                        "from":
                            item.get(
                                "from"
                            ),

                        "to":
                            item.get(
                                "to"
                            ),

                        "travel_date":
                            item.get(
                                "travel_date"
                            ),

                        "departure":
                            item.get(
                                "departure"
                            ),

                        "arrival":
                            item.get(
                                "arrival"
                            ),

                        "duration":
                            item.get(
                                "duration"
                            ),

                        "price":
                            item.get(
                                "price"
                            ),

                        "seats":
                            item.get(
                                "seats"
                            ),

                        "sufficient_seats":
                            item.get(
                                "sufficient_seats"
                            )
                    })

        compact["transport"] = {

            "start":
                transport.get(
                    "start"
                ),

            "destination":
                transport.get(
                    "destination"
                ),

            "travel_date":
                transport.get(
                    "travel_date"
                ),

            "number_of_travelers":
                transport.get(
                    "number_of_travelers"
                ),

            "transport_preference":
                transport.get(
                    "transport_preference",
                    transport.get(
                        "preference"
                    )
                ),

            "options":
                compact_options
        }

    return compact


# =========================================================
# GENERATE TRAVEL PLANS
# =========================================================

def generate_travel_plans(
    trip_data,
    coordinator_result
):

    print(
        "\nSending specialist results to Planner..."
    )

    compact_results = create_compact_specialist_results(
        coordinator_result
    )

    # =====================================================
    # DEBUG DESTINATION DATA
    # =====================================================

    print(
        "\n================================================="
    )

    print(
        "       DESTINATION DATA SENT TO PLANNER"
    )

    print(
        "================================================="
    )

    print(
        json.dumps(
            compact_results.get(
                "destination",
                {}
            ),
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "================================================="
    )

    planner_input = {

        "trip_details":
            trip_data,

        "specialist_agent_results":
            compact_results,

        "planning_rules": {

            "generate_exactly_3_plans":
                True,

            "plan_types": [

                "Budget Plan",
                "Comfort Plan",
                "Premium Plan"
            ],

            "budget_rule": (
                "Calculate estimated_budget using actual hotel "
                "price_per_night and actual transport price."
            ),

            "hotel_price_rule": (
                "Use price_per_night from hotel specialist results."
            ),

            "transport_price_rule": (
                "Use price from transport specialist results."
            ),

            "traveler_rule": (
                "Multiply transport price by number_of_travelers."
            ),

            "hotel_rule": (
                "Calculate hotel cost using duration and "
                "price_per_night."
            ),

            "total_budget_rule": (
                "estimated_budget must be a numeric rupee amount, "
                "not 'Not available in specialist results'."
            ),

            "source_rule": (
                "Do not invent hotel or transport prices. Use only "
                "specialist agent results."
            ),

            "budget_plan_rule": (
                "Budget Plan should use the lowest-cost available hotel "
                "and transport combination."
            ),

            "comfort_plan_rule": (
                "Comfort Plan should use a comfortable available hotel "
                "and a reasonable transport option from specialist results."
            ),

            "premium_plan_rule": (
                "Premium Plan should use the highest-comfort available "
                "hotel and a higher-priced available transport option."
            ),

            "room_rule": (
                "Do not assume one room per traveler. Assume up to 2 travelers "
                "can share one room. Calculate rooms required as ceiling("
                "number_of_travelers / 2)."
            ),

            "itinerary_rule": (
                "Create exactly one itinerary entry for every trip day. "
                "Use the verified itinerary_sources from the Destination "
                "Agent results. Distribute available tourist attractions, "
                "activities, and local recommendations across the trip days. "
                "Avoid repeating the same place unless necessary. "
                "Do not invent attractions or activities. "
                "If itinerary_sources contains useful information, NEVER "
                "write 'No specific activity available in specialist results'."
            ),

            "itinerary_source_rule": (
                "Destination Agent itinerary information is available under "
                "specialist_agent_results.destination.itinerary_sources. "
                "Each source contains type, name, description and optionally "
                "why_visit. Use these verified sources when creating the "
                "daily itinerary."
            ),

            "destination_usage_rule": (
                "Use destination information from the Destination Agent "
                "only. Do not invent tourist places, activities, events, "
                "opening hours or recommendations."
            )
        }
    }

    user_prompt = json.dumps(
        planner_input,
        indent=2,
        ensure_ascii=False
    )

    return planner_agent(
        user_prompt
    )


# =========================================================
# DISPLAY PLANS
# =========================================================

def display_plans(
    planner_result
):

    plans = planner_result.get(
        "plans",
        []
    )

    print(
        "\n================================"
    )

    print(
        "       AVAILABLE TRAVEL PLANS"
    )

    print(
        "================================"
    )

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

        print("\nItinerary:")

        for day in plan.get(
            "itinerary",
            []
        ):

            print(
                f"  - {day}"
            )


# =========================================================
# GET VALID PLAN NAMES FROM VALIDATION RESULT
# =========================================================

RESERVED_VALIDATION_KEYS = {
    "valid",
    "is_valid",
    "status",
    "checks",
    "errors",
    "warnings",
    "plans",
    "validation_results",
    "valid_plans",
    "valid_plan_names",
    "description",
    "transport",
    "hotel",
    "estimated_budget",
    "itinerary"
}


def get_valid_plan_names(
    validation_result
):

    valid_plan_names = []

    def extract_name_and_validity(item):

        if item is None:
            return None, False

        if isinstance(item, str):

            name = item.strip()

            if name.lower() in RESERVED_VALIDATION_KEYS:

                return None, False

            return (
                (name, True)
                if name
                else
                (None, False)
            )

        plan_name = None
        is_valid = None
        status = None

        if isinstance(item, dict):

            plan_name = (
                item.get("plan_name")
                or item.get("name")
            )

            is_valid = item.get("valid")

            if is_valid is None:

                is_valid = item.get(
                    "is_valid"
                )

            status = item.get(
                "status"
            )

        elif (
            hasattr(item, "plan_name")
            or hasattr(item, "name")
        ):

            plan_name = (
                getattr(
                    item,
                    "plan_name",
                    None
                )
                or getattr(
                    item,
                    "name",
                    None
                )
            )

            is_valid = getattr(
                item,
                "valid",
                None
            )

            if is_valid is None:

                is_valid = getattr(
                    item,
                    "is_valid",
                    None
                )

            status = getattr(
                item,
                "status",
                None
            )

        if (
            not plan_name
            or not isinstance(
                plan_name,
                str
            )
        ):

            return None, False

        clean_name = plan_name.strip()

        if (
            not clean_name
            or clean_name.lower()
            in RESERVED_VALIDATION_KEYS
        ):

            return None, False

        if is_valid is True:

            return clean_name, True

        if is_valid is False:

            return clean_name, False

        if isinstance(
            is_valid,
            str
        ):

            st_valid = (
                is_valid
                .strip()
                .lower()
            )

            if st_valid in [
                "true",
                "valid",
                "passed",
                "pass"
            ]:

                return clean_name, True

            if st_valid in [
                "false",
                "invalid",
                "failed",
                "fail"
            ]:

                return clean_name, False

        if status is True:

            return clean_name, True

        if status is False:

            return clean_name, False

        if isinstance(
            status,
            str
        ):

            st = (
                status
                .strip()
                .lower()
            )

            if st in [
                "valid",
                "passed",
                "pass",
                "true"
            ]:

                return clean_name, True

            if st in [
                "invalid",
                "failed",
                "fail",
                "false"
            ]:

                return clean_name, False

        return clean_name, False

    def scan_node(node):

        if node is None:

            return

        name, valid = extract_name_and_validity(
            node
        )

        if name:

            if (
                valid
                and name not in valid_plan_names
            ):

                valid_plan_names.append(
                    name
                )

            return

        if isinstance(
            node,
            list
        ):

            for item in node:

                scan_node(item)

            return

        for attr_name in [

            "validation_results",
            "valid_plans",
            "valid_plan_names",
            "plans"

        ]:

            if hasattr(
                node,
                attr_name
            ):

                val = getattr(
                    node,
                    attr_name
                )

                if (
                    val is not None
                    and isinstance(
                        val,
                        list
                    )
                ):

                    for sub in val:

                        scan_node(sub)

        if hasattr(
            node,
            "model_dump"
        ):

            try:

                dump = node.model_dump()

                if (
                    isinstance(
                        dump,
                        dict
                    )
                    and dump != node
                ):

                    scan_node(dump)

                    return

            except Exception:

                pass

        elif hasattr(
            node,
            "dict"
        ):

            try:

                dump = node.dict()

                if (
                    isinstance(
                        dump,
                        dict
                    )
                    and dump != node
                ):

                    scan_node(dump)

                    return

            except Exception:

                pass

        if isinstance(
            node,
            dict
        ):

            for key_name in [

                "validation_results",
                "valid_plans",
                "valid_plan_names",
                "plans"

            ]:

                if (
                    key_name in node
                    and isinstance(
                        node[key_name],
                        list
                    )
                ):

                    for sub in node[key_name]:

                        scan_node(sub)

            for k, v in node.items():

                if (
                    k.lower()
                    not in RESERVED_VALIDATION_KEYS
                ):

                    if (
                        isinstance(
                            v,
                            bool
                        )
                        and v is True
                        and isinstance(
                            k,
                            str
                        )
                    ):

                        if k not in valid_plan_names:

                            valid_plan_names.append(
                                k
                            )

                    elif isinstance(
                        v,
                        (dict, list)
                    ):

                        scan_node(v)

    scan_node(
        validation_result
    )

    return list(
        dict.fromkeys(
            valid_plan_names
        )
    )


# =========================================================
# SELECT PLAN
# =========================================================

def select_plan(
    planner_result,
    validation_result
):

    plans = planner_result.get(
        "plans",
        []
    )

    if len(plans) != 3:

        print(
            "\nPlanner did not return exactly 3 plans."
        )

        return None

    valid_plan_names = get_valid_plan_names(
        validation_result
    )

    valid_plans = []

    for plan in plans:

        if not isinstance(
            plan,
            dict
        ):

            continue

        plan_name = str(
            plan.get(
                "plan_name",
                ""
            )
        ).strip()

        if plan_name in valid_plan_names:

            valid_plans.append(
                plan
            )

    if not valid_plans:

        print(
            "\n================================"
        )

        print(
            "       NO VALID PLANS"
        )

        print(
            "================================"
        )

        print(
            "\n❌ None of the generated travel plans "
            "passed validation."
        )

        print(
            "\nThe plans cannot be selected or booked."
        )

        print(
            "\nPlease change the trip requirements "
            "and generate the plans again."
        )

        return None

    print(
        "\n================================"
    )

    print(
        "       VALID TRAVEL PLANS"
    )

    print(
        "================================"
    )

    for index, plan in enumerate(
        valid_plans,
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

        estimated_budget = plan.get(
            "estimated_budget"
        )

        budget_text = str(
            estimated_budget
        )

        if budget_text.startswith("₹"):

            budget_text = budget_text[1:]

        print(
            f"Estimated Budget: "
            f"₹{budget_text}"
        )

        print(
            "\nItinerary:"
        )

        for day in plan.get(
            "itinerary",
            []
        ):

            print(
                f"  - {day}"
            )

    while True:

        choice = input(
            f"\nSelect your plan (1-{len(valid_plans)}): "
        ).strip()

        try:

            index = int(
                choice
            ) - 1

            if (
                0 <= index
                < len(valid_plans)
            ):

                selected_plan = valid_plans[
                    index
                ]

                print(
                    "\n================================"
                )

                print(
                    "          PLAN SELECTED"
                )

                print(
                    "================================"
                )

                print(
                    f"Selected Plan: "
                    f"{selected_plan.get('plan_name')}"
                )

                print(
                    "\n✅ Selected plan passed validation."
                )

                return selected_plan

        except ValueError:

            pass

        print(
            f"\nInvalid choice. "
            f"Please enter a number from 1 to "
            f"{len(valid_plans)}."
        )


# =========================================================
# SELECT HOTEL / ROOM / TRANSPORT / SEAT
# =========================================================

def _display_numbered_options(
    title,
    options,
    label_function
):

    """Display options and return the user's 1-based selection."""

    if (
        not isinstance(
            options,
            list
        )
        or not options
    ):

        print(
            f"\nNo {title.lower()} options are available."
        )

        return None

    print(
        "\n================================"
    )

    print(
        f"        {title.upper()}"
    )

    print(
        "================================"
    )

    for index, option in enumerate(
        options,
        start=1
    ):

        print(
            f"\n{index}. "
            f"{label_function(option)}"
        )

    while True:

        choice = input(
            f"\nSelect {title.lower()} "
            f"(1-{len(options)}): "
        ).strip()

        try:

            selected_index = (
                int(choice) - 1
            )

            if (
                0 <= selected_index
                < len(options)
            ):

                return options[
                    selected_index
                ]

        except ValueError:

            pass

        print(
            f"\nInvalid choice. Please enter a number "
            f"from 1 to {len(options)}."
        )


# =========================================================
# SELECT TRIP COMPONENTS
# =========================================================

def select_trip_components(
    selected_plan,
    coordinator_result,
    planner_result,
    validation_result
):

    """
    Complete Selection Agent flow after the user selects a plan.

    Flow:

        Plan
          ->
        Hotel
          ->
        Room
          ->
        Transport
          ->
        Seat
          ->
        Selection Agent
          ->
        Availability Agent
          ->
        Price / Booking Agent
    """

    if not isinstance(
        selected_plan,
        dict
    ):

        return {

            "status":
                "error",

            "message":
                "Invalid selected plan.",

            "selected_plan":
                None
        }

    # =====================================================
    # HOTEL OPTIONS
    # =====================================================

    hotel_data = coordinator_result.get(
        "hotel",
        {}
    )

    hotels = (
        hotel_data.get(
            "hotels",
            []
        )
        if isinstance(
            hotel_data,
            dict
        )
        else []
    )

    if not isinstance(
        hotels,
        list
    ):

        hotels = []

    def hotel_label(hotel):

        if not isinstance(
            hotel,
            dict
        ):

            return str(hotel)

        name = hotel.get(
            "name",
            "Unknown hotel"
        )

        price = hotel.get(
            "price_per_night"
        )

        rating = hotel.get(
            "rating"
        )

        return (
            f"{name} | "
            f"₹{price}/night | "
            f"Rating: {rating}"
        )

    selected_hotel = _display_numbered_options(
        "Hotel",
        hotels,
        hotel_label
    )

    if selected_hotel is None:

        return {

            "status":
                "error",

            "message":
                "No hotel could be selected.",

            "selected_plan":
                selected_plan
        }

    # =====================================================
    # ROOM OPTIONS
    # =====================================================

    room_types = (

        selected_hotel.get(
            "room_types",
            []
        )

        if isinstance(
            selected_hotel,
            dict
        )

        else []
    )

    if not isinstance(
        room_types,
        list
    ):

        room_types = []

    if room_types:

        def room_label(room):

            if isinstance(
                room,
                dict
            ):

                name = room.get(
                    "name",
                    room.get(
                        "type",
                        "Room"
                    )
                )

                price = room.get(
                    "price",
                    room.get(
                        "price_per_night"
                    )
                )

                if price is not None:

                    return (
                        f"{name} | "
                        f"₹{price}/night"
                    )

                return str(name)

            return str(room)

        selected_room = _display_numbered_options(
            "Room",
            room_types,
            room_label
        )

    else:

        existing_room = selected_plan.get(
            "room"
        )

        if existing_room not in [
            None,
            ""
        ]:

            selected_room = existing_room

            print(
                "\nRoom information is already defined "
                "in the selected plan."
            )

            print(
                f"Selected Room: "
                f"{selected_room}"
            )

        else:

            selected_room = "Standard Room"

            print(
                "\nNo separate room types were returned "
                "by the Hotel Agent."
            )

            print(
                "Room selection will use the hotel's "
                "available room allocation."
            )

            print(
                f"Selected Room: "
                f"{selected_room}"
            )

    # =====================================================
    # TRANSPORT OPTIONS
    # =====================================================

    transport_data = coordinator_result.get(
        "transport",
        {}
    )

    transport_options = (

        transport_data.get(
            "options",
            []
        )

        if isinstance(
            transport_data,
            dict
        )

        else []
    )

    if not isinstance(
        transport_options,
        list
    ):

        transport_options = []

    def transport_label(option):

        if not isinstance(
            option,
            dict
        ):

            return str(option)

        name = option.get(
            "name",
            "Transport"
        )

        transport_type = option.get(
            "transport_type",
            ""
        )

        departure = option.get(
            "departure",
            ""
        )

        arrival = option.get(
            "arrival",
            ""
        )

        price = option.get(
            "price",
            ""
        )

        seats = option.get(
            "seats",
            ""
        )

        return (

            f"{name} "
            f"({transport_type}) | "

            f"{departure}-{arrival} | "

            f"₹{price} | "

            f"Seats: {seats}"
        )

    selected_transport = _display_numbered_options(
        "Transport",
        transport_options,
        transport_label
    )

    if selected_transport is None:

        return {

            "status":
                "error",

            "message":
                "No transport could be selected.",

            "selected_plan":
                selected_plan,

            "selected_hotel":
                selected_hotel,

            "selected_room":
                selected_room
        }

    # =====================================================
    # SEAT SELECTION
    # =====================================================

    available_seats = (

        selected_transport.get(
            "seats",
            0
        )

        if isinstance(
            selected_transport,
            dict
        )

        else 0
    )

    try:

        available_seats = int(
            available_seats
        )

    except (
        TypeError,
        ValueError
    ):

        available_seats = 0

    travelers = (

        coordinator_result
        .get(
            "trip_details",
            {}
        )
        .get(
            "number_of_travelers",
            0
        )
    )

    try:

        travelers = int(
            travelers
        )

    except (
        TypeError,
        ValueError
    ):

        travelers = 0

    required_seats = max(
        travelers,
        1
    )

    if available_seats < required_seats:

        print(

            f"\n❌ This transport has only "
            f"{available_seats} seat(s), "
            f"but {required_seats} seat(s) "
            f"are required."
        )

        return {

            "status":
                "unavailable",

            "message":
                "Selected transport does not have enough seats.",

            "selected_plan":
                selected_plan,

            "selected_hotel":
                selected_hotel,

            "selected_room":
                selected_room,

            "selected_transport":
                selected_transport
        }

    print(
        "\n================================"
    )

    print(
        "          SEAT SELECTION"
    )

    print(
        "================================"
    )

    print(
        f"Required seats: "
        f"{required_seats}"
    )

    print(
        f"Available seats: "
        f"{available_seats}"
    )

    print(
        "\nSeats will be reserved for "
        "the number of travelers in the trip."
    )

    selected_seat = {

        "required_seats":
            required_seats,

        "available_seats":
            available_seats,

        "status":
            "selected"
    }

    # =====================================================
    # BUILD PLAN FOR AVAILABILITY CHECK
    # =====================================================

    availability_plan = dict(
        selected_plan
    )

    availability_plan["hotel"] = (
        selected_hotel.get(
            "name",
            ""
        )
    )

    availability_plan["transport"] = (
        selected_transport.get(
            "name",
            ""
        )
    )

    availability_plan["room"] = (
        selected_room
    )

    availability_plan["seat"] = (
        selected_seat
    )

    # =====================================================
    # SELECTION AGENT
    # =====================================================

    selection_result = selection_agent(

        planner_result=planner_result,

        validation_result=validation_result,

        selected_plan=selected_plan.get(
            "plan_name"
        ),

        selected_hotel=selected_hotel,

        selected_room=selected_room,

        selected_transport=selected_transport,

        selected_seat=selected_seat
    )

    if selection_result.get(
        "status"
    ) != "selected":

        print(
            "\n❌ Selection Agent rejected the selection."
        )

        print(
            selection_result.get(
                "message",
                "Selection failed."
            )
        )

        return selection_result

    # =====================================================
    # AVAILABILITY AGENT
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "       AVAILABILITY AGENT"
    )

    print(
        "================================"
    )

    print(
        "\nRe-checking hotel, room, transport "
        "and seat availability..."
    )

    availability_result = availability_agent(

        selected_plan=availability_plan,

        coordinator_result=coordinator_result
    )

    if availability_result.get(
        "status"
    ) != "available":

        print(
            "\n❌ Selected items are not currently available."
        )

        for error in availability_result.get(
            "errors",
            []
        ):

            print(
                f"- {error}"
            )

        return {

            "status":
                "unavailable",

            "message":
                availability_result.get(
                    "message",
                    "Selected items are not currently available."
                ),

            "selected_plan":
                availability_plan,

            "selection_result":
                selection_result,

            "availability_result":
                availability_result
        }

    print(
        "\nAvailability confirmed successfully. ✅"
    )

    # =====================================================
    # PRICE / BOOKING AGENT
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "       PRICE / BOOKING AGENT"
    )

    print(
        "================================"
    )

    print(
        "\nPreparing booking and calculating price..."
    )

    booking_result = booking_agent(

        selected_plan=availability_plan,

        availability_result=availability_result
    )

    if booking_result.get(
        "status"
    ) != "booking_ready":

        print(
            "\n❌ Booking preparation failed."
        )

        print(
            booking_result.get(
                "message",
                "Booking could not be prepared."
            )
        )

        return {

            "status":
                "booking_error",

            "message":
                booking_result.get(
                    "message",
                    "Booking preparation failed."
                ),

            "selected_plan":
                availability_plan,

            "selected_hotel":
                selected_hotel,

            "selected_room":
                selected_room,

            "selected_transport":
                selected_transport,

            "selected_seat":
                selected_seat,

            "selection_result":
                selection_result,

            "availability_result":
                availability_result,

            "booking_result":
                booking_result
        }

    print(
        "\nBooking preparation completed successfully. ✅"
    )

    # =====================================================
    # CONFIRMATION AGENT
    # =====================================================

    confirmation_result = confirmation_agent(
        selected_plan=availability_plan,
        booking_result=booking_result
    )

    if confirmation_result.get("status") != "confirmed":
        print(
            "\n❌ Confirmation Agent failed to generate confirmation."
        )

        return {
            "status": "confirmation_error",
            "message": confirmation_result.get(
                "message",
                "Confirmation failed."
            ),
            "selected_plan": availability_plan,
            "selected_hotel": selected_hotel,
            "selected_room": selected_room,
            "selected_transport": selected_transport,
            "selected_seat": selected_seat,
            "selection_result": selection_result,
            "availability_result": availability_result,
            "booking_result": booking_result,
            "confirmation_result": confirmation_result
        }

    return {
        "status": "confirmed",
        "message": (
            "Selection, availability, booking preparation, "
            "and confirmation completed successfully."
        ),
        "selected_plan": availability_plan,
        "selected_hotel": selected_hotel,
        "selected_room": selected_room,
        "selected_transport": selected_transport,
        "selected_seat": selected_seat,
        "selection_result": selection_result,
        "availability_result": availability_result,
        "booking_result": booking_result,
        "confirmation_result": confirmation_result
    }


# =========================================================
# GET PLAN FEEDBACK
# =========================================================

def get_plan_feedback():

    print(
        "\n================================"
    )

    print(
        "          PLAN REVIEW"
    )

    print(
        "================================"
    )

    print(
        "\nChatbot: Are you happy with the plan?"
    )

    print(
        "Chatbot: If you want any changes, tell me "
        "what you would like to change."
    )

    print(
        "Chatbot: You can also say 'yes' if everything is okay."
    )

    while True:

        feedback = input(
            "\nYou: "
        ).strip()

        if not feedback:

            print(
                "\nPlease enter your feedback."
            )

            continue

        lower_feedback = feedback.lower()

        if lower_feedback in [

            "yes",
            "yes.",
            "okay",
            "ok",
            "fine",
            "looks good",
            "perfect",
            "no changes",
            "no change",
            "everything is okay",
            "everything is fine"

        ]:

            return {

                "status":
                    "approved",

                "feedback":
                    ""
            }

        return {

            "status":
                "changes_requested",

            "feedback":
                feedback
        }


# =========================================================
# FULL CHATBOT FLOW
# =========================================================

def run_chatbot():

    print(
        "\n================================"
    )

    print(
        "          TOURISM CHATBOT"
    )

    print(
        "================================"
    )

    print(
        "\nHello! 👋 I will help you plan your trip."
    )

    print(
        "\nYou can describe your entire trip in one message."
    )

    print(
        "I will ask only for information that is missing."
    )

    trip_data = {}

    # =====================================================
    # COLLECT INFORMATION
    # =====================================================

    while True:

        user_message = input(
            "\nYou: "
        ).strip()

        if not user_message:

            print(
                "\nPlease enter your travel details."
            )

            continue

        result = chatbot_agent(

            user_message,

            trip_data
        )

        trip_data = result["trip_data"]

        if result["status"] == "collecting":

            print(
                f"\nChatbot: "
                f"{result['message']}"
            )

            continue

        break

    # =====================================================
    # TRIP SUMMARY
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "           TRIP SUMMARY"
    )

    print(
        "================================"
    )

    print(
        f"From: "
        f"{trip_data['from_location']}"
    )

    print(
        f"Destination: "
        f"{trip_data['destination']}"
    )

    print(
        f"Travel Date: "
        f"{trip_data['travel_date']}"
    )

    print(
        f"Duration: "
        f"{trip_data['duration']} days"
    )

    print(
        f"Travelers: "
        f"{trip_data['number_of_travelers']}"
    )

    print(
        f"Budget: "
        f"₹{trip_data['budget']}"
    )

    print(
        f"Preferences: "
        f"{trip_data['preferences']}"
    )

    print(
        f"Transport: "
        f"{trip_data['transport_preference']}"
    )

    print(
        f"Hotel: "
        f"{trip_data['hotel_preference']}"
    )

    print(
        f"Trip Type: "
        f"{trip_data['trip_type']}"
    )

    print(
        f"Special Requirements: "
        f"{trip_data['special_requirements']}"
    )

    # =====================================================
    # TRAVEL ORCHESTRATOR / COORDINATOR
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "      TRAVEL ORCHESTRATOR AGENT"
    )

    print(
        "================================"
    )

    print(
        "\nCalling specialist agents..."
    )

    coordinator_result = coordinator_agent(
        trip_data
    )

    # =====================================================
    # CHECK COORDINATOR ERRORS
    # =====================================================

    errors = coordinator_result.get(
        "errors",
        []
    )

    if errors:

        print(
            "\nSome specialist agents reported errors:"
        )

        for error in errors:

            print(
                f"- {error}"
            )

    else:

        print(
            "\nAll specialist agents completed successfully."
        )

    # =====================================================
    # PLANNER
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "          PLANNER AGENT"
    )

    print(
        "================================"
    )

    print(
        "\nGenerating 3 travel plans..."
    )

    planner_result = generate_travel_plans(

        trip_data,

        coordinator_result
    )

    # =====================================================
    # CHECK PLANS
    # =====================================================

    plans = planner_result.get(
        "plans",
        []
    )

    if len(plans) != 3:

        print(
            "\nPlanner did not return exactly 3 plans."
        )

        print(
            "\nPlanner response:"
        )

        print(
            json.dumps(
                planner_result,
                indent=4,
                ensure_ascii=False
            )
        )

        return

    # =====================================================
    # PLAN VALIDATION AGENT
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "      PLAN VALIDATION AGENT"
    )

    print(
        "================================"
    )

    print(
        "\nValidating all 3 travel plans..."
    )

    validation_result = plan_validation_agent(

        planner_result,

        trip_data,

        coordinator_result
    )

    print_validation_results(
        validation_result
    )

    # =====================================================
    # PLAN REVIEW / USER FEEDBACK
    # =====================================================

    feedback_result = get_plan_feedback()

    if feedback_result["status"] == "changes_requested":

        print(
            "\n================================"
        )

        print(
            "       CHANGES REQUESTED"
        )

        print(
            "================================"
        )

        user_feedback = feedback_result["feedback"]

        print(
            "\nUser Feedback:"
        )

        print(
            user_feedback
        )

        # =================================================
        # REPLANNER AGENT
        # =================================================

        print(
            "\n================================"
        )

        print(
            "          REPLANNER AGENT"
        )

        print(
            "================================"
        )

        print(
            "\nAnalyzing requested changes..."
        )

        replanner_result = replanner_agent(

            current_plan=planner_result,

            user_feedback=user_feedback,

            trip_details=trip_data
        )

        print(
            "\n================================"
        )

        print(
            "       REPLANNER RESULT"
        )

        print(
            "================================"
        )

        print(
            json.dumps(
                replanner_result,
                indent=4,
                ensure_ascii=False
            )
        )

        if replanner_result.get(
            "status"
        ) == "error":

            print(
                "\n❌ Replanner failed."
            )

            return {

                "status":
                    "replanner_error",

                "trip_data":
                    trip_data,

                "coordinator_result":
                    coordinator_result,

                "planner_result":
                    planner_result,

                "validation_result":
                    validation_result,

                "feedback":
                    user_feedback,

                "replanner_result":
                    replanner_result
            }

        if replanner_result.get(
            "status"
        ) == "no_changes":

            print(
                "\nNo actual changes were detected."
            )

            return {

                "status":
                    "no_changes",

                "trip_data":
                    trip_data,

                "coordinator_result":
                    coordinator_result,

                "planner_result":
                    planner_result,

                "validation_result":
                    validation_result,

                "feedback":
                    user_feedback,

                "replanner_result":
                    replanner_result
            }

        print(
            "\nReplanner analysis completed. ✅"
        )

        # =================================================
        # UPDATE TRIP REQUIREMENTS
        # =================================================

        updated_requirements = replanner_result.get(
            "updated_requirements",
            {}
        )

        if isinstance(
            updated_requirements,
            dict
        ):

            trip_data.update(
                updated_requirements
            )

        # =================================================
        # COORDINATOR TASKS
        # =================================================

        coordinator_tasks = replanner_result.get(
            "coordinator_tasks",
            []
        )

        print(
            "\n================================"
        )

        print(
            "   REPLANNING COORDINATOR"
        )

        print(
            "================================"
        )

        print(
            "\nRunning only the requested specialist agents..."
        )

        refreshed_coordinator_result = coordinator_agent(

            trip_data,

            coordinator_tasks=coordinator_tasks,

            previous_result=coordinator_result
        )

        # =================================================
        # MERGE OLD + REFRESHED SPECIALIST RESULTS
        # =================================================

        merged_coordinator_result = dict(
            coordinator_result
        )

        if isinstance(
            refreshed_coordinator_result,
            dict
        ):

            for key in [

                "destination",
                "weather",
                "traffic_route",
                "hotel",
                "transport"

            ]:

                refreshed_value = (
                    refreshed_coordinator_result.get(
                        key
                    )
                )

                if refreshed_value not in [
                    None,
                    {},
                    []
                ]:

                    merged_coordinator_result[key] = (
                        refreshed_value
                    )

            merged_coordinator_result["trip_details"] = (
                trip_data
            )

            merged_coordinator_result["errors"] = (
                refreshed_coordinator_result.get(
                    "errors",
                    []
                )
            )

            merged_coordinator_result["replanning"] = (
                refreshed_coordinator_result.get(
                    "replanning",
                    {}
                )
            )

            merged_coordinator_result["executed_tasks"] = (
                refreshed_coordinator_result.get(
                    "executed_tasks",
                    []
                )
            )

        refreshed_errors = (
            merged_coordinator_result.get(
                "errors",
                []
            )
        )

        if refreshed_errors:

            print(
                "\n❌ Replanning specialist agents reported errors:"
            )

            for error in refreshed_errors:

                print(
                    f"- {error}"
                )

            return {

                "status":
                    "coordinator_error",

                "trip_data":
                    trip_data,

                "coordinator_result":
                    merged_coordinator_result,

                "planner_result":
                    planner_result,

                "validation_result":
                    validation_result,

                "feedback":
                    user_feedback,

                "replanner_result":
                    replanner_result
            }

        print(
            "\nReplanning specialist agents completed successfully. ✅"
        )

        # =================================================
        # REVISED PLAN GENERATOR
        # =================================================

        print(
            "\n================================"
        )

        print(
            "     REVISED PLAN GENERATOR"
        )

        print(
            "================================"
        )

        print(
            "\nRebuilding the travel plans..."
        )

        revised_plans = []

        for current_plan in planner_result.get(
            "plans",
            []
        ):

            revised_result = revised_plan_agent(

                current_plan=current_plan,

                user_feedback=user_feedback,

                replanner_result=replanner_result,

                specialist_results=merged_coordinator_result
            )

            if revised_result.get(
                "status"
            ) == "error":

                print(
                    "\n❌ Revised Plan Generator failed."
                )

                return {

                    "status":
                        "revised_plan_error",

                    "trip_data":
                        trip_data,

                    "coordinator_result":
                        merged_coordinator_result,

                    "planner_result":
                        planner_result,

                    "validation_result":
                        validation_result,

                    "feedback":
                        user_feedback,

                    "replanner_result":
                        replanner_result,

                    "revised_plan_result":
                        revised_result
                }

            revised_plan = revised_result.get(
                "revised_plan"
            )

            if not isinstance(
                revised_plan,
                dict
            ):

                print(
                    "\n❌ Revised Plan Generator returned an invalid plan."
                )

                return {

                    "status":
                        "revised_plan_error",

                    "trip_data":
                        trip_data,

                    "coordinator_result":
                        merged_coordinator_result,

                    "planner_result":
                        planner_result,

                    "validation_result":
                        validation_result,

                    "feedback":
                        user_feedback,

                    "replanner_result":
                        replanner_result,

                    "revised_plan_result":
                        revised_result
                }

            revised_plans.append(
                revised_plan
            )

        revised_planner_result = dict(
            planner_result
        )

        revised_planner_result["plans"] = (
            revised_plans
        )

        revised_planner_result["replanning"] = {

            "user_feedback":
                user_feedback,

            "replanner_result":
                replanner_result,

            "updated_requirements":
                updated_requirements,

            "coordinator_tasks":
                coordinator_tasks
        }

        print(
            "\nAll 3 travel plans revised successfully. ✅"
        )

        # =================================================
        # RE-VALIDATE REVISED PLANS
        # =================================================

        print(
            "\n================================"
        )

        print(
            "   PLAN VALIDATION AGENT"
        )

        print(
            "================================"
        )

        print(
            "\nValidating the revised travel plans..."
        )

        revised_validation_result = plan_validation_agent(

            revised_planner_result,

            trip_data,

            merged_coordinator_result
        )

        print_validation_results(
            revised_validation_result
        )

        # =================================================
        # RETURN UPDATED FLOW
        # =================================================

        print(
            "\n================================"
        )

        print(
            "       REPLANNING COMPLETE"
        )

        print(
            "================================"
        )

        print(
            "\nUpdated travel plans are ready. ✅"
        )

        # =================================================
        # PLAN SELECTION AFTER REPLANNING
        # =================================================

        print(
            "\n================================"
        )

        print(
            "          PLAN SELECTION"
        )

        print(
            "================================"
        )

        print(
            "\nOnly validated plans can be selected."
        )

        selected_plan = select_plan(
            revised_planner_result,
            revised_validation_result
        )

        if selected_plan is None:

            return {

                "status":
                    "replanned",

                "trip_data":
                    trip_data,

                "coordinator_result":
                    merged_coordinator_result,

                "planner_result":
                    revised_planner_result,

                "validation_result":
                    revised_validation_result,

                "feedback":
                    user_feedback,

                "replanner_result":
                    replanner_result,

                "revised_plan_result": {

                    "status":
                        "revised",

                    "plans":
                        revised_plans
                }
            }

        print(
            "\nSelected updated plan successfully. ✅"
        )

        # =================================================
        # SELECTION + AVAILABILITY + BOOKING
        # =================================================

        selection_flow_result = select_trip_components(

            selected_plan=selected_plan,

            coordinator_result=merged_coordinator_result,

            planner_result=revised_planner_result,

            validation_result=revised_validation_result
        )

        if selection_flow_result.get(
            "status"
        ) not in ["confirmed", "ready_for_payment"]:

            return {
                "status": selection_flow_result.get(
                    "status",
                    "selection_error"
                ),
                "trip_data": trip_data,
                "coordinator_result": merged_coordinator_result,
                "planner_result": revised_planner_result,
                "validation_result": revised_validation_result,
                "feedback": user_feedback,
                "replanner_result": replanner_result,
                "revised_plan_result": {
                    "status": "revised",
                    "plans": revised_plans
                },
                "selected_plan": selected_plan,
                "selection_result": selection_flow_result
            }

        conf_res = selection_flow_result.get("confirmation_result", {})
        conf_data = conf_res.get("confirmation", {})

        print("\n================================")
        print("    COMPLETE TRAVEL SUMMARY")
        print("================================")

        if conf_data:
            b_status = str(conf_data.get('booking_status', 'CONFIRMED'))
            if "(Demo)" not in b_status:
                b_status += " (Demo)"
            p_status = str(conf_data.get('payment_status', 'PENDING (Demo)'))
            if "(Demo)" not in p_status:
                p_status += " (Demo)"

            print(f"\nBooking ID     : {conf_data.get('booking_id')}")
            print(f"Booking Status : {b_status}")
            print(f"Payment Status : {p_status}")
            print(f"Selected Plan  : {conf_data.get('plan_name')}")
            h_conf = conf_data.get("hotel_confirmation", {})
            print(f"Hotel          : {h_conf.get('hotel_name')} ({h_conf.get('rooms')} rooms)")
            t_ticket = conf_data.get("transport_ticket", {})
            print(f"Transport      : {t_ticket.get('transport_name')} ({t_ticket.get('seats')} seats)")
            print(f"Total Amount   : {conf_data.get('total_price')}")

        print("\n================================")
        print("      TRAVEL FLOW COMPLETE 🎉")
        print("================================")

        return {
            "status": "confirmed",
            "trip_data": trip_data,
            "coordinator_result": merged_coordinator_result,
            "planner_result": revised_planner_result,
            "validation_result": revised_validation_result,
            "feedback": user_feedback,
            "replanner_result": replanner_result,
            "revised_plan_result": {
                "status": "revised",
                "plans": revised_plans
            },
            "selected_plan": selection_flow_result.get("selected_plan"),
            "selection_result": selection_flow_result.get("selection_result"),
            "availability_result": selection_flow_result.get("availability_result"),
            "booking_result": selection_flow_result.get("booking_result"),
            "confirmation_result": conf_res
        }

    # =====================================================
    # APPROVED PLAN
    # =====================================================

    print(
        "\nPlan approved by user. ✅"
    )

    # =====================================================
    # PLAN SELECTION
    # =====================================================

    print(
        "\n================================"
    )

    print(
        "          PLAN SELECTION"
    )

    print(
        "================================"
    )

    print(
        "\nOnly validated plans can be selected."
    )

    selected_plan = select_plan(
        planner_result,
        validation_result
    )

    if selected_plan is None:

        return

    # =====================================================
    # SELECTION + AVAILABILITY + BOOKING
    # =====================================================

    selection_flow_result = select_trip_components(

        selected_plan=selected_plan,

        coordinator_result=coordinator_result,

        planner_result=planner_result,

        validation_result=validation_result
    )

    if selection_flow_result.get(
        "status"
    ) not in ["confirmed", "ready_for_payment"]:

        return {

            "status":
                selection_flow_result.get(
                    "status",
                    "selection_error"
                ),

            "trip_data":
                trip_data,

            "coordinator_result":
                coordinator_result,

            "planner_result":
                planner_result,

            "validation_result":
                validation_result,

            "selected_plan":
                selected_plan,

            "selection_result":
                selection_flow_result
        }

    conf_res = selection_flow_result.get("confirmation_result", {})
    conf_data = conf_res.get("confirmation", {})

    print("\n================================")
    print("    COMPLETE TRAVEL SUMMARY")
    print("================================")

    if conf_data:
        b_status = str(conf_data.get('booking_status', 'CONFIRMED'))
        if "(Demo)" not in b_status:
            b_status += " (Demo)"
        p_status = str(conf_data.get('payment_status', 'PENDING (Demo)'))
        if "(Demo)" not in p_status:
            p_status += " (Demo)"

        print(f"\nBooking ID     : {conf_data.get('booking_id')}")
        print(f"Booking Status : {b_status}")
        print(f"Payment Status : {p_status}")
        print(f"Selected Plan  : {conf_data.get('plan_name')}")
        h_conf = conf_data.get("hotel_confirmation", {})
        print(f"Hotel          : {h_conf.get('hotel_name')} ({h_conf.get('rooms')} rooms)")
        t_ticket = conf_data.get("transport_ticket", {})
        print(f"Transport      : {t_ticket.get('transport_name')} ({t_ticket.get('seats')} seats)")
        print(f"Total Amount   : {conf_data.get('total_price')}")

    print("\n================================")
    print("      TRAVEL FLOW COMPLETE 🎉")
    print("================================")

    return {

        "status":
            "confirmed",

        "trip_data":
            trip_data,

        "coordinator_result":
            coordinator_result,

        "planner_result":
            planner_result,

        "validation_result":
            validation_result,

        "selected_plan":
            selection_flow_result.get("selected_plan"),

        "selection_result":
            selection_flow_result.get("selection_result"),

        "availability_result":
            selection_flow_result.get("availability_result"),

        "booking_result":
            selection_flow_result.get("booking_result"),

        "confirmation_result":
            conf_res
    }


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    run_chatbot()

