import os
import json
from copy import deepcopy

from dotenv import load_dotenv
from groq import Groq

from .prompt import REVISED_PLAN_PROMPT

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY_1")
)


def error_result(message):
    return {
        "status": "error",
        "message": message,
        "revised_plan": None,
        "changed_items": [],
        "preserved_items": [],
        "dependencies": []
    }


def get_updated_transport(
    specialist_results,
    replanner_result
):
    if not isinstance(specialist_results, dict):
        return None

    transport_result = specialist_results.get("transport")

    if not isinstance(transport_result, dict):
        return None

    options = transport_result.get("options", [])

    if not isinstance(options, list):
        return None

    if not options:
        return None

    requested_type = ""

    updated_requirements = replanner_result.get(
        "updated_requirements",
        {}
    )

    if isinstance(updated_requirements, dict):
        requested_type = str(
            updated_requirements.get(
                "transport_preference",
                ""
            )
        ).strip().lower()

    if requested_type:
        for option in options:

            if not isinstance(option, dict):
                continue

            transport_type = str(
                option.get("transport_type", "")
            ).strip().lower()

            if transport_type == requested_type:
                return deepcopy(option)

    first_option = options[0]

    if isinstance(first_option, dict):
        return deepcopy(first_option)

    return None


def merge_transport_change(
    original_plan,
    specialist_results,
    replanner_result
):
    revised_plan = deepcopy(original_plan)

    new_transport = get_updated_transport(
        specialist_results,
        replanner_result
    )

    if new_transport is None:
        return None

    revised_plan["transport"] = new_transport

    return revised_plan


def llm_revise_plan(
    original_plan,
    user_feedback,
    replanner_result,
    specialist_results
):

    input_data = {
        "original_plan": original_plan,

        "user_feedback": user_feedback,

        "replanner_result": {
            "status": replanner_result.get("status"),

            "changes_detected": replanner_result.get(
                "changes_detected",
                []
            ),

            "unchanged_items": replanner_result.get(
                "unchanged_items",
                []
            ),

            "updated_requirements": replanner_result.get(
                "updated_requirements",
                {}
            ),

            "coordinator_tasks": replanner_result.get(
                "coordinator_tasks",
                []
            )
        },

        "specialist_results": specialist_results
    }

    user_prompt = json.dumps(
        input_data,
        indent=2,
        ensure_ascii=False
    )

    try:

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",

            messages=[
                {
                    "role": "system",
                    "content": REVISED_PLAN_PROMPT
                },

                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            temperature=0.1,

            max_completion_tokens=2048,

            reasoning_effort="low",

            include_reasoning=False
        )

        raw_response = (
            response
            .choices[0]
            .message
            .content
        )

    except Exception as e:

        print(
            "\n❌ Revised Plan Generator API Error"
        )

        print(e)

        return error_result(
            f"Revised Plan Generator API error: {str(e)}"
        )

    if not raw_response:

        return error_result(
            "Revised Plan Generator returned an empty response."
        )

    try:

        result = json.loads(raw_response)

    except json.JSONDecodeError:

        print(
            "\n❌ Revised Plan Generator returned invalid JSON."
        )

        print("\nRaw response:")

        print(raw_response)

        return error_result(
            "Revised Plan Generator returned invalid JSON."
        )

    revised_plan = result.get("revised_plan")

    if not isinstance(revised_plan, dict):

        return error_result(
            "Revised Plan Generator returned an invalid plan."
        )

    safe_plan = deepcopy(original_plan)

    for key in revised_plan:

        if key in original_plan:

            safe_plan[key] = revised_plan[key]

    # Preserve important original fields
    for field in [
        "plan_name",
        "hotel",
        "estimated_budget",
        "itinerary"
    ]:

        if field in original_plan:

            safe_plan[field] = deepcopy(
                original_plan[field]
            )

    return {
        "status": "revised",

        "message": result.get(
            "message",
            "Travel plan revised successfully."
        ),

        "revised_plan": safe_plan,

        "changed_items": result.get(
            "changed_items",
            []
        ),

        "preserved_items": result.get(
            "preserved_items",
            []
        ),

        "dependencies": result.get(
            "dependencies",
            []
        )
    }


def revised_plan_agent(
    current_plan,
    user_feedback,
    replanner_result,
    specialist_results
):

    if not isinstance(current_plan, dict):

        return error_result(
            "Invalid current plan."
        )

    if not isinstance(user_feedback, str):

        return error_result(
            "User feedback must be text."
        )

    user_feedback = user_feedback.strip()

    if not user_feedback:

        return error_result(
            "User feedback is empty."
        )

    if not isinstance(replanner_result, dict):

        return error_result(
            "Invalid replanner result."
        )

    if not isinstance(specialist_results, dict):

        return error_result(
            "Invalid specialist results."
        )

    original_plan = deepcopy(current_plan)

    changes_detected = replanner_result.get(
        "changes_detected",
        []
    )

    if not isinstance(changes_detected, list):

        changes_detected = []

    categories = []

    for change in changes_detected:

        if isinstance(change, dict):

            category = str(
                change.get(
                    "category",
                    ""
                )
            ).strip().lower()

            if category:

                categories.append(category)

    transport_change = any(
        category in [
            "transport",
            "transport_preference",
            "transport agent"
        ]
        for category in categories
    )

    # ==========================================
    # TRANSPORT CHANGE
    # ==========================================

    if transport_change:

        revised_plan = merge_transport_change(
            original_plan,
            specialist_results,
            replanner_result
        )

        if revised_plan is None:

            return error_result(
                "Transport change was requested, "
                "but no valid transport option was returned."
            )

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
            "\nUser Feedback:"
        )

        print(user_feedback)

        print(
            "\nChanged Items:"
        )

        print(
            json.dumps(
                ["Transport"],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nPreserved Items:"
        )

        print(
            json.dumps(
                [
                    "Plan Name",
                    "Description",
                    "Hotel",
                    "Estimated Budget",
                    "Itinerary"
                ],
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nRevised Plan:"
        )

        print(
            json.dumps(
                revised_plan,
                indent=4,
                ensure_ascii=False
            )
        )

        print(
            "\nRevised Plan generated successfully. ✅"
        )

        return {
            "status": "revised",

            "message": (
                "Existing travel plan updated successfully. "
                "Only the transport was changed."
            ),

            "revised_plan": revised_plan,

            "changed_items": [
                "Transport"
            ],

            "preserved_items": [
                "Plan Name",
                "Description",
                "Hotel",
                "Estimated Budget",
                "Itinerary"
            ],

            "dependencies": [
                "Transport Agent"
            ]
        }

    # ==========================================
    # OTHER CHANGES
    # ==========================================

    return llm_revise_plan(
        original_plan=original_plan,
        user_feedback=user_feedback,
        replanner_result=replanner_result,
        specialist_results=specialist_results
    )