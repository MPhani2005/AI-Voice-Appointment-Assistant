
import json
from typing import TypedDict, Any, Optional, Literal

import ollama
from pydantic import BaseModel, ConfigDict, ValidationError
from langgraph.graph import StateGraph, START, END

from database.db import (
    is_slot_available,
    get_appointment_by_id,
    normalize_date,
    normalize_time,
)


# 1. Pydantic model
class AppointmentDetails(BaseModel):

    model_config = ConfigDict(extra="ignore")

    intent: Literal[
        "book",
        "cancel",
        "reschedule",
        "general"
    ] = "general"

    appointment_id: Optional[int] = None

    patient_name: Optional[str] = None
    phone: Optional[str] = None
    appointment_type: Optional[str] = None

    date: Optional[str] = None
    time: Optional[str] = None

    reason: Optional[str] = None

    response: str = "How can I help you with your appointment?"

    availability: Optional[bool] = None
    availability_message: Optional[str] = None


# 2. LangGraph state
class AppointmentState(TypedDict):
    user_message: str
    result: dict[str, Any]


# 3. Understand the user's request
def understand_request(state: AppointmentState):

    try:

        response = ollama.chat(
            model="llama3.2:3b",
            format="json",
            messages=[
                {
                    "role": "system",
                    "content": """
You are an AI appointment management assistant.

Understand the user's request and extract appointment details.

Return ONLY a JSON object with these fields:

{
    "intent": "book, cancel, reschedule or general",
    "appointment_id": null,
    "patient_name": null,
    "phone": null,
    "appointment_type": null,
    "date": null,
    "time": null,
    "reason": null,
    "response": "short polite response"
}

Rules:

1. Identify whether the user wants to book, cancel,
   reschedule, or ask a general question.

2. Never invent patient details or booking IDs.

3. Use null when information is missing.

4. Extract a booking ID only when the user explicitly
   provides one.

5. Use YYYY-MM-DD for dates when the date is unambiguous.

6. Use 24-hour HH:MM:SS for times when unambiguous.

7. For cancellation, extract the existing booking ID.

8. For rescheduling, extract the existing booking ID,
   new date, and new time.

9. Never claim that a booking was created, cancelled,
   or rescheduled.

10. Keep responses short and polite.
"""
                },
                {
                    "role": "user",
                    "content": state["user_message"]
                }
            ]
        )

        result = json.loads(
            response["message"]["content"]
        )

        if not isinstance(result, dict):
            raise ValueError("Expected a JSON object.")

    except Exception as error:

        print("AI understanding error:", repr(error))

        result = {
            "intent": "general",
            "response": (
                "Sorry, I could not understand your request. "
                "Please try again."
            )
        }

    return {"result": result}


# 4. Validate extracted information
def validate_response(state: AppointmentState):

    try:

        appointment = AppointmentDetails.model_validate(
            state["result"]
        )

        result = appointment.model_dump()

    except ValidationError as error:

        print("Pydantic validation error:", error)

        result = AppointmentDetails(
            intent="general",
            response=(
                "Please provide your appointment details again."
            )
        ).model_dump()

    return {"result": result}


