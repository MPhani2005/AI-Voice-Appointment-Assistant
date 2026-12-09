
import os
import tempfile
import pyttsx3


def text_to_speech(text):
    """
    Convert text into speech and return WAV audio bytes.
    Speech is generated locally using pyttsx3.
    """

    if not text or not text.strip():
        return None

    audio_path = None

    try:
        # Create a temporary WAV file
        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        ) as temp_file:
            audio_path = temp_file.name

        # Initialize speech engine
        engine = pyttsx3.init()

        engine.setProperty("rate", 165)
        engine.setProperty("volume", 1.0)

        # Generate speech
        engine.save_to_file(
            text.strip(),
            audio_path
        )

        engine.runAndWait()
        engine.stop()

        # Read generated audio
        with open(audio_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        return audio_bytes

    except Exception as error:
        print("Text-to-speech error:", repr(error))
        return None

    finally:
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except OSError:
                pass
