# Deaf Sound Assistance — Flask edition

This is the same project as the original Tkinter desktop app, rebuilt as a
Flask website: account login, a dashboard with your history, and a predict
tool with three tabs (sound classification, text-to-speech, speech-to-text).

## What changed from the Tkinter version

- **UI**: Tkinter windows → a Flask web app (templates + CSS + a bit of JS),
  with a dark, gradient-accented "genz professional" look.
- **Live sound recording**: the desktop app used `sounddevice` to record from
  the server's own microphone. A web app can't reach your machine's mic from
  the backend, so recording now happens in the **browser** (plain Web Audio
  API, encoded to WAV client-side) and the clip is uploaded for the model to
  score — same `AudioClassifier` logic as before.
- **Speech-to-text**: likewise, this now uses the browser's built-in Web
  Speech API (Chrome works best) instead of a server-side microphone. Results
  are still logged to your history.
- **Text-to-speech**: still uses gTTS to generate an MP3, but instead of
  playing through a desktop audio mixer, the file is served to the page and
  played with a normal `<audio>` element (with a download button).
- Everything else — the SQLite user/history schema, the classifier, the
  class → icon GIF mapping — is unchanged.

## Setup

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Add your trained model (see `blind_assist_outputs/README.txt`), then run:

```bash
python app.py
```

Open **http://127.0.0.1:5000** in Chrome (best support for the microphone
and speech-recognition features). Register an account, log in, and open the
predict tool from the nav bar.

## Notes

- `deaf_assist.db` is created automatically on first run.
- Generated MP3s live in `static/tts/` and are cleaned up automatically after
  about an hour.
- For production use, set a real `DEAF_ASSIST_SECRET_KEY` environment
  variable and run behind a proper WSGI server (gunicorn, waitress, etc.)
  instead of `python app.py`.
