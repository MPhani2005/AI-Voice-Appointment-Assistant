
import pytest
from database import db


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    # Create a separate temporary database for testing
    test_db_path = tmp_path / "test_appointments.db"

    # Redirect database operations to the temporary database
    monkeypatch.setattr(db, "DATABASE_PATH", test_db_path)

    db.create_table()

    return db


def test_database_booking_operations(test_database):
    database = test_database

    # Create test appointment
    appointment_id = database.save_appointment(
        "Pytest Patient",
        "9999999999",
        "General Checkup",
        "2027-02-10",
        "10:00 AM",
        "Automated test appointment",
    )

    assert appointment_id is not None

    # Verify appointment
    appointment = database.get_appointment_by_id(appointment_id)

    assert appointment is not None
    assert appointment[1] == "Pytest Patient"

    # Check availability
    assert database.is_slot_available(
        "2027-02-10", "10:00 AM"
    ) is False

    assert database.is_slot_available(
        "2027-02-10", "11:00 AM"
    ) is True

    # Test rescheduling
    result = database.reschedule_appointment(
        appointment_id,
        "2027-02-10",
        "12:00 PM",
    )

    assert result == "rescheduled"

    # Test cancellation
    result = database.cancel_appointment(appointment_id)

    assert result == "cancelled"

    # Verify cancellation
    appointment = database.get_appointment_by_id(appointment_id)

    assert appointment[7] == "Cancelled"
