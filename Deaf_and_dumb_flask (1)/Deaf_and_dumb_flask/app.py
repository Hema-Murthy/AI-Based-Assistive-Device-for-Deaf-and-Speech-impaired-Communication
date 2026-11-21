import os
import re
import uuid
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_from_directory
)
from werkzeug.utils import secure_filename

import database as db
from config import (
    SECRET_KEY, APP_TITLE, APP_SUBTITLE, LANGUAGES, STT_LANG_CODES,
    CLASS_GIF_FILES, GIF_DIR, UPLOAD_DIR
)
from utils.tts_web import synthesize

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB uploads

db.init_db()

# ---------------------------------------------------------------------
# Sound classifier - loaded once, app still runs (minus that tab) if
# the trained model isn't present yet.
# ---------------------------------------------------------------------
classifier = None
classifier_error = None
try:
    from utils.audio_classifier import AudioClassifier
    classifier = AudioClassifier()
except Exception as e:  # noqa - we want the app to still boot
    classifier_error = str(e)


def _gif_url_for_label(label):
    m = re.search(r"closest:\s*(.+)\)\s*$", label)
    name = m.group(1) if m else label
    fname = CLASS_GIF_FILES.get(name.strip().lower())
    if fname and os.path.isfile(os.path.join(GIF_DIR, fname)):
        return url_for("static", filename=f"gifs/{fname}")
    return None


# ---------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    return {
        "app_title": APP_TITLE,
        "app_subtitle": APP_SUBTITLE,
        "current_user": db.get_user(session["user_id"]) if session.get("user_id") else None,
        "languages": list(LANGUAGES.keys()),
    }


# ---------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not username or not password:
            flash("Username and password are required.", "warning")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        elif len(password) < 4:
            flash("Password must be at least 4 characters.", "warning")
        else:
            ok, msg = db.register_user(username, email, password)
            flash(msg, "success" if ok else "danger")
            if ok:
                return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.authenticate(username, password)
        if user:
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['username']}.", "success")
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You've been logged out.", "success")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    history = db.get_history(session["user_id"])
    stats = {
        "total": len(history),
        "sound": sum(1 for h in history if h["module"] == "Sound Classification"),
        "tts": sum(1 for h in history if h["module"] == "Text to Speech"),
        "stt": sum(1 for h in history if h["module"] == "Speech to Text"),
    }
    return render_template("dashboard.html", history=history, stats=stats)


@app.route("/dashboard/clear", methods=["POST"])
@login_required
def dashboard_clear():
    db.clear_history(session["user_id"])
    flash("History cleared.", "success")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------
# Predict tool
# ---------------------------------------------------------------------
@app.route("/predict")
@login_required
def predict():
    classes = classifier.classes if classifier else []
    return render_template(
        "predict.html",
        classifier_ready=classifier is not None,
        classifier_error=classifier_error,
        classes=classes,
        stt_lang_codes=STT_LANG_CODES,
    )


def _build_prediction_payload(src, mean_probs, window_probs, starts):
    label, conf, order = classifier.summary(mean_probs)
    probs = [
        {"label": classifier.classes[i], "value": float(mean_probs[i])}
        for i in order
    ]
    timeline = []
    if len(starts) > 1:
        for s, p in zip(starts, window_probs):
            t0 = s / classifier.cfg["sr"]
            k = int(p.argmax())
            timeline.append({
                "start": round(t0, 1),
                "end": round(t0 + classifier.cfg["duration"], 1),
                "label": classifier.classes[k],
                "value": float(p[k]),
            })
    return {
        "ok": True,
        "source": src,
        "label": label,
        "confidence": conf,
        "probs": probs,
        "timeline": timeline,
        "gif_url": _gif_url_for_label(label),
    }


@app.route("/api/predict/file", methods=["POST"])
@login_required
def api_predict_file():
    if classifier is None:
        return jsonify(ok=False, error="Classifier model not loaded."), 503

    f = request.files.get("audio")
    if not f or not f.filename:
        return jsonify(ok=False, error="No file provided."), 400

    filename = secure_filename(f.filename)
    temp_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex[:10]}_{filename}")
    f.save(temp_path)

    try:
        mean_probs, window_probs, starts = classifier.predict_file(temp_path)
    except Exception as e:
        return jsonify(ok=False, error=f"Could not process audio: {e}"), 400
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

    payload = _build_prediction_payload(filename, mean_probs, window_probs, starts)
    db.add_history(session["user_id"], "Sound Classification",
                    filename, payload["label"], payload["confidence"])
    return jsonify(payload)


@app.route("/api/predict/live", methods=["POST"])
@login_required
def api_predict_live():
    if classifier is None:
        return jsonify(ok=False, error="Classifier model not loaded."), 503

    f = request.files.get("audio")
    if not f:
        return jsonify(ok=False, error="No recording received."), 400

    temp_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex[:10]}_live.wav")
    f.save(temp_path)

    try:
        mean_probs, window_probs, starts = classifier.predict_file(temp_path)
    except Exception as e:
        return jsonify(ok=False, error=f"Could not process recording: {e}"), 400
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

    payload = _build_prediction_payload("Live recording", mean_probs, window_probs, starts)
    db.add_history(session["user_id"], "Sound Classification",
                    "Live recording", payload["label"], payload["confidence"])
    return jsonify(payload)


@app.route("/api/tts", methods=["POST"])
@login_required
def api_tts():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    language = data.get("language", "English")

    ok, msg, filename, duration = synthesize(text, language)
    if not ok:
        return jsonify(ok=False, error=msg), 400

    db.add_history(session["user_id"], "Text to Speech",
                    (text[:60] + "...") if len(text) > 60 else text,
                    "Generated", None, language)

    return jsonify(
        ok=True, message=msg, duration=duration,
        audio_url=url_for("static", filename=f"tts/{filename}")
    )


@app.route("/api/stt/log", methods=["POST"])
@login_required
def api_stt_log():
    """Speech-to-text runs client-side via the Web Speech API; this just
    records the result in history so it shows up on the dashboard."""
    data = request.get_json(silent=True) or {}
    transcript = (data.get("transcript") or "").strip()
    language = data.get("language", "English")
    if not transcript:
        return jsonify(ok=False, error="Empty transcript."), 400

    db.add_history(session["user_id"], "Speech to Text",
                    language, transcript, None, language)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
