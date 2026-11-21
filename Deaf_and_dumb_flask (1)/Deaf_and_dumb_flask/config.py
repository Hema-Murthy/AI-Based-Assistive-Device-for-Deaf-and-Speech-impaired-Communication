import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "blind_assist_outputs")
STATIC_DIR = os.path.join(BASE_DIR, "static")
GIF_DIR = os.path.join(STATIC_DIR, "gifs")
TTS_DIR = os.path.join(STATIC_DIR, "tts")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(BASE_DIR, "deaf_assist.db")

os.makedirs(TTS_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

CONFIDENCE_THRESHOLD = 0.50
CONFIG_NAME = "config.json"

APP_TITLE = "Deaf Sound Assistance"
APP_SUBTITLE = "AI-powered sound recognition & two-way communication"

SECRET_KEY = os.environ.get("DEAF_ASSIST_SECRET_KEY", "dev-secret-change-me")

# gTTS language codes
LANGUAGES = {
    "English": "en",
    "Kannada": "kn",
    "Hindi": "hi",
}

# BCP-47 codes for the browser's Web Speech API (speech-to-text)
STT_LANG_CODES = {
    "English": "en-IN",
    "Kannada": "kn-IN",
    "Hindi": "hi-IN",
}

# Predicted class -> animated icon shown on the result page.
# Keys are matched case-insensitively against the classifier's label text.
CLASS_GIF_FILES = {
    "fire alarm":     "Fire_alarm.gif",
    "phone ringing":  "Phone_ringing.gif",
    "alarm clock":    "alaram_clock.gif",
    "vehicle horn":   "Vehicle_horn.gif",
    "security alarm": "Security_alarm.gif",
    "door knock":     "door_knock.gif",
    "siren":          "Siren.gif",
    "baby crying":    "baby_cry.gif",
    "doorbell":       "Doorbell.gif",
}
