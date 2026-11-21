import speech_recognition as sr
from config import LANGUAGES


def speech_to_text(language="English", timeout=8, phrase_time_limit=15):
    """
    Record from mic and transcribe with Google Web Speech API.
    Returns (success, message, transcript).
    """
    lang_code = LANGUAGES.get(language, "en")
    r = sr.Recognizer()
    r.energy_threshold = 300
    r.dynamic_energy_threshold = True

    try:
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.6)
            audio = r.listen(source, timeout=timeout,
                             phrase_time_limit=phrase_time_limit)
    except sr.WaitTimeoutError:
        return False, "No speech detected (timeout).", ""
    except Exception as e:
        return False, f"Microphone error: {e}", ""

    try:
        text = r.recognize_google(audio, language=lang_code)
        return True, "Recognized successfully.", text
    except sr.UnknownValueError:
        return False, "Could not understand the audio.", ""
    except sr.RequestError as e:
        return False, f"Google API error: {e}", ""