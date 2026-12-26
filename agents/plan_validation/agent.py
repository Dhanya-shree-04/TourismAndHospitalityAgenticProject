import re

from .schema import (
    ValidationCheck,
    PlanValidationResult,
    AllPlansValidationResult
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def extract_rupees(text):
    """
    Extract the first rupee amount from text.

    Examples:
    '₹8,100' -> 8100
    '₹15,000' -> 15000
    '15000' -> 15000
    """

    if text is None:
        return 0

    text = str(text).strip()

    # First try ₹ amounts
    match = re.search(r"₹\s*([\d,]+)", text)

    if match:
        return int(match.group(1).replace(",", ""))

    # Then try plain numbers
    match = re.search(r"\b\d[\d,]*\b", text)

    if match:
        return int(match.group(0).replace(",", ""))

    return 0


def extract_number(text, keyword):
    """
    Extract a number near a keyword.

    Examples:
    '3 nights' -> 3
    '5 rooms' -> 5
    '23 seats' -> 23
    """

    if not text:
        return 0

    pattern = rf"(\d+)\s*{keyword}"

    match = re.search(
        pattern,
        str(text),
        re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    return 0


# =========================================================
# HOTEL NAME EXTRACTION
# =========================================================

def extract_hotel_name(hotel_text, specialist_results=None):
    """
    Extract the real hotel name from the planner hotel text.

    Example:

    Planner:
    'Accord Highland Ooty, ₹5,500 per night, 4.5 rating'

    Hotel Agent:
    'Accord Highland Ooty'

    Result:
    'Accord Highland Ooty'
    """

    if not hotel_text:
        return ""

    hotel_text = str(hotel_text).strip()

    # -----------------------------------------------------
    # BEST METHOD:
    # Match a known Hotel Agent hotel name inside planner text
    # -----------------------------------------------------

    if specialist_results:

        hotel_data = specialist_results.get(
            "hotel",
            {}
        )

        hotels = hotel_data.get(
            "hotels",
            []
        )

        for hotel in hotels:

            official_name = str(
                hotel.get("name", "")
            ).strip()

            if not official_name:
                continue

            if official_name.lower() in hotel_text.lower():

                return official_name

    # -----------------------------------------------------
    # FALLBACK
    # -----------------------------------------------------

    # Remove common extra information
    hotel_text = re.split(
        r",\s*₹|,\s*rs\.?|,\s*rating|,\s*price",
        hotel_text,
        flags=re.IGNORECASE
    )[0]

    separators = [
        "–",
        "—",
        " - "
    ]

    for separator in separators:

        if separator in hotel_text:

            return hotel_text.split(
                separator,
                1
            )[0].strip()

    return hotel_text.strip()


# =========================================================
# TRANSPORT NAME EXTRACTION
# =========================================================

def extract_transport_name(
    transport_text,
    specialist_results=None
):
    """
    Extract the real transport name from planner text.

    Example:

    Planner:
    'TNSTC Express Bus, 08:00 AM departure, 02:30 PM arrival, ₹450 per person'

    Transport Agent:
    'TNSTC Express'

    Result:
    'TNSTC Express'
    """

    if not transport_text:
        return ""

    transport_text = str(
        transport_text
    ).strip()

    # -----------------------------------------------------
    # BEST METHOD:
    # Match a known Transport Agent option
    # -----------------------------------------------------

    if specialist_results:

        transport_data = specialist_results.get(
            "transport",
            {}
        )

        options = transport_data.get(
            "options",
            []
        )

        for transport in options:

            official_name = str(
                transport.get("name", "")
            ).strip()

            if not official_name:
                continue

            if official_name.lower() in transport_text.lower():

                return official_name

    # -----------------------------------------------------
    # FALLBACK
    # -----------------------------------------------------

    transport_text = re.split(
        r",\s*(?=\d{1,2}:\d{2})|,\s*₹|,\s*rs\.?|,\s*departure|,\s*arrival",
        transport_text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    separators = [
        "–",
        "—",
        " - "
    ]

    for separator in separators:

        if separator in transport_text:

            return transport_text.split(
                separator,
                1
            )[0].strip()

    # Remove trailing Bus / Train / Flight only if needed
    cleaned = transport_text.strip()

    return cleaned


# =========================================================
# FIND HOTEL
# =========================================================

def find_hotel(
    hotel_name,
    specialist_results,
    original_hotel_text=""
):
    """
    Find selected hotel inside Hotel Agent result.

    Matching is case-insensitive and also supports
    hotel name appearing inside the original planner text.
    """

    hotel_data = specialist_results.get(
        "hotel",
        {}
    )

    hotels = hotel_data.get(
        "hotels",
        []
    )

    search_text = str(
        original_hotel_text or hotel_name
    ).strip().lower()

    for hotel in hotels:

        name = str(
            hotel.get("name", "")
        ).strip()

        if not name:
            continue

        name_lower = name.lower()

        # Exact match
        if name_lower == hotel_name.lower().strip():

            return hotel

        # Hotel Agent name exists inside planner text
        if name_lower in search_text:

            return hotel

    return None


# =========================================================
# FIND TRANSPORT
# =========================================================

def find_transport(
    transport_name,
    specialist_results,
    original_transport_text=""
):
    """
    Find selected transport inside Transport Agent result.
    """

    transport_data = specialist_results.get(
        "transport",
        {}
    )

    options = transport_data.get(
        "options",
        []
    )

    search_text = str(
        original_transport_text or transport_name
    ).strip().lower()

    for transport in options:

        possible_names = [
            transport.get("name", ""),
            transport.get("operator", ""),
            transport.get("type", "")
        ]

        for name in possible_names:

            name = str(name).strip()

            if not name:
                continue

            name_lower = name.lower()

            # Exact match
            if name_lower == transport_name.lower().strip():

                return transport

            # Transport Agent name exists inside planner text
            if name_lower in search_text:

                return transport

            # Planner name exists inside agent name
            if transport_name.lower().strip() in name_lower:

                return transport

    return None


# =========================================================
# BUDGET VALIDATION
# =========================================================

def validate_budget(plan, trip_details):

    checks = []
    errors = []
    warnings = []

    # -----------------------------------------------------
    # PLAN BUDGET
    # -----------------------------------------------------

    plan_budget = extract_rupees(
        plan.get(
            "estimated_budget",
            ""
        )
    )

    # -----------------------------------------------------
    # USER BUDGET
    # -----------------------------------------------------

    user_budget = trip_details.get(
        "budget",
        0
    )

    user_budget = extract_rupees(
        user_budget
    )

    # -----------------------------------------------------
    # BUDGET MISSING
    # -----------------------------------------------------

    if not user_budget:

        checks.append(
            ValidationCheck(
                check_name="Budget",
                status="WARNING",
                message="User budget could not be determined."
            )
        )

        warnings.append(
            "User budget could not be determined."
        )

        return checks, errors, warnings

    # -----------------------------------------------------
    # PLAN BUDGET MISSING
    # -----------------------------------------------------

    if not plan_budget:

        checks.append(
            ValidationCheck(
                check_name="Budget",
                status="WARNING",
                message="Plan estimated budget could not be determined."
            )
        )

        warnings.append(
            "Plan estimated budget could not be determined."
        )

        return checks, errors, warnings

    # -----------------------------------------------------
    # VALIDATE
    # -----------------------------------------------------

    if plan_budget <= user_budget:

        checks.append(
            ValidationCheck(
                check_name="Budget",
                status="PASS",
                message=(
                    f"Plan budget ₹{plan_budget:,} is within "
                    f"user budget ₹{user_budget:,}."
                )
            )
        )

    else:

        message = (
            f"Plan budget ₹{plan_budget:,} exceeds "
            f"user budget ₹{user_budget:,}."
        )

        checks.append(
            ValidationCheck(
                check_name="Budget",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    return checks, errors, warnings


# =========================================================
# HOTEL VALIDATION
# =========================================================

def validate_hotel(
    plan,
    trip_details,
    specialist_results
):

    checks = []
    errors = []
    warnings = []

    hotel_text = plan.get(
        "hotel",
        ""
    )

    # -----------------------------------------------------
    # EXTRACT REAL HOTEL NAME
    # -----------------------------------------------------

    hotel_name = extract_hotel_name(
        hotel_text,
        specialist_results
    )

    # -----------------------------------------------------
    # FIND HOTEL
    # -----------------------------------------------------

    hotel = find_hotel(
        hotel_name,
        specialist_results,
        hotel_text
    )

    if not hotel:

        message = (
            f"Hotel '{hotel_name}' was not found "
            f"in Hotel Agent results."
        )

        checks.append(
            ValidationCheck(
                check_name="Hotel availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

        return checks, errors, warnings

    # -----------------------------------------------------
    # HOTEL AVAILABILITY
    # -----------------------------------------------------

    available_rooms = hotel.get(
        "available_rooms",
        hotel.get(
            "rooms",
            0
        )
    )

    try:
        available_rooms = int(
            available_rooms
        )
    except:
        available_rooms = 0

    if available_rooms > 0:

        checks.append(
            ValidationCheck(
                check_name="Hotel availability",
                status="PASS",
                message=(
                    f"{hotel_name} is available "
                    f"with {available_rooms} room(s)."
                )
            )
        )

    else:

        message = (
            f"{hotel_name} has no available rooms."
        )

        checks.append(
            ValidationCheck(
                check_name="Hotel availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    # -----------------------------------------------------
    # ROOM REQUIREMENT
    # -----------------------------------------------------

    travelers = trip_details.get(
        "number_of_travelers",
        1
    )

    try:
        travelers = int(
            travelers
        )
    except:
        travelers = 1

    # Demo assumption:
    # Maximum 2 travelers per room.
    rooms_required = (
        travelers + 1
    ) // 2

    if available_rooms >= rooms_required:

        checks.append(
            ValidationCheck(
                check_name="Room availability",
                status="PASS",
                message=(
                    f"{available_rooms} room(s) available. "
                    f"{rooms_required} room(s) required for "
                    f"{travelers} traveler(s), assuming "
                    f"2 travelers per room."
                )
            )
        )

    else:

        message = (
            f"Only {available_rooms} room(s) available, "
            f"but {rooms_required} room(s) are required "
            f"for {travelers} travelers."
        )

        checks.append(
            ValidationCheck(
                check_name="Room availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    return checks, errors, warnings


# =========================================================
# TRANSPORT VALIDATION
# =========================================================

def validate_transport(
    plan,
    trip_details,
    specialist_results
):

    checks = []
    errors = []
    warnings = []

    transport_text = plan.get(
        "transport",
        ""
    )

    # -----------------------------------------------------
    # EXTRACT REAL TRANSPORT NAME
    # -----------------------------------------------------

    transport_name = extract_transport_name(
        transport_text,
        specialist_results
    )

    # -----------------------------------------------------
    # FIND TRANSPORT
    # -----------------------------------------------------

    transport = find_transport(
        transport_name,
        specialist_results,
        transport_text
    )

    if not transport:

        message = (
            f"Transport '{transport_name}' was not found "
            f"in Transport Agent results."
        )

        checks.append(
            ValidationCheck(
                check_name="Transport availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

        return checks, errors, warnings

    # -----------------------------------------------------
    # TRANSPORT AVAILABILITY
    # -----------------------------------------------------

    sufficient = transport.get(
        "sufficient_seats",
        transport.get(
            "sufficient",
            True
        )
    )

    if sufficient:

        checks.append(
            ValidationCheck(
                check_name="Transport availability",
                status="PASS",
                message=(
                    f"{transport_name} is available."
                )
            )
        )

    else:

        message = (
            f"{transport_name} does not have "
            f"sufficient availability."
        )

        checks.append(
            ValidationCheck(
                check_name="Transport availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    # -----------------------------------------------------
    # SEAT AVAILABILITY
    # -----------------------------------------------------

    travelers = trip_details.get(
        "number_of_travelers",
        1
    )

    try:
        travelers = int(
            travelers
        )
    except:
        travelers = 1

    available_seats = transport.get(
        "available_seats",
        transport.get(
            "seats",
            0
        )
    )

    try:
        available_seats = int(
            available_seats
        )
    except:
        available_seats = 0

    if available_seats >= travelers:

        checks.append(
            ValidationCheck(
                check_name="Seat availability",
                status="PASS",
                message=(
                    f"{available_seats} seat(s) available "
                    f"for {travelers} traveler(s)."
                )
            )
        )

    else:

        message = (
            f"Only {available_seats} seat(s) available "
            f"for {travelers} traveler(s)."
        )

        checks.append(
            ValidationCheck(
                check_name="Seat availability",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    return checks, errors, warnings


# =========================================================
# ROUTE VALIDATION
# =========================================================

def validate_route(specialist_results):

    checks = []
    errors = []
    warnings = []

    traffic_data = specialist_results.get(
        "traffic_route",
        {}
    )

    routes = traffic_data.get(
        "routes",
        []
    )

    if routes:

        checks.append(
            ValidationCheck(
                check_name="Route feasibility",
                status="PASS",
                message=(
                    f"{len(routes)} route option(s) available."
                )
            )
        )

    else:

        message = (
            "No route was found between "
            "the travel locations."
        )

        checks.append(
            ValidationCheck(
                check_name="Route feasibility",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    return checks, errors, warnings


# =========================================================
# WEATHER VALIDATION
# =========================================================

def validate_weather(specialist_results):

    checks = []
    errors = []
    warnings = []

    weather_data = specialist_results.get(
        "weather",
        {}
    )

    alerts = weather_data.get(
        "alerts",
        []
    )

    if not alerts:

        checks.append(
            ValidationCheck(
                check_name="Weather compatibility",
                status="PASS",
                message="No weather alerts were reported."
            )
        )

    else:

        message = (
            f"{len(alerts)} weather alert(s) reported."
        )

        checks.append(
            ValidationCheck(
                check_name="Weather compatibility",
                status="WARNING",
                message=message
            )
        )

        warnings.append(message)

    return checks, errors, warnings


# =========================================================
# ITINERARY VALIDATION
# =========================================================

def validate_itinerary(
    plan,
    trip_details
):

    checks = []
    errors = []
    warnings = []

    duration = trip_details.get(
        "duration",
        0
    )

    try:
        duration = int(
            duration
        )
    except:
        duration = 0

    itinerary = plan.get(
        "itinerary",
        []
    )

    if not itinerary:

        checks.append(
            ValidationCheck(
                check_name="Itinerary duration",
                status="WARNING",
                message="No itinerary details were provided."
            )
        )

        warnings.append(
            "No itinerary details were provided."
        )

        return checks, errors, warnings

    if duration and len(itinerary) == duration:

        checks.append(
            ValidationCheck(
                check_name="Itinerary duration",
                status="PASS",
                message=(
                    f"Itinerary contains {len(itinerary)} day(s), "
                    f"matching the {duration}-day trip."
                )
            )
        )

    elif duration:

        message = (
            f"Itinerary contains {len(itinerary)} day(s), "
            f"but trip duration is {duration} day(s)."
        )

        checks.append(
            ValidationCheck(
                check_name="Itinerary duration",
                status="FAIL",
                message=message
            )
        )

        errors.append(message)

    else:

        checks.append(
            ValidationCheck(
                check_name="Itinerary duration",
                status="WARNING",
                message="Trip duration could not be determined."
            )
        )

        warnings.append(
            "Trip duration could not be determined."
        )

    return checks, errors, warnings


# =========================================================
# MAIN VALIDATION FUNCTION
# =========================================================

def validate_single_plan(
    plan,
    trip_details,
    specialist_results
):

    plan_name = plan.get(
        "plan_name",
        "Unnamed Plan"
    )

    all_checks = []
    all_errors = []
    all_warnings = []

    # -----------------------------------------------------
    # BUDGET
    # -----------------------------------------------------

    checks, errors, warnings = validate_budget(
        plan,
        trip_details
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # HOTEL
    # -----------------------------------------------------

    checks, errors, warnings = validate_hotel(
        plan,
        trip_details,
        specialist_results
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # TRANSPORT
    # -----------------------------------------------------

    checks, errors, warnings = validate_transport(
        plan,
        trip_details,
        specialist_results
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # ROUTE
    # -----------------------------------------------------

    checks, errors, warnings = validate_route(
        specialist_results
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # WEATHER
    # -----------------------------------------------------

    checks, errors, warnings = validate_weather(
        specialist_results
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # ITINERARY
    # -----------------------------------------------------

    checks, errors, warnings = validate_itinerary(
        plan,
        trip_details
    )

    all_checks.extend(checks)
    all_errors.extend(errors)
    all_warnings.extend(warnings)

    # -----------------------------------------------------
    # FINAL STATUS
    # -----------------------------------------------------

    valid = len(all_errors) == 0

    return PlanValidationResult(
        plan_name=plan_name,
        valid=valid,
        checks=all_checks,
        errors=all_errors,
        warnings=all_warnings
    )


# =========================================================
# VALIDATE ALL PLANS
# =========================================================

def plan_validation_agent(
    planner_result,
    trip_details,
    specialist_results
):

    # -----------------------------------------------------
    # IMPORTANT:
    # Planner already contains trip_details.
    #
    # If the separately supplied trip_details is missing
    # budget/travelers/duration, use planner_result data.
    # -----------------------------------------------------

    planner_trip_details = planner_result.get(
        "trip_details",
        {}
    )

    if not isinstance(trip_details, dict):
        trip_details = {}

    merged_trip_details = dict(
        planner_trip_details
    )

    # Values explicitly supplied to this function
    # take priority.
    merged_trip_details.update(
        trip_details
    )

    # -----------------------------------------------------
    # PLANS
    # -----------------------------------------------------

    plans = planner_result.get(
        "plans",
        []
    )

    validation_results = []

    for plan in plans:

        result = validate_single_plan(
            plan,
            merged_trip_details,
            specialist_results
        )

        validation_results.append(
            result
        )

    return AllPlansValidationResult(
        validation_results=validation_results
    )


# =========================================================
# PRINT VALIDATION RESULTS
# =========================================================

def print_validation_results(
    validation_result
):

    print("\n")
    print("=" * 70)
    print("PLAN VALIDATION RESULTS")
    print("=" * 70)

    for result in validation_result.validation_results:

        print("\n")
        print("-" * 70)
        print(f"PLAN: {result.plan_name}")
        print("-" * 70)

        if result.valid:
            print("STATUS: VALID")
        else:
            print("STATUS: INVALID")

        print("\nCHECKS:")

        for check in result.checks:

            print(
                f"  [{check.status}] "
                f"{check.check_name}: "
                f"{check.message}"
            )

        if result.errors:

            print("\nERRORS:")

            for error in result.errors:

                print(
                    f"  ❌ {error}"
                )

        if result.warnings:

            print("\nWARNINGS:")

            for warning in result.warnings:

                print(
                    f"  ⚠️ {warning}"
                )

    print("\n")
    print("=" * 70)
    print("PLAN VALIDATION FINISHED")
    print("=" * 70)