# =========================================================
# SELECTION AGENT
# =========================================================


def selection_agent(
    planner_result,
    validation_result,
    selected_plan,
    selected_hotel=None,
    selected_room=None,
    selected_transport=None,
    selected_seat=None
):
    """
    Selection Agent

    Receives:
    - 3 generated travel plans
    - validation results
    - user's selected plan
    - optional hotel selection
    - optional room selection
    - optional transport selection
    - optional seat selection

    Returns:
    - selected plan
    - selected hotel
    - selected room
    - selected transport
    - selected seat
    - selection status
    """

    # =====================================================
    # VALIDATE PLANNER RESULT
    # =====================================================

    if not isinstance(planner_result, dict):
        return {
            "status": "error",
            "message": "Invalid planner result.",
            "selected_plan": None
        }

    plans = planner_result.get(
        "plans",
        []
    )

    if not isinstance(plans, list) or len(plans) != 3:
        return {
            "status": "error",
            "message": "Planner must contain exactly 3 plans.",
            "selected_plan": None
        }

    # =====================================================
    # GET VALIDATION RESULTS
    # =====================================================

    validation_results = []

    if isinstance(validation_result, dict):
        validation_results = validation_result.get(
            "validation_results",
            []
        )
    elif hasattr(validation_result, "validation_results"):
        validation_results = getattr(
            validation_result,
            "validation_results",
            []
        )
    elif isinstance(validation_result, list):
        validation_results = validation_result

    # =====================================================
    # FIND SELECTED PLAN
    # =====================================================

    selected = None

    # -----------------------------------------------------
    # Selection by number
    # -----------------------------------------------------

    if isinstance(selected_plan, int):

        index = selected_plan - 1

        if 0 <= index < len(plans):
            selected = plans[index]

    # -----------------------------------------------------
    # Selection by plan name
    # -----------------------------------------------------

    elif isinstance(selected_plan, str):

        selected_name = selected_plan.strip().lower()

        for plan in plans:

            if not isinstance(plan, dict):
                continue

            plan_name = str(
                plan.get(
                    "plan_name",
                    ""
                )
            ).strip().lower()

            if plan_name == selected_name:

                selected = plan
                break

    # -----------------------------------------------------
    # Selection by plan dictionary
    # -----------------------------------------------------

    elif isinstance(selected_plan, dict):

        selected_name = str(
            selected_plan.get(
                "plan_name",
                ""
            )
        ).strip().lower()

        for plan in plans:

            if not isinstance(plan, dict):
                continue

            plan_name = str(
                plan.get(
                    "plan_name",
                    ""
                )
            ).strip().lower()

            if plan_name == selected_name:

                selected = plan
                break

    # =====================================================
    # PLAN NOT FOUND
    # =====================================================

    if selected is None:

        return {
            "status": "error",
            "message": "Selected plan was not found.",
            "selected_plan": None
        }

    # =====================================================
    # FIND VALIDATION STATUS
    # =====================================================

    selected_plan_name = selected.get(
        "plan_name",
        ""
    )

    validation_status = None
    validation_errors = []
    validation_warnings = []

    for result in validation_results:

        res_plan_name = None
        res_valid = None
        res_errors = []
        res_warnings = []

        if isinstance(result, dict):
            res_plan_name = result.get("plan_name")
            res_valid = result.get("valid")
            if res_valid is None:
                res_valid = result.get("is_valid")
            if res_valid is None and "status" in result:
                st = str(result.get("status")).strip().lower()
                if st in ["valid", "passed", "pass"]:
                    res_valid = True
                elif st in ["invalid", "failed", "fail"]:
                    res_valid = False

            res_errors = result.get("errors", [])
            res_warnings = result.get("warnings", [])
        elif hasattr(result, "plan_name"):
            res_plan_name = getattr(result, "plan_name", None)
            res_valid = getattr(result, "valid", None)
            if res_valid is None:
                res_valid = getattr(result, "is_valid", None)
            if res_valid is None and hasattr(result, "status"):
                st = str(getattr(result, "status")).strip().lower()
                if st in ["valid", "passed", "pass"]:
                    res_valid = True
                elif st in ["invalid", "failed", "fail"]:
                    res_valid = False

            res_errors = getattr(result, "errors", [])
            res_warnings = getattr(result, "warnings", [])

        if res_plan_name == selected_plan_name:

            validation_status = res_valid

            validation_errors = res_errors

            validation_warnings = res_warnings

            break

    # =====================================================
    # PREVENT INVALID PLAN SELECTION
    # =====================================================

    if validation_status is False:

        return {
            "status": "invalid_selection",
            "message": (
                f"{selected_plan_name} cannot be selected "
                "because it failed plan validation."
            ),
            "selected_plan": selected,
            "validation_status": False,
            "validation_errors": validation_errors,
            "validation_warnings": validation_warnings
        }

    # =====================================================
    # BUILD SELECTION RESULT
    # =====================================================

    result = {
        "status": "selected",
        "message": (
            f"{selected_plan_name} selected successfully."
        ),

        # -------------------------------------------------
        # Selected complete plan
        # -------------------------------------------------

        "selected_plan": selected,

        # -------------------------------------------------
        # Validation information
        # -------------------------------------------------

        "validation_status": validation_status,
        "validation_errors": validation_errors,
        "validation_warnings": validation_warnings,

        # -------------------------------------------------
        # Individual selections
        # -------------------------------------------------

        "selected_hotel": selected_hotel,
        "selected_room": selected_room,
        "selected_transport": selected_transport,
        "selected_seat": selected_seat
    }

    # =====================================================
    # TRACK COMPLETED SELECTIONS
    # =====================================================

    completed_selections = []

    if selected_hotel is not None:
        completed_selections.append(
            "hotel"
        )

    if selected_room is not None:
        completed_selections.append(
            "room"
        )

    if selected_transport is not None:
        completed_selections.append(
            "transport"
        )

    if selected_seat is not None:
        completed_selections.append(
            "seat"
        )

    result["completed_selections"] = (
        completed_selections
    )

    # =====================================================
    # DISPLAY RESULT
    # =====================================================

    print("\n================================")
    print("        SELECTION AGENT")
    print("================================")

    print(
        f"\nSelected Plan: "
        f"{selected_plan_name}"
    )

    print(
        f"Validation Status: "
        f"{validation_status}"
    )

    if selected_hotel is not None:

        print(
            f"Selected Hotel: "
            f"{selected_hotel}"
        )

    if selected_room is not None:

        print(
            f"Selected Room: "
            f"{selected_room}"
        )

    if selected_transport is not None:

        print(
            f"Selected Transport: "
            f"{selected_transport}"
        )

    if selected_seat is not None:

        print(
            f"Selected Seat: "
            f"{selected_seat}"
        )

    print(
        "\nSelection completed successfully. ✅"
    )

    return result


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print("\n================================")
    print("        SELECTION AGENT TEST")
    print("================================")

    print(
        "\nThis agent will be tested "
        "through the main FastAPI flow."
    )