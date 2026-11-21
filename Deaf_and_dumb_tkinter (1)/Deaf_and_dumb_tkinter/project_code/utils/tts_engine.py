import os
import tempfile
import threading

from gtts import gTTS
from mutagen.mp3 import MP3
from config import LANGUAGES


# ----------------------------------------------------------------------
# Lazy pygame initialisation
# ----------------------------------------------------------------------
_pygame = None
_pygame_ready = False
_init_error = ""


def _init_pygame():
    """Initialise pygame.mixer with multiple backend fallbacks.

    Returns True on success, False otherwise.
    Safe to call many times - only the first call does work.
    """
    global _pygame, _pygame_ready, _init_error

    if _pygame_ready:
        return True
    if _init_error:
        return False

    # Prefer DirectSound / MME on Windows to avoid WASAPI issues.
    # Order matters: try the most compatible backends first.
    os.environ.setdefault("SDL_AUDIODRIVER", "directsound")

    try:
        import pygame  # noqa
        _pygame = pygame

        # Try each driver explicitly.
        for drv in ("directsound", "mme", "wasapi", "winmm", ""):
            try:
                if drv:
                    os.environ["SDL_AUDIODRIVER"] = drv
                _pygame.mixer.quit()
                _pygame.mixer.init()
                _pygame_ready = True
                _init_error = ""
                print(f"[TTS] pygame.mixer initialised with driver: "
                      f"{drv or 'default'}")
                return True
            except Exception as e:
                _init_error = str(e)
                continue

        print(f"[TTS] pygame.mixer failed on all drivers: {_init_error}")
        return False

    except Exception as e:
        _init_error = str(e)
        print(f"[TTS] Could not import pygame: {e}")
        return False


def _play_mp3(path):
    """Play an mp3 file, initialising pygame on first use."""
    if not _init_pygame():
        print("[TTS] Audio playback unavailable:", _init_error)
        return False
    try:
        _pygame.mixer.music.load(path)
        _pygame.mixer.music.play()
        return True
    except Exception as e:
        print("[TTS] Playback error:", e)
        return False


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------
def text_to_speech(text, language="English", save_path=None):
    """
    Convert text -> MP3 with gTTS, then play it with pygame.

    Returns (success, message, mp3_path).
    """
    lang_code = LANGUAGES.get(language, "en")
    if not text.strip():
        return False, "Please enter some text.", None

    out_path = save_path or os.path.join(
        tempfile.gettempdir(), f"tts_{abs(hash(text))}.mp3"
    )

    # 1. Generate MP3
    try:
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(out_path)
    except Exception as e:
        return False, f"gTTS error: {e}", None

    # 2. Duration info via mutagen
    try:
        duration = MP3(out_path).info.length
    except Exception:
        duration = 0.0

    # 3. Play asynchronously
    threading.Thread(target=_play_mp3, args=(out_path,),
                     daemon=True).start()

    return True, f"Playing audio ({duration:.1f}s) via gTTS ({language}).", out_path


def stop_playback():
    """Stop any ongoing playback (no-op if mixer isn't ready)."""
    try:
        if _pygame_ready and _pygame is not None:
            _pygame.mixer.music.stop()
    except Exception:
        pass