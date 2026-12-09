
import re
import secrets
import time

otp_store = {}

OTP_EXPIRY_SECONDS = 300
MAX_ATTEMPTS = 5


def valid_phone_number(phone):
    if not isinstance(phone, str):
        return False

    return bool(re.fullmatch(r"\+[1-9]\d{7,14}", phone.strip()))


def send_otp(phone):
    if not valid_phone_number(phone):
        return {
            "success": False,
            "message": "Invalid international phone number."
        }

    phone = phone.strip()
    otp = str(secrets.randbelow(900000) + 100000)

    otp_store[phone] = {
        "otp": otp,
        "created_at": time.time(),
        "attempts": 0
    }

    return {
        "success": True,
        "message": f"Your DEMO OTP is: {otp}. It expires in 5 minutes."
    }


def verify_otp(phone, otp):
    if not valid_phone_number(phone):
        return {"success": False, "message": "Invalid phone number."}

    if not isinstance(otp, str) or not re.fullmatch(r"\d{6}", otp.strip()):
        return {"success": False, "message": "Enter a valid 6-digit OTP."}

    phone = phone.strip()
    record = otp_store.get(phone)

    if not record:
        return {"success": False, "message": "No OTP found. Request a new OTP."}

    if time.time() - record["created_at"] > OTP_EXPIRY_SECONDS:
        otp_store.pop(phone, None)
        return {"success": False, "message": "OTP expired. Request a new OTP."}

    if record["attempts"] >= MAX_ATTEMPTS:
        otp_store.pop(phone, None)
        return {"success": False, "message": "Too many attempts. Request a new OTP."}

    if not secrets.compare_digest(record["otp"], otp.strip()):
        record["attempts"] += 1
        return {"success": False, "message": "Incorrect OTP. Try again."}

    otp_store.pop(phone, None)
    return {"success": True, "message": "Phone number verified successfully."}
