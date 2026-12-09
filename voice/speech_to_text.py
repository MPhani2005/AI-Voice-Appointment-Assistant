
import os
import tempfile
import traceback
from faster_whisper import WhisperModel

# Load the Whisper model
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


def convert_speech_to_text(audio_file):

    if audio_file is None:
        print("ERROR: No audio file received.")
        return None

    temp_path = None

    try:
        audio_bytes = audio_file.getvalue()

        if not audio_bytes:
            print("ERROR: Audio recording is empty.")
            return None

        mime_type = getattr(audio_file, "type", "") or ""

        extension_map = {
            "audio/wav": ".wav",
            "audio/x-wav": ".wav",
            "audio/webm": ".webm",
            "audio/ogg": ".ogg",
            "audio/mp4": ".mp4",
            "audio/mpeg": ".mp3",
        }

        extension = extension_map.get(
            mime_type.lower(),
            ".wav"
        )

        with tempfile.NamedTemporaryFile(
            suffix=extension,
            delete=False
        ) as temp_file:

            temp_file.write(audio_bytes)
            temp_path = temp_file.name

        print("Audio MIME type:", mime_type)
        print("Audio size:", len(audio_bytes), "bytes")
        print("Starting Faster-Whisper transcription...")

        segments, info = model.transcribe(
            temp_path,
            beam_size=5,
            vad_filter=False
        )

        transcription_parts = []

        for segment in segments:
            if segment.text.strip():
                transcription_parts.append(
                    segment.text.strip()
                )

        transcription = " ".join(
            transcription_parts
        ).strip()

        print("Detected language:", info.language)
        print("Transcription result:", transcription)

        if not transcription:
            print("ERROR: No speech was detected.")
            return None

        return transcription

    except Exception as error:
        print("TRANSCRIPTION ERROR:", repr(error))
        traceback.print_exc()
        return None

    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
