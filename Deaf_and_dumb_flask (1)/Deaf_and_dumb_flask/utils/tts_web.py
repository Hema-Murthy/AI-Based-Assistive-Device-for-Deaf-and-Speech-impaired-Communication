import os
import time
import uuid

from gtts import gTTS
from mutagen.mp3 import MP3

from config import LANGUAGES, TTS_DIR


def synthesize(text, language="English"):
    """
    Convert text -> MP3 with gTTS and save it under static/tts/.

    Unlike the desktop version this never plays audio itself - the
    browser plays the returned file through an <audio> element, so the
    only job here is to generate the file and report its duration.

    Returns (ok, message, filename, duration_seconds).
    """
    text = (text or "").strip()
    if not text:
        return False, "Please enter some text.", None, 0.0

    lang_code = LANGUAGES.get(language, "en")
    filename = f"tts_{uuid.uuid4().hex[:12]}.mp3"
    out_path = os.path.join(TTS_DIR, filename)

    try:
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(out_path)
    except Exception as e:
        return False, f"gTTS error: {e}", None, 0.0

    try:
        duration = MP3(out_path).info.length
    except Exception:
        duration = 0.0

    _cleanup_old_files()
    return True, f"Generated audio ({duration:.1f}s) via gTTS ({language}).", filename, duration


def _cleanup_old_files(max_age_seconds=3600):
    """Best-effort cleanup so static/tts/ doesn't grow unbounded."""
    try:
        now = time.time()
        for name in os.listdir(TTS_DIR):
            path = os.path.join(TTS_DIR, name)
            try:
                if now - os.path.getmtime(path) > max_age_seconds:
                    os.remove(path)
            except OSError:
                pass
    except OSError:
        pass