# 5. Process the appointment request
def process_request(state: AppointmentState):

    result = state["result"]

    intent = result["intent"]

    # BOOKING REQUEST
    if intent == "book":

        if not result.get("date") or not result.get("time"):

            result["response"] = (
                "Please provide your preferred appointment date "
                "and time."
            )

            return {"result": result}

        try:

            appointment_date = normalize_date(
                result["date"]
            )

            appointment_time = normalize_time(
                result["time"]
            )

            available = is_slot_available(
                appointment_date,
                appointment_time
            )

            result["date"] = appointment_date
            result["time"] = appointment_time
            result["availability"] = available

            if available:

                message = (
                    "This appointment slot appears available. "
                    "Please review your details and confirm "
                    "the booking."
                )

            else:

                message = (
                    "Sorry, this appointment slot is unavailable. "
                    "Please choose another date or time."
                )

            result["availability_message"] = message
            result["response"] = message

        except (ValueError, TypeError) as error:

            print("Booking validation error:", repr(error))

            result["availability"] = None

            result["response"] = (
                "I could not check the requested date or time. "
                "Please verify those details."
            )

    # CANCELLATION REQUEST
    elif intent == "cancel":

        appointment_id = result.get("appointment_id")

        if not appointment_id:

            result["response"] = (
                "Please provide your Booking ID so I can "
                "find the appointment you want to cancel."
            )

            return {"result": result}

        appointment = get_appointment_by_id(
            appointment_id
        )

        if appointment is None:

            result["response"] = (
                f"I could not find Booking ID {appointment_id}. "
                "Please check the ID."
            )

        elif appointment[7] == "Cancelled":

            result["response"] = (
                f"Booking ID {appointment_id} is already cancelled."
            )

        elif appointment[7] == "Rejected":

            result["response"] = (
                f"Booking ID {appointment_id} was rejected "
                "and cannot be cancelled."
            )

        else:

            result["patient_name"] = appointment[1]
            result["date"] = appointment[4]
            result["time"] = appointment[5]

            result["response"] = (
                f"I found Booking ID {appointment_id} for "
                f"{appointment[1]}, scheduled on "
                f"{appointment[4]} at {appointment[5]}. "
                "Please confirm if you want to cancel it."
            )

    # RESCHEDULING REQUEST
    elif intent == "reschedule":

        appointment_id = result.get("appointment_id")

        if not appointment_id:

            result["response"] = (
                "Please provide your existing Booking ID."
            )

            return {"result": result}

        if not result.get("date") or not result.get("time"):

            result["response"] = (
                "Please provide the new appointment date and time."
            )

            return {"result": result}

        appointment = get_appointment_by_id(
            appointment_id
        )

        if appointment is None:

            result["response"] = (
                f"I could not find Booking ID {appointment_id}. "
                "Please check the ID."
            )

            return {"result": result}

        if appointment[7] in ("Cancelled", "Rejected"):

            result["response"] = (
                f"Booking ID {appointment_id} has status "
                f"{appointment[7]} and cannot be rescheduled."
            )

            return {"result": result}

        try:

            new_date = normalize_date(result["date"])
            new_time = normalize_time(result["time"])

            available = is_slot_available(
                new_date,
                new_time,
                exclude_appointment_id=appointment_id
            )

            result["date"] = new_date
            result["time"] = new_time
            result["availability"] = available

            if available:

                result["response"] = (
                    f"Your requested new slot is available for "
                    f"Booking ID {appointment_id}: "
                    f"{new_date} at {new_time}. "
                    "Please confirm if you want to reschedule."
                )

            else:

                result["response"] = (
                    "The requested new slot is unavailable. "
                    "Please choose another date or time."
                )

            result["availability_message"] = result["response"]

        except (ValueError, TypeError) as error:

            print("Rescheduling validation error:", repr(error))

            result["availability"] = None

            result["response"] = (
                "I could not check the new date or time. "
                "Please verify those details."
            )

    # GENERAL REQUEST
    else:

        if not result.get("response"):
            result["response"] = (
                "I can help you book, cancel, or reschedule "
                "an appointment."
            )

    return {"result": result}


# 6. Build the LangGraph workflow
workflow = StateGraph(AppointmentState)

workflow.add_node(
    "understand_request",
    understand_request
)

workflow.add_node(
    "validate_response",
    validate_response
)

workflow.add_node(
    "process_request",
    process_request
)

workflow.add_edge(
    START,
    "understand_request"
)

workflow.add_edge(
    "understand_request",
    "validate_response"
)

workflow.add_edge(
    "validate_response",
    "process_request"
)

workflow.add_edge(
    "process_request",
    END
)

appointment_graph = workflow.compile()


# 7. Function called by app.py
def understand_appointment(user_message):

    initial_state = {
        "user_message": user_message,
        "result": {}
    }

    final_state = appointment_graph.invoke(
        initial_state
    )

    return json.dumps(
        final_state["result"],
        indent=4
    )
