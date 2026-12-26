# =========================================================
# REPLANNER AGENT
# =========================================================

import os
import json
import re

from dotenv import load_dotenv
from groq import Groq

from .prompt import REPLANNER_PROMPT
from .schema import ReplanResult


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY_1")
)


# =========================================================
# SIMPLE TRANSPORT CHANGE DETECTOR
# =========================================================

def detect_simple_transport_change(user_feedback):
    """
    Detects simple transport changes locally.

    Examples:
        switch bus to train
        change bus to train
        I want train instead of bus
        change my transport to train
        switch to train
        I prefer train

    These simple requests do NOT call Groq.
    """

    text = user_feedback.strip().lower()

    transport_types = [
        "bus",
        "train",
        "flight",
        "car",
        "bike"
    ]

    detected_transport = None
    old_transport = None

    # -----------------------------------------------------
    # Pattern 1
    # switch bus to train
    # change bus to train
    # -----------------------------------------------------

    pattern_1 = re.search(
        r"\b(?:switch|change)\s+(?:from\s+)?"
        r"(bus|train|flight|car|bike)\s+"
        r"(?:to|into)\s+"
        r"(bus|train|flight|car|bike)\b",
        text
    )

    if pattern_1:

        old_transport = pattern_1.group(1)
        detected_transport = pattern_1.group(2)

    # -----------------------------------------------------
    # Pattern 2
    # switch to train
    # change to train
    # switch my transport to train
    # -----------------------------------------------------

    if not detected_transport:

        pattern_2 = re.search(
            r"\b(?:switch|change)\s+"
            r"(?:my\s+)?(?:transport\s+)?"
            r"(?:to|into)\s+"
            r"(bus|train|flight|car|bike)\b",
            text
        )

        if pattern_2:

            detected_transport = pattern_2.group(1)

    # -----------------------------------------------------
    # Pattern 3
    # I want train instead of bus
    # I prefer train instead of bus
    # -----------------------------------------------------

    if not detected_transport:

        pattern_3 = re.search(
            r"\b(?:want|prefer)\s+"
            r"(bus|train|flight|car|bike)"
            r"\s+(?:instead\s+of|rather\s+than)\s+"
            r"(bus|train|flight|car|bike)\b",
            text
        )

        if pattern_3:

            detected_transport = pattern_3.group(1)
            old_transport = pattern_3.group(2)

    # -----------------------------------------------------
    # Pattern 4
    # train instead of bus
    # change my bus to train
    # -----------------------------------------------------

    if not detected_transport:

        pattern_4 = re.search(
            r"\b(bus|train|flight|car|bike)\s+"
            r"instead\s+of\s+"
            r"(bus|train|flight|car|bike)\b",
            text
        )

        if pattern_4:

            detected_transport = pattern_4.group(1)
            old_transport = pattern_4.group(2)

    # -----------------------------------------------------
    # Pattern 5
    # "train please"
    # "I prefer train"
    # -----------------------------------------------------

    if not detected_transport:

        for transport in transport_types:

            if re.search(
                rf"\b(?:prefer|want)\s+{transport}\b",
                text
            ):

                detected_transport = transport
                break

    # -----------------------------------------------------
    # No simple transport change
    # -----------------------------------------------------

    if not detected_transport:

        return None

    # -----------------------------------------------------
    # Create structured result
    # -----------------------------------------------------

    if old_transport:

        message = (
            f"User requested to switch from "
            f"{old_transport} to {detected_transport}."
        )

        request_text = (
            f"switch {old_transport} to "
            f"{detected_transport}"
        )

    else:

        message = (
            f"User requested {detected_transport} "
            f"transport."
        )

        request_text = (
            f"change transport to "
            f"{detected_transport}"
        )

    unchanged_items = [
        "Hotel",
        "Places",
        "Day 1 itinerary",
        "Day 2 itinerary",
        "Day 3 itinerary",
        "Day 4 itinerary",
        "Day 5 itinerary",
        "Trip duration",
        "Number of travelers",
        "Budget",
        "Preferences",
        "Special requirements"
    ]

    coordinator_tasks = [
        {
            "agent": "transport",
            "task": (
                f"Find {detected_transport} options "
                f"for the trip that fit the user's "
                f"budget and schedule preferences."
            )
        }
    ]

    return {
        "status": "changes_detected",
        "message": message,

        "changes_detected": [
            {
                "category": "transport",
                "request": request_text,
                "priority": "normal"
            }
        ],

        "unchanged_items": unchanged_items,

        "updated_requirements": {
            "transport_preference": detected_transport
        },

        "coordinator_tasks": coordinator_tasks
    }


# =========================================================
# REPLANNER AGENT
# =========================================================

