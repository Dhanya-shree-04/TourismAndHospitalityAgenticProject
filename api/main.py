import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, List
from pathlib import Path
import base64
import io
import re

from agents.chatbot.agent import chatbot_agent
from agents.chatbot.agent import generate_travel_plans
from agents.coordinator.agent import coordinator_agent
from agents.plan_validation.agent import plan_validation_agent
from agents.selection.agent import selection_agent
from agents.availability.agent import availability_agent
from agents.booking.agent import booking_agent
from agents.confirmation.agent import confirmation_agent
from database.store import get_trip, save_emergency, save_trip
from agents.replanner.agent import replanner_agent
from agents.revised_plan.agent import revised_plan_agent


app = FastAPI(
    title="AI Smart Tourism API",
    description="Backend API for AI-powered Smart Tourism System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1):(4173|4174|4175|4176|4177|5173|5174|5175|5176|5177|5178|5179)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# REQUEST MODELS
# =========================================================

class ChatRequest(BaseModel):
    message: str
    trip_data: Dict[str, Any] = {}


class PlanSelectionRequest(BaseModel):
    planner_result: Dict[str, Any]
    validation_result: Dict[str, Any]
    coordinator_result: Dict[str, Any]
    selected_plan: str


class EmergencyRequest(BaseModel):
    destination: str
    travelers: int
    emergency_type: str


class VoiceTranslateRequest(BaseModel):
    text: str
    target_language: str
    generate_audio: bool = False


class ReplanRequest(BaseModel):
    trip_id: str
    feedback: str
    plan_name: str = ""


class HotelRoomSelectionRequest(BaseModel):
    trip_id: str
    hotel_name: str
    room_name: str


class TransportSeatSelectionRequest(BaseModel):
    trip_id: str
    transport_name: str
    seats: List[str]


class TripActionRequest(BaseModel):
    trip_id: str


class DemoPaymentRequest(BaseModel):
    trip_id: str
    payment_method: str = "Demo"


# =========================================================
# HOME
# =========================================================

@app.get("/")
def home():
    return {
        "message": "AI Smart Tourism API is running successfully.",
        "status": "online"
    }


# =========================================================
# CHAT
# =========================================================

@app.post("/chat")
def chat(request: ChatRequest):

    # -----------------------------------------------------
    # CHATBOT / TRAVEL CONCIERGE
    # -----------------------------------------------------

    chatbot_result = chatbot_agent(
        request.message,
        request.trip_data
    )

    trip_data = chatbot_result["trip_data"]

    if chatbot_result["status"] == "collecting":

        return {
            "status": "collecting",
            "message": chatbot_result["message"],
            "trip_data": trip_data,
            "missing_fields": chatbot_result["missing_fields"]
        }

    # -----------------------------------------------------
    # TRAVEL ORCHESTRATOR AGENT / COORDINATOR
    # -----------------------------------------------------

    coordinator_result = coordinator_agent(
        trip_data
    )

    errors = coordinator_result.get(
        "errors",
        []
    )

    if errors:

        return {
            "status": "error",
            "message": "Some specialist agents reported errors.",
            "trip_data": trip_data,
            "coordinator_result": coordinator_result,
            "errors": errors
        }

    # -----------------------------------------------------
    # PLAN GENERATOR / OPTIMIZER
    # -----------------------------------------------------

    planner_result = generate_travel_plans(
        trip_data,
        coordinator_result
    )

    plans = planner_result.get(
        "plans",
        []
    )

    if len(plans) != 3:

        return {
            "status": "error",
            "message": "Planner did not generate exactly 3 plans.",
            "trip_data": trip_data,
            "coordinator_result": coordinator_result,
            "planner_result": planner_result
        }

    # -----------------------------------------------------
    # PLAN VALIDATION AGENT
    # -----------------------------------------------------

    validation_result = plan_validation_agent(
        planner_result,
        trip_data,
        coordinator_result
    )

    # -----------------------------------------------------
    # FINAL CHAT RESPONSE
    # -----------------------------------------------------

    trip_id = str(uuid.uuid4())
    trip_record = {
        "trip_id": trip_id,
        "status": "complete",
        "message": (
            "Travel plans generated and "
            "validated successfully."
        ),
        "trip_data": trip_data,
        "specialist_results": coordinator_result,
        "coordinator_result": coordinator_result,
        "plans": planner_result,
        "planner_result": planner_result,
        "validation": validation_result,
        "validation_result": validation_result
    }
    save_trip(trip_record)
    return trip_record


@app.post("/api/trip/replan")
def replan_trip(request: ReplanRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    if not request.feedback.strip():
        raise HTTPException(status_code=400, detail="Feedback is required.")

    planner_result = trip_record.get("planner_result", {})
    plans = planner_result.get("plans", [])
    selected_plan = trip_record.get("selected_plan")
    plan_name = request.plan_name.strip()

    if plan_name:
        selected_plan = next(
            (
                plan for plan in plans
                if isinstance(plan, dict)
                and plan.get("plan_name", "").strip().lower() == plan_name.lower()
            ),
            selected_plan
        )
    elif not selected_plan and plans:
        selected_plan = plans[0]

    if not isinstance(selected_plan, dict):
        raise HTTPException(
            status_code=409,
            detail="Select a plan before requesting changes."
        )

    trip_data = dict(trip_record.get("trip_data", {}))
    replanner_result = replanner_agent(
        current_plan=selected_plan,
        user_feedback=request.feedback,
        trip_details=trip_data
    )
    if replanner_result.get("status") in ["error", "no_changes"]:
        return {
            "status": replanner_result.get("status"),
            "trip_id": request.trip_id,
            "replanner_result": replanner_result
        }

    trip_data.update(replanner_result.get("updated_requirements", {}))
    refreshed = coordinator_agent(
        trip_data,
        coordinator_tasks=replanner_result.get("coordinator_tasks", []),
        previous_result=trip_record.get("coordinator_result")
    )
    merged_specialists = dict(trip_record.get("coordinator_result", {}))
    for key in ["destination", "weather", "traffic_route", "hotel", "transport"]:
        value = refreshed.get(key)
        if value not in [None, {}, []]:
            merged_specialists[key] = value
    merged_specialists.update({
        "trip_details": trip_data,
        "errors": refreshed.get("errors", []),
        "executed_tasks": refreshed.get("executed_tasks", [])
    })

    if merged_specialists["errors"]:
        raise HTTPException(
            status_code=502,
            detail={"message": "Specialist agents could not complete replanning.", "errors": merged_specialists["errors"]}
        )

    revised_plans = []
    for plan in plans:
        revised = revised_plan_agent(
            current_plan=plan,
            user_feedback=request.feedback,
            replanner_result=replanner_result,
            specialist_results=merged_specialists
        )
        if revised.get("status") == "error":
            raise HTTPException(status_code=502, detail=revised.get("message"))
        revised_plans.append(revised.get("revised_plan", plan))

    updated_planner_result = {
        **planner_result,
        "trip_details": trip_data,
        "plans": revised_plans
    }
    validation_result = plan_validation_agent(
        updated_planner_result,
        trip_data,
        merged_specialists
    )
    trip_record.update({
        "trip_data": trip_data,
        "coordinator_result": merged_specialists,
        "planner_result": updated_planner_result,
        "validation_result": validation_result,
        "replanner_result": replanner_result,
        "selected_plan": next(
            (
                plan for plan in revised_plans
                if plan.get("plan_name") == selected_plan.get("plan_name")
            ),
            selected_plan
        ),
        "status": "planned"
    })
    save_trip(trip_record)

    return {
        "status": "success",
        "trip_id": request.trip_id,
        "trip_data": trip_data,
        "coordinator_result": merged_specialists,
        "planner_result": updated_planner_result,
        "validation_result": validation_result,
        "replanner_result": replanner_result
    }


@app.get("/api/trip/{trip_id}")
def get_trip_details(trip_id: str):
    trip_record = get_trip(trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")
    return trip_record


@app.get("/api/trip/{trip_id}/hotels")
def get_trip_hotels(trip_id: str):
    trip_record = get_trip(trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    hotels = trip_record.get("coordinator_result", {}).get("hotel", {}).get("hotels", [])
    return {"trip_id": trip_id, "hotels": hotels}


@app.post("/api/trip/hotel/select")
def select_trip_hotel(request: HotelRoomSelectionRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    hotels = trip_record.get("coordinator_result", {}).get("hotel", {}).get("hotels", [])
    selected_hotel = next(
        (
            hotel for hotel in hotels
            if isinstance(hotel, dict)
            and hotel.get("name", "").strip().lower() == request.hotel_name.strip().lower()
        ),
        None
    )
    if selected_hotel is None:
        raise HTTPException(status_code=404, detail="Hotel was not returned for this trip.")

    rooms = selected_hotel.get("room_types", [])
    room_names = [
        room.get("name", "") if isinstance(room, dict) else str(room)
        for room in rooms
    ]
    if room_names and request.room_name not in room_names:
        raise HTTPException(status_code=400, detail="Room type is not available at this hotel.")

    trip_data = trip_record.get("trip_data", {})
    travelers = int(trip_data.get("number_of_travelers") or 1)
    selected_services = trip_record.get("selected_services", {})
    selected_services["hotel"] = {
        "name": selected_hotel.get("name"),
        "room_name": request.room_name,
        "rooms": max(1, (travelers + 1) // 2),
        "price_per_night": selected_hotel.get("price_per_night", 0),
        "available_rooms": selected_hotel.get("available_rooms", 0),
        "room_availability": selected_hotel.get("room_availability", False)
    }
    trip_record.update({"selected_services": selected_services, "status": "hotel_selected"})
    save_trip(trip_record)
    return {"status": "selected", "trip_id": request.trip_id, "hotel": selected_services["hotel"]}


@app.get("/api/trip/{trip_id}/transport")
def get_trip_transport_options(trip_id: str):
    trip_record = get_trip(trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    options = trip_record.get("coordinator_result", {}).get("transport", {}).get("options", [])
    return {"trip_id": trip_id, "options": options}


@app.post("/api/trip/transport/select")
def select_trip_transport(request: TransportSeatSelectionRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    options = trip_record.get("coordinator_result", {}).get("transport", {}).get("options", [])
    selected_transport = next(
        (
            option for option in options
            if isinstance(option, dict)
            and option.get("name", "").strip().lower() == request.transport_name.strip().lower()
        ),
        None
    )
    if selected_transport is None:
        raise HTTPException(status_code=404, detail="Transport option was not returned for this trip.")

    trip_data = trip_record.get("trip_data", {})
    travelers = max(1, int(trip_data.get("number_of_travelers") or 1))
    available_seats = int(selected_transport.get("seats") or 0)
    seats = list(dict.fromkeys(seat.strip() for seat in request.seats if seat.strip()))
    if len(seats) != travelers or len(seats) > available_seats:
        raise HTTPException(
            status_code=400,
            detail=f"Select exactly {travelers} unique seats; {available_seats} are available."
        )

    selected_services = trip_record.get("selected_services", {})
    selected_services["transport"] = {**selected_transport, "selected_seats": seats}
    trip_record.update({"selected_services": selected_services, "status": "transport_selected"})
    save_trip(trip_record)
    return {
        "status": "selected",
        "trip_id": request.trip_id,
        "transport": selected_services["transport"]
    }


def _check_trip_availability(trip_record):
    selected_services = trip_record.get("selected_services", {})
    hotel = selected_services.get("hotel")
    transport = selected_services.get("transport")
    if not hotel or not transport:
        raise HTTPException(
            status_code=409,
            detail="Select a hotel, room, transport, and seats first."
        )

    selected_plan = trip_record.get("selected_plan")
    if not isinstance(selected_plan, dict):
        raise HTTPException(status_code=409, detail="Select a travel plan first.")

    availability_plan = {
        **selected_plan,
        "hotel": hotel.get("name", ""),
        "transport": transport.get("name", ""),
        "selected_room": hotel.get("room_name", ""),
        "selected_seats": transport.get("selected_seats", [])
    }
    availability_result = availability_agent(
        selected_plan=availability_plan,
        coordinator_result=trip_record.get("coordinator_result", {})
    )
    trip_record["availability_result"] = availability_result
    return availability_result


@app.post("/api/trip/availability")
def check_trip_availability(request: TripActionRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    result = _check_trip_availability(trip_record)
    trip_record["status"] = result.get("status", "unavailable")
    save_trip(trip_record)
    return {"trip_id": request.trip_id, "availability_result": result}


@app.post("/api/trip/booking")
def prepare_trip_booking(request: TripActionRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    availability_result = _check_trip_availability(trip_record)
    if availability_result.get("status") != "available":
        trip_record["status"] = "unavailable"
        save_trip(trip_record)
        raise HTTPException(
            status_code=409,
            detail={"message": "Selected services are unavailable.", "availability_result": availability_result}
        )

    booking_result = booking_agent(
        selected_plan=trip_record["selected_plan"],
        availability_result=availability_result
    )
    if booking_result.get("status") != "booking_ready":
        raise HTTPException(status_code=502, detail=booking_result.get("message", "Booking preparation failed."))

    trip_record.update({"availability_result": availability_result, "booking_result": booking_result, "status": "booking_ready"})
    save_trip(trip_record)
    return {"status": "booking_ready", "trip_id": request.trip_id, "booking_result": booking_result}


@app.post("/api/trip/payment")
def process_demo_payment(request: DemoPaymentRequest):
    trip_record = get_trip(request.trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")

    booking_result = trip_record.get("booking_result")
    if not isinstance(booking_result, dict) or booking_result.get("status") != "booking_ready":
        raise HTTPException(status_code=409, detail="Prepare a booking before payment.")

    confirmation_result = confirmation_agent(
        selected_plan=trip_record.get("selected_plan", {}),
        booking_result=booking_result
    )
    if confirmation_result.get("status") != "confirmed":
        raise HTTPException(status_code=502, detail="Confirmation could not be generated.")

    confirmation = confirmation_result.get("confirmation", {})
    confirmation["payment_status"] = "PAID (DEMO)"
    confirmation["booking_status"] = "CONFIRMED (DEMO)"
    payment_result = {
        "status": "paid_demo",
        "mode": "demo",
        "payment_method": request.payment_method,
        "payment_reference": f"PAY-DEMO-{uuid.uuid4().hex[:8].upper()}",
        "message": "Simulated payment completed. No real payment was processed."
    }
    confirmation["payment_reference"] = payment_result["payment_reference"]
    trip_record.update({
        "payment_result": payment_result,
        "confirmation_result": confirmation_result,
        "status": "confirmed_demo"
    })
    save_trip(trip_record)
    return {
        "trip_id": request.trip_id,
        "payment_result": payment_result,
        "confirmation_result": confirmation_result
    }


@app.get("/api/trip/{trip_id}/confirmation")
def get_trip_confirmation(trip_id: str):
    trip_record = get_trip(trip_id)
    if trip_record is None:
        raise HTTPException(status_code=404, detail="Trip not found.")
    if not trip_record.get("confirmation_result"):
        raise HTTPException(status_code=404, detail="Confirmation is not available.")
    return {
        "trip_id": trip_id,
        "payment_result": trip_record.get("payment_result"),
        "confirmation_result": trip_record["confirmation_result"]
    }


# =========================================================
# SELECT PLAN
# =========================================================

@app.post("/select-plan")
def select_plan(
    request: PlanSelectionRequest
):

    # -----------------------------------------------------
    # SELECTION AGENT
    # -----------------------------------------------------

    selection_result = selection_agent(
        planner_result=request.planner_result,
        validation_result=request.validation_result,
        selected_plan=request.selected_plan
    )

    if selection_result["status"] in [
        "error",
        "invalid_selection"
    ]:

        return {
            "status": selection_result["status"],
            "message": selection_result["message"],
            "selection_result": selection_result
        }

    # -----------------------------------------------------
    # GET SELECTED PLAN
    # -----------------------------------------------------

    selected_plan = selection_result.get(
        "selected_plan"
    )

    # -----------------------------------------------------
    # AVAILABILITY AGENT
    # -----------------------------------------------------

    availability_result = availability_agent(
        selected_plan=selected_plan,
        coordinator_result=request.coordinator_result
    )

    if availability_result["status"] != "available":

        return {
            "status": "unavailable",
            "message": (
                "Selected plan is currently unavailable."
            ),
            "selection_result": selection_result,
            "availability_result": availability_result
        }

    # -----------------------------------------------------
    # PRICE / BOOKING AGENT
    # -----------------------------------------------------

    booking_result = booking_agent(
        selected_plan=selected_plan,
        availability_result=availability_result
    )

    if booking_result["status"] != "booking_ready":

        return {
            "status": "error",
            "message": "Booking preparation failed.",
            "selection_result": selection_result,
            "availability_result": availability_result,
            "booking_result": booking_result
        }

    # -----------------------------------------------------
    # CONFIRMATION AGENT
    # -----------------------------------------------------

    confirmation_result = confirmation_agent(
        selected_plan=selected_plan,
        booking_result=booking_result
    )

    if confirmation_result["status"] != "confirmed":

        return {
            "status": "error",
            "message": "Booking confirmation failed.",
            "selection_result": selection_result,
            "availability_result": availability_result,
            "booking_result": booking_result,
            "confirmation_result": confirmation_result
        }

    # -----------------------------------------------------
    # FINAL RESPONSE
    # -----------------------------------------------------

    return {
        "status": "confirmed",
        "message": (
            "Plan selected, availability confirmed, "
            "booking prepared, and confirmation generated."
        ),
        "selection_result": selection_result,
        "availability_result": availability_result,
        "booking_result": booking_result,
        "confirmation_result": confirmation_result
    }


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "AI Smart Tourism API"
    }


@app.get("/api/health")
def api_health():
    return {
        "status": "ok",
        "service": "TravelMate AI Backend"
    }


@app.post("/api/emergency")
def create_emergency(request: EmergencyRequest):
    try:
        from agents.emergency.agent import emergency_agent
    except ImportError as error:
        raise HTTPException(
            status_code=503,
            detail="Emergency support dependencies are not installed."
        ) from error

    result = emergency_agent(
        request.destination,
        request.travelers,
        request.emergency_type
    )
    if not result:
        raise HTTPException(
            status_code=502,
            detail="Emergency service could not generate an alert."
        )

    save_emergency(result)
    return {"status": "created", "emergency": result}


@app.get("/api/emergency/{emergency_id}/card")
def get_emergency_card(emergency_id: str):
    if not re.fullmatch(r"EMG-[A-Fa-f0-9]{6}", emergency_id):
        raise HTTPException(status_code=400, detail="Invalid emergency ID.")

    card_path = (
        Path(__file__).resolve().parents[1]
        / "emergency_cards"
        / f"{emergency_id}.png"
    )
    if not card_path.is_file():
        raise HTTPException(status_code=404, detail="Emergency card not found.")

    return FileResponse(card_path, media_type="image/png")


@app.post("/api/voice/translate")
def translate_voice_text(request: VoiceTranslateRequest):
    if not request.text.strip() or not request.target_language.strip():
        raise HTTPException(
            status_code=400,
            detail="Text and target_language are required."
        )

    try:
        from agents.voice_translator.agent import translate_text
        translated_text = translate_text(
            request.text.strip(),
            request.target_language.strip()
        )
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Translation service is unavailable."
        ) from error

    result = {
        "status": "success",
        "source_text": request.text.strip(),
        "target_language": request.target_language.strip(),
        "translated_text": translated_text
    }

    if request.generate_audio:
        try:
            from gtts import gTTS
            audio_buffer = io.BytesIO()
            gTTS(
                text=translated_text,
                lang=request.target_language.strip().lower()
            ).write_to_fp(audio_buffer)
            result["audio_base64"] = base64.b64encode(
                audio_buffer.getvalue()
            ).decode("ascii")
            result["audio_content_type"] = "audio/mpeg"
        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail="Speech synthesis is unavailable for this language."
            ) from error

    return result


@app.post("/api/trip/select-plan")
def select_trip_plan(payload: Dict[str, Any]):
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Selected plan payload is missing."
            }
        )

    planner_result = payload.get("planner_result") or {"plans": []}
    validation_result = payload.get("validation_result") or {"validation_results": []}

    if isinstance(planner_result, dict) and isinstance(planner_result.get("plans"), list):
        planner_result = {
            **planner_result,
            "plans": [
                {
                    **plan,
                    "plan_name": plan.get("plan_name") or plan.get("name")
                } if isinstance(plan, dict) else plan
                for plan in planner_result["plans"]
            ]
        }

    if isinstance(validation_result, dict) and isinstance(validation_result.get("validation_results"), list):
        validation_result = {
            **validation_result,
            "validation_results": [
                {
                    **item,
                    "plan_name": item.get("plan_name") or item.get("name")
                } if isinstance(item, dict) else item
                for item in validation_result["validation_results"]
            ]
        }

    selected_plan_payload = payload.get("plan") or payload.get("selected_plan")
    plan_id = payload.get("plan_id") or payload.get("selected_plan_id")

    if isinstance(selected_plan_payload, dict):
        selected_plan_value = selected_plan_payload.get("plan_name") or selected_plan_payload.get("name") or plan_id
    elif isinstance(selected_plan_payload, str):
        selected_plan_value = selected_plan_payload
    else:
        selected_plan_value = plan_id

    if not planner_result.get("plans") and isinstance(selected_plan_payload, dict):
        planner_result = {"plans": [selected_plan_payload]}

    if not selected_plan_value:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "No valid plan was provided for selection."
            }
        )

    result = selection_agent(
        planner_result=planner_result,
        validation_result=validation_result,
        selected_plan=selected_plan_value
    )

    if result.get("status") in ["error", "invalid_selection"]:
        error_message = "This plan is currently unavailable."
        if result.get("status") == "error":
            error_message = result.get("message", "This plan is currently unavailable.")

        return JSONResponse(
            status_code=400,
            content={
                "status": result.get("status", "error"),
                "message": error_message,
                "selection_result": result
            }
        )

    trip_id = payload.get("trip_id")
    if trip_id:
        trip_record = get_trip(trip_id)
        if trip_record is None:
            raise HTTPException(status_code=404, detail="Trip not found.")
        planner_result = trip_record.get("planner_result", planner_result)
        validation_result = trip_record.get("validation_result", validation_result)
        trip_record.update({
            "selected_plan": result.get("selected_plan"),
            "selection_result": result,
            "status": "selected"
        })
        save_trip(trip_record)

    return {
        "status": "success",
        "message": result.get("message", "Plan selected successfully."),
        "trip_id": trip_id,
        "selected_plan": result.get("selected_plan"),
        "selection_result": result
    }


@app.post("/api/trip/plan")
def create_trip_plan(payload: Dict[str, Any]):
    trip_input = payload or {}

    def clean_text(value):
        if value is None:
            return ""
        return str(value).strip()

    def parse_int(value):
        if value in [None, "", " "]:
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        text = str(value).replace(",", "").replace("₹", "").replace("days", "").strip()
        try:
            return int(float(text))
        except ValueError:
            return 0

    def parse_budget(value):
        if value in [None, "", " "]:
            return 0
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value).replace(",", "").replace("₹", "").replace(" ", "").strip()
        try:
            return float(text)
        except ValueError:
            return 0.0

    travelers_count = parse_int(trip_input.get("travelers") or trip_input.get("number_of_travelers"))
    preference_text = clean_text(trip_input.get("preferences") or trip_input.get("trip_type") or "")
    parsed_trip_type = clean_text(trip_input.get("tripType") or trip_input.get("trip_type") or "")

    if not parsed_trip_type:
        lower_preferences = preference_text.lower()
        if "family" in lower_preferences:
            parsed_trip_type = "family"
        elif "friends" in lower_preferences:
            parsed_trip_type = "friends"
        elif "solo" in lower_preferences:
            parsed_trip_type = "solo"
        elif travelers_count <= 1:
            parsed_trip_type = "solo"
        else:
            parsed_trip_type = "family"

    normalized_trip_data = {
        "from_location": clean_text(trip_input.get("from") or trip_input.get("from_location")),
        "destination": clean_text(trip_input.get("destination")),
        "travel_date": clean_text(trip_input.get("travelDate") or trip_input.get("travel_date")),
        "duration": parse_int(trip_input.get("duration")),
        "number_of_travelers": travelers_count,
        "budget": parse_budget(trip_input.get("budget")),
        "preferences": preference_text,
        "transport_preference": clean_text((trip_input.get("transport") or trip_input.get("transport_preference") or "")).lower(),
        "hotel_preference": clean_text((trip_input.get("hotel") or trip_input.get("hotel_preference") or "")).lower(),
        "trip_type": parsed_trip_type,
        "special_requirements": clean_text(
            trip_input.get("specialRequirements") or trip_input.get("special_requirements") or "none"
        )
    }

    missing_required = [
        key for key, value in normalized_trip_data.items()
        if key in ["from_location", "destination", "travel_date"] and not value
    ]

    if missing_required:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Trip details are incomplete.",
                "missing_fields": missing_required
            }
        )

    trip_text = (
        f"I want to travel from {normalized_trip_data['from_location']} to {normalized_trip_data['destination']} "
        f"on {normalized_trip_data['travel_date']} for {normalized_trip_data['duration']} days with "
        f"{normalized_trip_data['number_of_travelers']} travelers. "
        f"My total budget is ₹{normalized_trip_data['budget']}. "
        f"My preferences are {normalized_trip_data['preferences'] or 'general travel'}. "
        f"I prefer {normalized_trip_data['transport_preference'] or 'any'} transport and "
        f"{normalized_trip_data['hotel_preference'] or 'comfortable'} hotels. "
        f"Trip type: {normalized_trip_data['trip_type'] or 'general'}. "
        f"Special requirements: {normalized_trip_data['special_requirements'] or 'none'}."
    )

    chatbot_result = chatbot_agent(trip_text, normalized_trip_data.copy())
    trip_data = chatbot_result.get("trip_data", normalized_trip_data)

    if chatbot_result.get("status") == "collecting":
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Trip details are incomplete.",
                "details": chatbot_result
            }
        )

    for key, value in normalized_trip_data.items():
        if value not in [None, "", 0, 0.0] and key not in trip_data:
            trip_data[key] = value

    coordinator_result = coordinator_agent(trip_data)
    errors = coordinator_result.get("errors", [])

    planner_result = generate_travel_plans(trip_data, coordinator_result)

    try:
        validation_result = plan_validation_agent(planner_result, trip_data, coordinator_result)
    except Exception:
        validation_result = {
            "status": "partial",
            "message": "Plan validation did not complete because specialist data was incomplete.",
            "errors": errors
        }

    trip_id = str(uuid.uuid4())
    trip_record = {
        "trip_id": trip_id,
        "status": "success",
        "trip_data": trip_data,
        "coordinator_result": coordinator_result,
        "planner_result": planner_result,
        "validation_result": validation_result,
        "errors": errors
    }
    complete_plan_set = (
        isinstance(planner_result, dict)
        and isinstance(planner_result.get("plans"), list)
        and len(planner_result["plans"]) == 3
    )
    trip_record["status"] = "success" if complete_plan_set else "partial"
    trip_record["message"] = (
        "Travel plans generated."
        if complete_plan_set
        else "Travel planning completed with incomplete results."
    )
    save_trip(trip_record)
    return trip_record