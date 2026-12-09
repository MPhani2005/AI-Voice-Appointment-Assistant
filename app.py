
import json
import re
import pandas as pd
import streamlit as st

from datetime import date, datetime, time

from voice.speech_to_text import convert_speech_to_text
from voice.text_to_speech import text_to_speech
from ai.appointment_agent import understand_appointment
from admin_auth import admin_login
from security.otp_service import send_otp, verify_otp

from database.db import (
    create_table,
    save_appointment,
    is_slot_available,
    cancel_appointment,
    get_all_appointments,
    reschedule_appointment,
    update_appointment_status,
    normalize_time,
)


# ==================================================
# PAGE CONFIGURATION AND PROFESSIONAL DESIGN
# ==================================================

st.set_page_config(
    page_title="AI Appointment Assistant",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
/* Main page */
.stApp {
    background: #f4f7fb;
    color: #172033;
}

.block-container {
    max-width: 1400px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Main headings and text */
h1, h2, h3, h4 {
    color: #102a43 !important;
    font-weight: 800 !important;
}

p, li, label, .stMarkdown, [data-testid="stCaptionContainer"] {
    color: #243447;
}

/* Sidebar: stronger contrast and dark readable labels */
section[data-testid="stSidebar"] {
    background: #dce6f2 !important;
}

section[data-testid="stSidebar"] * {
    color: #172033 !important;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #102a43 !important;
    font-weight: 650 !important;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    color: #0b57a4 !important;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background: #174ea6 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 700;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #103b80 !important;
    color: #ffffff !important;
}

/* Form fields */
.stTextInput input,
.stTextArea textarea,
.stDateInput input,
.stTimeInput input,
.stNumberInput input {
    color: #172033 !important;
    background: #ffffff !important;
    border-radius: 9px;
}

[data-baseweb="select"] *,
[data-baseweb="popover"] * {
    color: #172033 !important;
}

/* Metrics and bordered containers */
div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    padding: 18px;
    border-radius: 12px;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
}

div[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

div[data-testid="stAlert"] {
    border-radius: 10px;
}

hr {
    border-color: #cbd5e1;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

create_table()


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "voice_booking": None,
    "voice_action": None,
    "voice_transcription": "",
    "voice_form_version": 0,
    "pending_booking": None,
    "otp_sent_for": None,
    "otp_verified_phone": None,
    "demo_otp_message": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def normalize_phone(phone):
    if not isinstance(phone, str):
        return None

    cleaned = re.sub(r"[\s\-()]", "", phone.strip())

    if re.fullmatch(r"[6-9]\d{9}", cleaned):
        return "+91" + cleaned

    if re.fullmatch(r"\+91[6-9]\d{9}", cleaned):
        return cleaned

    return None


def parse_time(value):
    return datetime.strptime(
        normalize_time(value),
        "%H:%M:%S"
    ).time()


def speak_response(message):
    try:
        audio = text_to_speech(message)
        if audio:
            st.audio(audio, format="audio/wav")
    except Exception as error:
        print("Text-to-speech error:", error)


def clear_pending_booking():
    st.session_state.pending_booking = None
    st.session_state.otp_sent_for = None
    st.session_state.otp_verified_phone = None
    st.session_state.demo_otp_message = None


def start_phone_verification(booking):
    st.session_state.pending_booking = booking
    st.session_state.otp_sent_for = None
    st.session_state.otp_verified_phone = None
    st.session_state.demo_otp_message = None


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("🎙️ AI Assistant")
st.sidebar.caption("Appointment Management System")

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Book Appointment",
        "Voice Assistant",
        "Manage Appointment",
        "Admin Dashboard"
    ]
)

st.sidebar.divider()

st.sidebar.info(
    "AI-powered appointment booking using "
    "speech recognition and a local AI model."
)


# ==================================================
# HOME PAGE
# ==================================================

if page == "Home":

    st.title("AI Voice Appointment Assistant")

    st.write(
        "A smart appointment management system "
        "powered by Artificial Intelligence."
    )

    st.markdown("### Welcome!")

    st.write(
        "Use the navigation menu to book appointments, "
        "speak with the AI assistant, manage bookings, "
        "or access the administration dashboard."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        with st.container(border=True):
            st.subheader("📅 Booking")
            st.write(
                "Create appointments with patient details "
                "and availability checking."
            )

    with col2:
        with st.container(border=True):
            st.subheader("🎤 Voice AI")
            st.write(
                "Speak naturally and let AI understand "
                "your appointment request."
            )

    with col3:
        with st.container(border=True):
            st.subheader("🔐 Verification")
            st.write(
                "Verify phone numbers using the local "
                "demonstration OTP workflow."
            )

    st.divider()

    st.subheader("How it works")

    st.markdown("""
    1. Select manual booking or voice booking.
    2. Enter or speak your appointment details.
    3. Review the extracted information.
    4. Verify your phone using the demo OTP.
    5. Submit your appointment.
    6. Admin reviews and approves the appointment.
    """)


# ==================================================
# MANUAL APPOINTMENT BOOKING
# ==================================================

elif page == "Book Appointment":

    st.title("📅 Book an Appointment")

    st.write(
        "Enter your details to request an appointment."
    )

    with st.container(border=True):

        with st.form("manual_booking_form"):

            name = st.text_input("Patient Name")

            phone = st.text_input(
                "Mobile Number",
                placeholder="9876543210"
            )

            appointment_type = st.selectbox(
                "Appointment Type",
                [
                    "General Checkup",
                    "Dental",
                    "Eye Checkup",
                    "Skin Consultation",
                    "Other"
                ]
            )

            appointment_date = st.date_input(
                "Appointment Date",
                min_value=date.today()
            )

            appointment_time = st.time_input(
                "Appointment Time",
                value=time(10, 0)
            )

            reason = st.text_area(
                "Reason for Appointment"
            )

            submitted = st.form_submit_button(
                "Continue to Verification",
                use_container_width=True
            )

    if submitted:

        otp_phone = normalize_phone(phone)

        if not name.strip():
            st.error("Enter the patient name.")

        elif not otp_phone:
            st.error("Enter a valid Indian mobile number.")

        elif not is_slot_available(
            appointment_date.isoformat(),
            appointment_time.strftime("%H:%M:%S")
        ):
            st.error("This appointment slot is unavailable.")

        else:

            start_phone_verification({
                "patient_name": name.strip(),
                "phone": phone.strip(),
                "appointment_type": appointment_type,
                "date": appointment_date.isoformat(),
                "time": appointment_time.strftime("%H:%M:%S"),
                "reason": reason.strip(),
            })

            st.success(
                "Details saved temporarily. "
                "Continue with OTP verification below."
            )


# ==================================================
# VOICE APPOINTMENT ASSISTANT
# ==================================================

elif page == "Voice Assistant":

    st.title("🎤 Voice Appointment Assistant")

    st.write(
        "Record your request and allow the AI assistant "
        "to understand your appointment requirements."
    )

    st.info(
        "Example: I want a general checkup on January 2, 2027 "
        "at 10 AM. My name is Rahul and my phone number "
        "is 9876543210."
    )

    audio_file = st.audio_input(
        "Record your appointment request"
    )

    if audio_file:

        st.audio(
            audio_file.getvalue(),
            format=audio_file.type or "audio/wav"
        )

    if st.button(
        "Understand My Voice Request",
        use_container_width=True
    ):

        if audio_file is None:
            st.warning("Record your voice first.")

        elif not audio_file.getvalue():
            st.error("The audio recording is empty.")

        else:

            try:

                with st.spinner("Converting speech to text..."):
                    transcription = convert_speech_to_text(
                        audio_file
                    )

                if not transcription:
                    st.error("Could not recognize your speech.")

                else:

                    st.session_state.voice_transcription = transcription

                    st.subheader("Recognized Speech")
                    st.info(transcription)

                    with st.spinner("AI is processing your request..."):
                        ai_result = understand_appointment(
                            transcription
                        )

                    result = json.loads(ai_result)
                    intent = result.get("intent", "general")

                    if intent == "book":

                        st.session_state.voice_booking = result
                        st.session_state.voice_action = None
                        st.session_state.voice_form_version += 1

                        st.success(
                            "Appointment details extracted. "
                            "Review them below."
                        )

                    elif intent in ("cancel", "reschedule"):

                        st.session_state.voice_action = result
                        st.session_state.voice_booking = None

                        st.success(
                            "Appointment management request understood."
                        )

                    else:

                        st.info(
                            result.get(
                                "response",
                                "I can help you book, cancel, "
                                "or reschedule appointments."
                            )
                        )

                    speak_response(
                        result.get(
                            "response",
                            "I have processed your request."
                        )
                    )

            except Exception as error:

                st.error("Voice assistant encountered an error.")
                st.exception(error)


    # VOICE BOOKING REVIEW

    if st.session_state.voice_booking is not None:

        booking = st.session_state.voice_booking
        version = st.session_state.voice_form_version

        st.divider()
        st.subheader("Review Extracted Details")

        with st.container(border=True):

            with st.form(f"voice_review_{version}"):

                voice_name = st.text_input(
                    "Patient Name",
                    value=booking.get("patient_name") or "",
                    key=f"voice_name_{version}"
                )

                voice_phone = st.text_input(
                    "Phone Number",
                    value=booking.get("phone") or "",
                    key=f"voice_phone_{version}"
                )

                voice_type = st.text_input(
                    "Appointment Type",
                    value=booking.get("appointment_type") or "",
                    key=f"voice_type_{version}"
                )

                voice_date = st.text_input(
                    "Date (YYYY-MM-DD)",
                    value=booking.get("date") or "",
                    key=f"voice_date_{version}"
                )

                voice_time = st.text_input(
                    "Time (e.g. 10:00 AM)",
                    value=booking.get("time") or "",
                    key=f"voice_time_{version}"
                )

                voice_reason = st.text_area(
                    "Reason",
                    value=booking.get("reason") or "",
                    key=f"voice_reason_{version}"
                )

                voice_submit = st.form_submit_button(
                    "Continue to Verification",
                    use_container_width=True
                )

        if voice_submit:

            otp_phone = normalize_phone(voice_phone)

            try:

                if not voice_name.strip():
                    st.error("Enter the patient name.")

                elif not otp_phone:
                    st.error("Enter a valid Indian mobile number.")

                elif not voice_type.strip():
                    st.error("Enter the appointment type.")

                else:

                    selected_date = date.fromisoformat(
                        voice_date.strip()
                    )

                    selected_time = parse_time(voice_time)

                    if selected_date < date.today():
                        st.error("Select a future date.")

                    elif not is_slot_available(
                        selected_date.isoformat(),
                        selected_time.strftime("%H:%M:%S")
                    ):
                        st.error("The selected slot is unavailable.")

                    else:

                        start_phone_verification({
                            "patient_name": voice_name.strip(),
                            "phone": voice_phone.strip(),
                            "appointment_type": voice_type.strip(),
                            "date": selected_date.isoformat(),
                            "time": selected_time.strftime("%H:%M:%S"),
                            "reason": voice_reason.strip(),
                        })

                        st.session_state.voice_booking = None

                        st.success(
                            "Appointment details are ready for verification."
                        )

                        st.rerun()

            except ValueError:
                st.error(
                    "Enter a valid date and time."
                )

            except Exception as error:
                st.error("Could not prepare the appointment.")
                st.exception(error)


    # VOICE CANCELLATION / RESCHEDULING

    if st.session_state.voice_action is not None:

        action = st.session_state.voice_action

        intent = action.get("intent")
        appointment_id = action.get("appointment_id")

        st.divider()
        st.subheader("Review Appointment Request")

        st.info(
            action.get(
                "response",
                "Please review your request."
            )
        )

        if intent == "cancel" and appointment_id:

            st.warning(
                f"Cancel Booking ID {appointment_id}?"
            )

            if st.button("Confirm Voice Cancellation"):

                result = cancel_appointment(
                    int(appointment_id)
                )

                if result == "cancelled":
                    st.success("Appointment cancelled.")
                    st.session_state.voice_action = None
                    st.rerun()

                else:
                    st.error(f"Cancellation result: {result}")

        elif intent == "reschedule" and appointment_id:

            if action.get("availability") is True:

                st.warning(
                    f"Move Booking ID {appointment_id} to "
                    f"{action.get('date')} at {action.get('time')}?"
                )

                if st.button("Confirm Voice Rescheduling"):

                    result = reschedule_appointment(
                        int(appointment_id),
                        action["date"],
                        action["time"]
                    )

                    if result == "rescheduled":
                        st.success("Appointment rescheduled.")
                        st.session_state.voice_action = None
                        st.rerun()

                    else:
                        st.error(f"Rescheduling result: {result}")

            else:
                st.warning(
                    "The requested slot is unavailable "
                    "or could not be checked."
                )

        if st.button("Discard Voice Request"):
            st.session_state.voice_action = None
            st.rerun()


# ==================================================
# OTP VERIFICATION
# ==================================================

if st.session_state.pending_booking is not None:

    booking = st.session_state.pending_booking
    otp_phone = normalize_phone(booking["phone"])

    st.divider()
    st.header("📱 Phone Verification")

    with st.container(border=True):

        st.write(f"**Patient:** {booking['patient_name']}")
        st.write(f"**Phone:** {booking['phone']}")
        st.write(f"**Appointment:** {booking['appointment_type']}")
        st.write(f"**Date:** {booking['date']}")
        st.write(f"**Time:** {booking['time']}")

        st.warning(
            "Local demonstration OTP only. "
            "This does not send an SMS."
        )

        if st.button(
            "Generate Demo OTP",
            key="generate_otp"
        ):

            result = send_otp(otp_phone)

            if result["success"]:

                st.session_state.otp_sent_for = otp_phone
                st.session_state.otp_verified_phone = None
                st.session_state.demo_otp_message = result["message"]

            else:

                st.error(result["message"])

        if st.session_state.otp_sent_for == otp_phone:

            st.success("Demo OTP generated.")
            st.info(st.session_state.demo_otp_message)

            otp_value = st.text_input(
                "Enter the 6-digit OTP",
                max_chars=6,
                key="booking_otp_input"
            )

            if st.button(
                "Verify OTP",
                key="verify_otp"
            ):

                result = verify_otp(
                    otp_phone,
                    otp_value.strip()
                )

                if result["success"]:

                    st.session_state.otp_verified_phone = otp_phone
                    st.success("Phone number verified.")

                else:

                    st.error(result["message"])

        if st.session_state.otp_verified_phone == otp_phone:

            st.success("You can now submit your appointment.")

            if st.button(
                "Submit Appointment",
                key="final_booking"
            ):

                if not is_slot_available(
                    booking["date"],
                    booking["time"]
                ):

                    st.error(
                        "This appointment slot is no longer available."
                    )

                else:

                    try:

                        appointment_id = save_appointment(
                            booking["patient_name"],
                            booking["phone"],
                            booking["appointment_type"],
                            booking["date"],
                            booking["time"],
                            booking["reason"]
                        )

                        clear_pending_booking()

                        st.success(
                            f"Appointment submitted! "
                            f"Booking ID: {appointment_id}"
                        )

                        st.info(
                            "Your appointment is pending admin approval."
                        )

                        speak_response(
                            f"Your appointment has been submitted. "
                            f"Your booking ID is {appointment_id}."
                        )

                        st.rerun()

                    except Exception as error:

                        st.error("Could not save the appointment.")
                        st.exception(error)

        if st.button(
            "Discard Booking",
            key="discard_booking"
        ):

            clear_pending_booking()
            st.rerun()


# ==================================================
# APPOINTMENT MANAGEMENT
# ==================================================

if page == "Manage Appointment":

    st.title("🔄 Manage Appointments")

    tab1, tab2 = st.tabs([
        "Cancel Appointment",
        "Reschedule Appointment"
    ])

    with tab1:

        with st.container(border=True):

            with st.form("cancel_form"):

                cancel_id = st.number_input(
                    "Booking ID",
                    min_value=1,
                    step=1
                )

                cancel_submit = st.form_submit_button(
                    "Cancel Appointment",
                    use_container_width=True
                )

            if cancel_submit:

                result = cancel_appointment(
                    int(cancel_id)
                )

                if result == "cancelled":
                    st.success("Appointment cancelled.")

                elif result == "not_found":
                    st.error("Booking ID not found.")

                elif result == "already_cancelled":
                    st.warning("Appointment already cancelled.")

                else:
                    st.warning(f"Result: {result}")

    with tab2:

        with st.container(border=True):

            with st.form("reschedule_form"):

                reschedule_id = st.number_input(
                    "Booking ID",
                    min_value=1,
                    step=1,
                    key="reschedule_id"
                )

                new_date = st.date_input(
                    "New Date",
                    min_value=date.today(),
                    key="reschedule_date"
                )

                new_time = st.time_input(
                    "New Time",
                    value=time(10, 0),
                    key="reschedule_time"
                )

                reschedule_submit = st.form_submit_button(
                    "Reschedule Appointment",
                    use_container_width=True
                )

            if reschedule_submit:

                result = reschedule_appointment(
                    int(reschedule_id),
                    new_date.isoformat(),
                    new_time.strftime("%H:%M:%S")
                )

                if result == "rescheduled":
                    st.success("Appointment rescheduled.")

                elif result == "not_found":
                    st.error("Booking ID not found.")

                elif result == "slot_unavailable":
                    st.error("Selected slot is unavailable.")

                else:
                    st.warning(f"Result: {result}")


# ==================================================
# ADMIN DASHBOARD
# ==================================================

elif page == "Admin Dashboard":

    st.title("🔐 Admin Dashboard")

    is_admin = admin_login()

    if is_admin:

        st.success("Administrator login successful.")

        appointments = get_all_appointments()

        if appointments:

            columns = [
                "Booking ID",
                "Patient Name",
                "Phone",
                "Appointment Type",
                "Date",
                "Time",
                "Reason",
                "Status",
                "Created At"
            ]

            df = pd.DataFrame(
                appointments,
                columns=columns
            )

            total = len(df)
            pending = len(df[df["Status"] == "Pending"])
            confirmed = len(df[df["Status"] == "Confirmed"])
            cancelled = len(df[df["Status"] == "Cancelled"])

            st.subheader("Appointment Statistics")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total", total)
            col2.metric("Pending", pending)
            col3.metric("Confirmed", confirmed)
            col4.metric("Cancelled", cancelled)

            st.divider()

            status_filter = st.selectbox(
                "Filter by Status",
                [
                    "All",
                    "Pending",
                    "Confirmed",
                    "Rejected",
                    "Cancelled"
                ]
            )

            if status_filter == "All":
                filtered_df = df
            else:
                filtered_df = df[
                    df["Status"] == status_filter
                ]

            st.subheader("Appointment Records")

            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download Appointment Records",
                data=filtered_df.to_csv(index=False),
                file_name="appointments.csv",
                mime="text/csv"
            )

            st.divider()
            st.subheader("Pending Appointment Approvals")

            pending_appointments = [
                row for row in appointments
                if row[7] == "Pending"
            ]

            if pending_appointments:

                for appointment in pending_appointments:

                    appointment_id = appointment[0]

                    with st.expander(
                        f"Booking #{appointment_id} - {appointment[1]}"
                    ):

                        st.write(f"**Patient:** {appointment[1]}")
                        st.write(f"**Phone:** {appointment[2]}")
                        st.write(f"**Type:** {appointment[3]}")
                        st.write(f"**Date:** {appointment[4]}")
                        st.write(f"**Time:** {appointment[5]}")
                        st.write(f"**Reason:** {appointment[6]}")

                        col1, col2 = st.columns(2)

                        with col1:

                            if st.button(
                                "Approve",
                                key=f"approve_{appointment_id}"
                            ):

                                result = update_appointment_status(
                                    appointment_id,
                                    "Confirmed"
                                )

                                if result == "updated":
                                    st.success("Appointment approved.")

                                elif result == "slot_unavailable":
                                    st.error(
                                        "Another active appointment "
                                        "already occupies this slot."
                                    )

                                else:
                                    st.error(f"Result: {result}")

                                st.rerun()

                        with col2:

                            if st.button(
                                "Reject",
                                key=f"reject_{appointment_id}"
                            ):

                                result = update_appointment_status(
                                    appointment_id,
                                    "Rejected"
                                )

                                if result == "updated":
                                    st.success("Appointment rejected.")

                                else:
                                    st.error(f"Result: {result}")

                                st.rerun()

            else:

                st.info("There are no pending appointments.")

        else:

            st.info("No appointment records are available.")


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "AI Voice Appointment Booking Assistant | "
    "Built with Streamlit, Python, LangGraph, Ollama and SQLite"
)
