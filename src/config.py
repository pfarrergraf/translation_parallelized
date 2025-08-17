import os
from dotenv import load_dotenv

load_dotenv()

DEEPL_AUTH_KEY = os.getenv("DEEPL_AUTH_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
TTS_VOICE_ID = os.getenv("TTS_VOICE_ID", "Im2Ohyl69T6AzstyhhQJ")  # Default to Ben
TTS_MODEL_ID = os.getenv("TTS_MODEL_ID", "eleven_multilingual_v2")

# Available TTS Voices
TTS_VOICES = {
    "MALE": {
        "Ben": "Im2Ohyl69T6AzstyhhQJ",
        "Declan Sage": "kqVT88a5QfII1HNAEPTJ",
        "Marc": "UgBBYS2sOqTuMpoF3BR0",
    },
    "FEMALE": {
        "Emillia": "Dt2jDzhoZC0pZw5bmy2S",
        "Jessica": "g6xIsTj2HwM6VR4iXFCw",
    },
}

# Available TTS Models
TTS_MODELS = [
    "eleven_v3",
    "eleven_ttv_v3",
    "eleven_multilingual_v2",
    "eleven_flash_v2.5",
    "eleven_flash_v2",
    "eleven_turbo_v2.5",
    "eleven_turbo_v2",
    "eleven_multilingual_sts_v2",
    "eleven_multilingual_ttv_v2",
    "eleven_english_sts_v2",
]

# Application Constants
APP_NAME = "Global-Speak"  # Dynamic application name
SAMPLE_RATE = 16000
POST_SPEECH_SILENCE_DELAY = 0.5  # seconds