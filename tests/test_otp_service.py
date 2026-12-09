
import re

from security import otp_service


def test_send_otp():
    phone = "+919876543210"

    result = otp_service.send_otp(phone)

    assert result["success"] is True
    assert "DEMO OTP" in result["message"]

    otp_match = re.search(r"\b\d{6}\b", result["message"])
    assert otp_match is not None


def test_verify_otp():
    phone = "+919876543211"

    send_result = otp_service.send_otp(phone)

    assert send_result["success"] is True

    otp_match = re.search(r"\b\d{6}\b", send_result["message"])
    assert otp_match is not None

    otp = otp_match.group()

    verify_result = otp_service.verify_otp(phone, otp)

    assert verify_result["success"] is True


def test_invalid_phone_number():
    result = otp_service.send_otp("12345")

    assert result["success"] is False


def test_invalid_otp():
    phone = "+919876543212"

    otp_service.send_otp(phone)

    result = otp_service.verify_otp(phone, "abc")

    assert result["success"] is False
