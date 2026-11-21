import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "blind_assist_outputs")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DB_PATH = os.path.join(BASE_DIR, "deaf_assist.db")
BACKGROUND_IMAGE = os.path.join(ASSETS_DIR, "background.jpg")

CONFIDENCE_THRESHOLD = 0.50
CONFIG_NAME = "config.json"

APP_TITLE = "Deaf Sound Assistance"
APP_SUBTITLE = "AI-Powered Sound Recognition & Communication"

# Language codes for gTTS / speech_recognition
LANGUAGES = {
    "English": "en",
    "Kannada": "kn",
    "Hindi":   "hi",
}