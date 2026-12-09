
import sqlite3
from pathlib import Path
from datetime import datetime, time


DATABASE_PATH = Path(__file__).resolve().parent / "appointments.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    return connection


def normalize_time(value):
    """Convert supported time formats into HH:MM:SS."""

    if isinstance(value, time):
        return value.strftime("%H:%M:%S")

    time_value = str(value).strip()

    formats = (
        "%H:%M:%S",
        "%H:%M",
        "%I:%M %p",
        "%I %p",
        "%I:%M:%S %p",
    )

    for time_format in formats:
        try:
            return datetime.strptime(
                time_value,
                time_format
            ).strftime("%H:%M:%S")
        except ValueError:
            continue

    raise ValueError(
        "Invalid time. Use a format such as 10:00 AM or 10:00."
    )


def normalize_date(value):
    """Convert supported date formats into YYYY-MM-DD."""

    date_value = str(value).strip()

    for date_format in (
        "%Y-%m-%d",
        "%Y%m%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
    ):
        try:
            return datetime.strptime(
                date_value,
                date_format
            ).strftime("%Y-%m-%d")
        except ValueError:
            continue

    raise ValueError("Invalid date. Use YYYY-MM-DD.")


def create_table():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (

                appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,

                patient_name TEXT NOT NULL,

                phone TEXT NOT NULL,

                appointment_type TEXT NOT NULL,

                appointment_date TEXT NOT NULL,

                appointment_time TEXT NOT NULL,

                reason TEXT,

                status TEXT DEFAULT 'Pending',

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        connection.commit()

    finally:
        connection.close()


def _slot_available(cursor, appointment_date, appointment_time,
                    exclude_appointment_id=None):

    cursor.execute(
        """
        SELECT appointment_id, appointment_time
        FROM appointments
        WHERE appointment_date = ?
        AND status IN ('Pending', 'Confirmed')
        """,
        (appointment_date,)
    )

    appointments = cursor.fetchall()

    for appointment_id, existing_time in appointments:

        if (
            exclude_appointment_id is not None
            and appointment_id == exclude_appointment_id
        ):
            continue

        try:
            existing_time = normalize_time(existing_time)
        except ValueError:
            continue

        if existing_time == appointment_time:
            return False

    return True


def save_appointment(
    patient_name,
    phone,
    appointment_type,
    appointment_date,
    appointment_time,
    reason
):

    appointment_date = normalize_date(appointment_date)
    appointment_time = normalize_time(appointment_time)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO appointments (
                patient_name,
                phone,
                appointment_type,
                appointment_date,
                appointment_time,
                reason
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                patient_name,
                phone,
                appointment_type,
                appointment_date,
                appointment_time,
                reason
            )
        )

        appointment_id = cursor.lastrowid
        connection.commit()

        return appointment_id

    finally:
        connection.close()


def is_slot_available(
    appointment_date,
    appointment_time,
    exclude_appointment_id=None
):

    appointment_date = normalize_date(appointment_date)
    appointment_time = normalize_time(appointment_time)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        return _slot_available(
            cursor,
            appointment_date,
            appointment_time,
            exclude_appointment_id
        )

    finally:
        connection.close()


def get_appointment_by_id(appointment_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                appointment_id,
                patient_name,
                phone,
                appointment_type,
                appointment_date,
                appointment_time,
                reason,
                status,
                created_at
            FROM appointments
            WHERE appointment_id = ?
            """,
            (appointment_id,)
        )

        return cursor.fetchone()

    finally:
        connection.close()


def cancel_appointment(appointment_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT status
            FROM appointments
            WHERE appointment_id = ?
            """,
            (appointment_id,)
        )

        appointment = cursor.fetchone()

        if appointment is None:
            return "not_found"

        if appointment[0] == "Cancelled":
            return "already_cancelled"

        if appointment[0] == "Rejected":
            return "rejected"

        cursor.execute(
            """
            UPDATE appointments
            SET status = 'Cancelled'
            WHERE appointment_id = ?
            """,
            (appointment_id,)
        )

        connection.commit()

        return "cancelled"

    finally:
        connection.close()


def get_all_appointments():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                appointment_id,
                patient_name,
                phone,
                appointment_type,
                appointment_date,
                appointment_time,
                reason,
                status,
                created_at
            FROM appointments
            ORDER BY appointment_id DESC
            """
        )

        return cursor.fetchall()

    finally:
        connection.close()


def reschedule_appointment(
    appointment_id,
    new_date,
    new_time
):

    new_date = normalize_date(new_date)
    new_time = normalize_time(new_time)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(
            """
            SELECT status
            FROM appointments
            WHERE appointment_id = ?
            """,
            (appointment_id,)
        )

        appointment = cursor.fetchone()

        if appointment is None:
            return "not_found"

        if appointment[0] == "Cancelled":
            return "cancelled"

        if appointment[0] == "Rejected":
            return "rejected"

        available = _slot_available(
            cursor,
            new_date,
            new_time,
            exclude_appointment_id=appointment_id
        )

        if not available:
            return "slot_unavailable"

        cursor.execute(
            """
            UPDATE appointments
            SET appointment_date = ?,
                appointment_time = ?
            WHERE appointment_id = ?
            """,
            (new_date, new_time, appointment_id)
        )

        connection.commit()

        return "rescheduled"

    finally:
        connection.close()


def update_appointment_status(appointment_id, new_status):

    allowed_statuses = ["Confirmed", "Rejected"]

    if new_status not in allowed_statuses:
        return "invalid_status"

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(
            """
            SELECT appointment_date, appointment_time, status
            FROM appointments
            WHERE appointment_id = ?
            """,
            (appointment_id,)
        )

        appointment = cursor.fetchone()

        if appointment is None:
            return "not_found"

        appointment_date, appointment_time, current_status = appointment

        if current_status != "Pending":
            return "not_pending"

        if new_status == "Confirmed":

            appointment_time = normalize_time(appointment_time)

            available = _slot_available(
                cursor,
                appointment_date,
                appointment_time,
                exclude_appointment_id=appointment_id
            )

            if not available:
                return "slot_unavailable"

        cursor.execute(
            """
            UPDATE appointments
            SET status = ?
            WHERE appointment_id = ?
            """,
            (new_status, appointment_id)
        )

        connection.commit()

        return "updated"

    finally:
        connection.close()
