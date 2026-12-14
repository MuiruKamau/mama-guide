"""Voice, using Gemini: her speech to text, and our answers to speech.

Claude never hears audio. It only sees the text, so every safety check works the same for voice.
Her recordings are sent to Gemini and not saved by us.

Run once, and again if a fixed reply changes:  python backend/voice.py
"""
import io
import wave

from google import genai
from google.genai import errors, types

import settings  # loads GEMINI_API_KEY
from safety import REPLIES

# The first is the speech model. The free tier allows it only 25 recordings a day,
# so when that runs out the next one is used. It is a little less accurate.
LISTEN_MODELS = ["gemini-3.5-transcribe", "gemini-3.1-flash-lite", "gemini-3.6-flash"]
SPEAK_MODEL = "gemini-3.8-flash-tts"
VOICE = "Kore"
AUDIO_DIR = settings.BACKEND / "audio"
client = genai.Client()  # one connection, kept open

# These never change, so their audio is made in advance: an urgent warning must not wait.
SAVED = ["go_now", "go_now_sw", "system_error"]


def transcribe(audio: bytes, mime_type: str) -> str:
    """Write down what she said, in her own language."""
    request = [
        types.Part.from_bytes(data=audio, mime_type=mime_type),
        "Write down exactly what is said, in the language spoken (English, Swahili or Sheng). "
        "Do not translate. Reply with the words only, or nothing if there is no speech.",
    ]
    for model in LISTEN_MODELS:
        try:
            return (client.models.generate_content(model=model, contents=request).text or "").strip()
        except errors.ClientError as error:
            if error.code != 429 or model == LISTEN_MODELS[-1]:  # 429: this model's limit is used up
                raise


def speak(text: str) -> bytes:
    """Return the text as WAV audio. Fixed replies are played from a saved file."""
    for name in SAVED:
        saved = AUDIO_DIR / f"{name}.wav"
        if text.strip() == REPLIES[name] and saved.exists():
            return saved.read_bytes()
    return _make_audio(text)


def _make_audio(text: str) -> bytes:
    response = client.models.generate_content(
        model=SPEAK_MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE)
                )
            ),
        ),
    )
    sound = response.candidates[0].content.parts[0].inline_data
    if sound.mime_type.startswith("audio/wav"):
        return sound.data
    # Otherwise it is raw sound: one channel, 16 bits, 24,000 samples a second. Add a WAV header.
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(sound.data)
    return file.getvalue()


if __name__ == "__main__":
    AUDIO_DIR.mkdir(exist_ok=True)
    for name in SAVED:
        (AUDIO_DIR / f"{name}.wav").write_bytes(_make_audio(REPLIES[name]))
        print(f"Saved {name}.wav")