def replanner_agent(
    current_plan,
    user_feedback,
    trip_details
):
    """
    Replanner Agent

    Takes:
    - Current generated plan
    - User's requested changes
    - Original trip details

    Produces:
    - Changes detected
    - Unchanged items
    - Updated requirements
    - Tasks for Coordinator Agent

    IMPORTANT:
    This agent does NOT directly search for hotels,
    transport, weather, routes, etc.

    It only understands the user's requested changes
    and sends structured requirements to the Coordinator.

    SIMPLE REQUESTS:
    Common transport changes are detected locally
    without calling Groq. This saves API tokens.
    """

    # =====================================================
    # BASIC VALIDATION
    # =====================================================

    if not isinstance(current_plan, dict):

        return {
            "status": "error",
            "message": "Invalid current plan.",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    if not isinstance(user_feedback, str):

        return {
            "status": "error",
            "message": "User feedback must be text.",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    user_feedback = user_feedback.strip()

    if not user_feedback:

        return {
            "status": "no_changes",
            "message": "No changes were requested by the user.",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    if not isinstance(trip_details, dict):

        trip_details = {}

    # =====================================================
    # TRY SIMPLE LOCAL DETECTION FIRST
    # =====================================================

    simple_result = detect_simple_transport_change(
        user_feedback
    )

    if simple_result:

        print("\n================================")
        print("          REPLANNER AGENT")
        print("================================")

        print(
            "\nUser Feedback:"
        )

        print(
            user_feedback
        )

        print(
            "\nSimple transport change detected locally. ✅"
        )

        print(
            "Groq API call skipped."
        )

        print(
            "\nChanges Detected:"
        )

        print(
            json.dumps(
                simple_result["changes_detected"],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nUnchanged Items:"
        )

        print(
            json.dumps(
                simple_result["unchanged_items"],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nUpdated Requirements:"
        )

        print(
            json.dumps(
                simple_result["updated_requirements"],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nCoordinator Tasks:"
        )

        print(
            json.dumps(
                simple_result["coordinator_tasks"],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nReplanner analysis completed. ✅"
        )

        return simple_result

    # =====================================================
    # PREPARE INPUT FOR GROQ
    # =====================================================

    input_data = {
        "current_plan": current_plan,
        "user_feedback": user_feedback,
        "trip_details": trip_details
    }

    user_prompt = json.dumps(
        input_data,
        indent=4,
        ensure_ascii=False
    )

    # =====================================================
    # CALL GROQ
    # =====================================================

    try:

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": REPLANNER_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            temperature=0.1,
            max_completion_tokens=4096,
            reasoning_effort="low",
            include_reasoning=False
        )

        raw_response = (
            response.choices[0].message.content
        )

    except Exception as e:

        print("\n❌ Replanner API Error")
        print(e)

        return {
            "status": "error",
            "message": f"Replanner API error: {str(e)}",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    # =====================================================
    # EMPTY RESPONSE CHECK
    # =====================================================

    if not raw_response or not raw_response.strip():

        return {
            "status": "error",
            "message": "Replanner returned an empty response.",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    # =====================================================
    # PARSE JSON
    # =====================================================

    try:

        result = json.loads(
            raw_response
        )

    except json.JSONDecodeError:

        print("\n❌ Replanner returned invalid JSON.")
        print("\nRaw response:")
        print(raw_response)

        return {
            "status": "error",
            "message": "Replanner returned invalid JSON.",
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    # =====================================================
    # NORMALIZE RESULT
    # =====================================================

    changes_detected = result.get(
        "changes_detected",
        []
    )

    unchanged_items = result.get(
        "unchanged_items",
        []
    )

    updated_requirements = result.get(
        "updated_requirements",
        {}
    )

    coordinator_tasks = result.get(
        "coordinator_tasks",
        []
    )

    if not isinstance(
        changes_detected,
        list
    ):
        changes_detected = []

    if not isinstance(
        unchanged_items,
        list
    ):
        unchanged_items = []

    if not isinstance(
        updated_requirements,
        dict
    ):
        updated_requirements = {}

    if not isinstance(
        coordinator_tasks,
        list
    ):
        coordinator_tasks = []

    # =====================================================
    # PYDANTIC VALIDATION
    # =====================================================

    try:

        validated_result = ReplanResult(
            status=result.get(
                "status",
                "changes_detected"
            ),
            message=result.get(
                "message",
                "User requested changes identified."
            ),
            changes_detected=changes_detected,
            unchanged_items=unchanged_items,
            updated_requirements=updated_requirements,
            coordinator_tasks=coordinator_tasks
        )

        final_result = (
            validated_result.model_dump()
        )

    except Exception as e:

        print(
            "\n❌ Replanner schema validation failed."
        )

        print(e)

        return {
            "status": "error",
            "message": (
                "Replanner result failed "
                "schema validation."
            ),
            "changes_detected": [],
            "unchanged_items": [],
            "updated_requirements": {},
            "coordinator_tasks": []
        }

    # =====================================================
    # SAFETY CHECK
    # =====================================================

    if (
        final_result["status"]
        not in [
            "changes_detected",
            "no_changes"
        ]
    ):

        final_result["status"] = (
            "changes_detected"
            if changes_detected
            else "no_changes"
        )

    # =====================================================
    # PRINT RESULT
    # =====================================================

    print("\n================================")
    print("          REPLANNER AGENT")
    print("================================")

    print(
        "\nUser Feedback:"
    )

    print(
        user_feedback
    )

    print(
        "\nChanges Detected:"
    )

    print(
        json.dumps(
            changes_detected,
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "\nUnchanged Items:"
    )

    print(
        json.dumps(
            unchanged_items,
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "\nUpdated Requirements:"
    )

    print(
        json.dumps(
            updated_requirements,
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "\nCoordinator Tasks:"
    )

    print(
        json.dumps(
            coordinator_tasks,
            indent=4,
            ensure_ascii=False
        )
    )

    print(
        "\nReplanner analysis completed. ✅"
    )

    return final_result