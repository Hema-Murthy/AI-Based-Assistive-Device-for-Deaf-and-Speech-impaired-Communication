import os
import re
import threading
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from PIL import Image, ImageTk, ImageSequence

from config import LANGUAGES, ASSETS_DIR
import database as db
from utils.audio_classifier import AudioClassifier
from utils.tts_engine import text_to_speech, stop_playback
from utils.stt_engine import speech_to_text


# Predicted-class -> animated icon shown on the result page.
# Keys are matched case-insensitively against the classifier's label text.
GIF_DIR = os.path.join(ASSETS_DIR, "gifs")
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
GIF_DISPLAY_SIZE = (170, 170)


class PredictPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#0b1c2c")
        self.app = app
        self.classifier = None
        self._gif_cache = {}       # path -> (frames, delay_ms)
        self._gif_frames = None
        self._gif_delay = 80
        self._gif_idx = 0
        self._gif_after_id = None
        self._load_classifier()
        self._build()

    # ------------------------------------------------------------------
    def _load_classifier(self):
        try:
            self.classifier = AudioClassifier()
        except Exception as e:
            self.classifier = None
            self._load_error = str(e)

    # ------------------------------------------------------------------
    def _build(self):
        bar = tk.Frame(self, bg="#0f2537", height=50)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="Predict & Communicate", bg="#0f2537",
                 fg="#4fc3f7", font=("Helvetica", 14, "bold")
                 ).pack(side="left", padx=20)

        tk.Button(bar, text="← Dashboard", bg="#4fc3f7", fg="#0b1c2c",
                  bd=0, cursor="hand2", font=("Helvetica", 10, "bold"),
                  command=lambda: self.app.show_page("dashboard")
                  ).pack(side="right", padx=15, pady=10, ipadx=10, ipady=3)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_sound = tk.Frame(self.notebook, bg="#0f2537")
        self.tab_tts   = tk.Frame(self.notebook, bg="#0f2537")
        self.tab_stt   = tk.Frame(self.notebook, bg="#0f2537")

        self.notebook.add(self.tab_sound, text="   Sound Classification   ")
        self.notebook.add(self.tab_tts,   text="   Text to Speech   ")
        self.notebook.add(self.tab_stt,   text="   Speech to Text   ")

        self._build_sound_tab()
        self._build_tts_tab()
        self._build_stt_tab()

        if self.classifier is None:
            messagebox.showwarning(
                "Model not loaded",
                "Could not load the sound classifier model.\n\n"
                f"Reason: {self._load_error}\n\n"
                "Make sure blind_assist_outputs/ with config.json and the .h5 "
                "model sits next to main.py."
            )

    # ==================================================================
    # TAB 1: SOUND CLASSIFICATION
    # ==================================================================
    def _build_sound_tab(self):
        f = self.tab_sound

        tk.Label(f, text="Recognise Environmental Sounds", bg="#0f2537",
                 fg="#4fc3f7", font=("Helvetica", 14, "bold")
                 ).pack(pady=(15, 5))

        if self.classifier:
            tk.Label(f,
                     text="Model loaded • Classes: " +
                          ", ".join(self.classifier.classes),
                     bg="#0f2537", fg="#b0bec5",
                     font=("Helvetica", 9), wraplength=900
                     ).pack(pady=(0, 10))

        row = tk.Frame(f, bg="#0f2537")
        row.pack(pady=10)

        tk.Button(row, text="📁  Classify Audio FILE", width=24,
                  bg="#4fc3f7", fg="#0b1c2c",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=self._predict_file
                  ).grid(row=0, column=0, padx=10, ipady=8)

        tk.Button(row, text="🎤  Record LIVE (5s)", width=24,
                  bg="#26a69a", fg="white",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=self._predict_live
                  ).grid(row=0, column=1, padx=10, ipady=8)

        result_area = tk.Frame(f, bg="#0f2537")
        result_area.pack(fill="both", expand=True, padx=20, pady=(10, 15))

        left = tk.Frame(result_area, bg="#0f2537")
        left.pack(side="left", fill="both", expand=True)

        tk.Label(left, text="Result", bg="#0f2537", fg="#cfd8dc",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 2))

        self.sound_result = scrolledtext.ScrolledText(
            left, height=18, font=("Consolas", 11),
            bg="#0b1c2c", fg="#e0f7fa", insertbackground="white",
            wrap="word", bd=0
        )
        self.sound_result.pack(fill="both", expand=True)

        # Right-hand panel: animated icon for the detected sound class
        right = tk.Frame(result_area, bg="#0f2537", width=200)
        right.pack(side="right", fill="y", padx=(15, 0))
        right.pack_propagate(False)

        tk.Label(right, text="Detected Sound", bg="#0f2537", fg="#cfd8dc",
                 font=("Helvetica", 11, "bold")).pack(pady=(0, 8))

        self.gif_label = tk.Label(right, bg="#0b1c2c",
                                   width=GIF_DISPLAY_SIZE[0],
                                   height=GIF_DISPLAY_SIZE[1])
        self.gif_label.pack(pady=(0, 8))

        self.gif_class_label = tk.Label(right, text="—", bg="#0f2537",
                                        fg="#4fc3f7", font=("Helvetica", 12, "bold"),
                                        wraplength=180, justify="center")
        self.gif_class_label.pack()

    def _sound_show(self, text):
        self.sound_result.delete("1.0", tk.END)
        self.sound_result.insert(tk.END, text)

    # ------------------------------------------------------------------
    # Animated class icon
    # ------------------------------------------------------------------
    def _resolve_gif_path(self, label):
        """Map a predicted label (incl. 'Uncertain (closest: X)') to a gif path."""
        m = re.search(r"closest:\s*(.+)\)\s*$", label)
        name = m.group(1) if m else label
        fname = CLASS_GIF_FILES.get(name.strip().lower())
        if not fname:
            return None
        path = os.path.join(GIF_DIR, fname)
        return path if os.path.isfile(path) else None

    def _load_gif_frames(self, path):
        im = Image.open(path)
        frames = [
            ImageTk.PhotoImage(
                frame.convert("RGBA").resize(GIF_DISPLAY_SIZE, Image.LANCZOS)
            )
            for frame in ImageSequence.Iterator(im)
        ]
        delay = im.info.get("duration", 80) or 80
        return frames, max(int(delay), 30)

    def _show_gif(self, label):
        """Update the result-page icon to match the predicted class."""
        if self._gif_after_id is not None:
            self.after_cancel(self._gif_after_id)
            self._gif_after_id = None

        self.gif_class_label.config(text=label)

        path = self._resolve_gif_path(label)
        if not path:
            self.gif_label.config(image="")
            self._gif_frames = None
            return

        if path not in self._gif_cache:
            try:
                self._gif_cache[path] = self._load_gif_frames(path)
            except Exception:
                self.gif_label.config(image="")
                self._gif_frames = None
                return

        self._gif_frames, self._gif_delay = self._gif_cache[path]
        self._gif_idx = 0
        self._animate_gif()

    def _animate_gif(self):
        if not self._gif_frames:
            return
        frame = self._gif_frames[self._gif_idx]
        self.gif_label.config(image=frame)
        self._gif_idx = (self._gif_idx + 1) % len(self._gif_frames)
        self._gif_after_id = self.after(self._gif_delay, self._animate_gif)

    def _predict_file(self):
        if not self.classifier:
            messagebox.showerror("No model", "Classifier model not loaded.")
            return
        path = filedialog.askopenfilename(
            title="Choose audio file",
            filetypes=[("Audio", "*.wav *.mp3 *.flac *.ogg *.m4a"),
                       ("All", "*.*")]
        )
        if not path:
            return

        self._sound_show("⏳ Processing file...\n")
        threading.Thread(target=self._run_file_prediction,
                         args=(path,), daemon=True).start()

    def _run_file_prediction(self, path):
        try:
            mean_probs, window_probs, starts = self.classifier.predict_file(path)
        except Exception as e:
            self.after(0, lambda: self._sound_show(f"❌ Error: {e}"))
            return

        label, conf, order = self.classifier.summary(mean_probs)
        txt = self._format_prediction(
            os.path.basename(path), label, conf, order,
            mean_probs, window_probs, starts
        )
        self.after(0, lambda: self._sound_show(txt))
        self.after(0, lambda: self._show_gif(label))

        db.add_history(self.app.current_user["id"], "Sound Classification",
                       os.path.basename(path), label, conf)

    def _predict_live(self):
        if not self.classifier:
            messagebox.showerror("No model", "Classifier model not loaded.")
            return
        try:
            import sounddevice as sd  # noqa
            import soundfile as sf    # noqa
        except Exception:
            messagebox.showerror("Missing package",
                                 "Install sounddevice and soundfile:\n"
                                 "pip install sounddevice soundfile")
            return

        self._sound_show("🎤 Recording 5 seconds... make the sound NOW!\n")
        threading.Thread(target=self._run_live_prediction, daemon=True).start()

    def _run_live_prediction(self, seconds=5.0):
        try:
            import sounddevice as sd
            import soundfile as sf
            sr = self.classifier.cfg["sr"]
            rec = sd.rec(int(seconds * sr), samplerate=sr,
                         channels=1, dtype="float32")
            sd.wait()
            y = rec[:, 0]
            try:
                sf.write(os.path.join(tempfile.gettempdir(),
                                      "live_rec.wav"), y, sr)
            except Exception:
                pass
            mean_probs, window_probs, starts = self.classifier.predict_waveform(y)
        except Exception as e:
            self.after(0, lambda: self._sound_show(f"❌ Recording error: {e}"))
            return

        label, conf, order = self.classifier.summary(mean_probs)
        txt = self._format_prediction(
            "Live recording (5s)", label, conf, order,
            mean_probs, window_probs, starts
        )
        self.after(0, lambda: self._sound_show(txt))
        self.after(0, lambda: self._show_gif(label))

        db.add_history(self.app.current_user["id"], "Sound Classification",
                       "Live recording", label, conf)

    def _format_prediction(self, src, label, conf, order,
                           mean_probs, window_probs, starts):
        lines = []
        lines.append("=" * 60)
        lines.append(f"  Source : {src}")
        lines.append(f"  Result : {label}")
        lines.append(f"  Confidence : {conf*100:.1f}%")
        lines.append("=" * 60)
        lines.append("")
        lines.append("  Probability per class:")
        for i in order:
            bar = "█" * int(round(mean_probs[i] * 30))
            lines.append(f"    {self.classifier.classes[i]:<18}"
                         f"{mean_probs[i]*100:6.2f}%  {bar}")
        if len(starts) > 1:
            lines.append("")
            lines.append("  Timeline:")
            for s, p in zip(starts, window_probs):
                t0 = s / self.classifier.cfg["sr"]
                k = int(p.argmax())
                lines.append(
                    f"    {t0:5.1f}s - {t0+self.classifier.cfg['duration']:5.1f}s"
                    f" : {self.classifier.classes[k]:<18} {p[k]*100:5.1f}%"
                )
        return "\n".join(lines)

    # ==================================================================
    # TAB 2: TEXT TO SPEECH
    # ==================================================================
    def _build_tts_tab(self):
        f = self.tab_tts

        tk.Label(f, text="Text  →  Speech", bg="#0f2537",
                 fg="#4fc3f7", font=("Helvetica", 14, "bold")
                 ).pack(pady=(15, 10))

        lang_row = tk.Frame(f, bg="#0f2537")
        lang_row.pack(pady=5)
        tk.Label(lang_row, text="Language:", bg="#0f2537",
                 fg="#cfd8dc", font=("Helvetica", 11)).pack(side="left", padx=5)
        self.tts_lang = ttk.Combobox(lang_row, values=list(LANGUAGES.keys()),
                                     state="readonly", width=15)
        self.tts_lang.current(0)
        self.tts_lang.pack(side="left")

        tk.Label(f, text="Enter text:", bg="#0f2537", fg="#cfd8dc",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", padx=20,
                                                      pady=(15, 2))

        self.tts_input = scrolledtext.ScrolledText(
            f, height=8, font=("Helvetica", 12),
            bg="#0b1c2c", fg="#e0f7fa", insertbackground="white",
            wrap="word", bd=0
        )
        self.tts_input.pack(fill="x", padx=20)

        btn_row = tk.Frame(f, bg="#0f2537")
        btn_row.pack(pady=15)

        tk.Button(btn_row, text="🔊  Speak", width=18,
                  bg="#4fc3f7", fg="#0b1c2c",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=self._tts_speak
                  ).grid(row=0, column=0, padx=8, ipady=6)

        tk.Button(btn_row, text="⏹  Stop", width=14,
                  bg="#ef5350", fg="white",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=stop_playback
                  ).grid(row=0, column=1, padx=8, ipady=6)

        tk.Button(btn_row, text="💾  Save as MP3", width=18,
                  bg="#26a69a", fg="white",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=self._tts_save
                  ).grid(row=0, column=2, padx=8, ipady=6)

        tk.Label(f, text="Status", bg="#0f2537", fg="#cfd8dc",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", padx=20,
                                                      pady=(10, 2))
        self.tts_status = scrolledtext.ScrolledText(
            f, height=6, font=("Consolas", 10),
            bg="#0b1c2c", fg="#b2ff59", wrap="word", bd=0
        )
        self.tts_status.pack(fill="both", expand=True, padx=20, pady=(0, 15))

    def _tts_status_show(self, text):
        self.tts_status.delete("1.0", tk.END)
        self.tts_status.insert(tk.END, text)

    def _tts_speak(self):
        text = self.tts_input.get("1.0", tk.END).strip()
        lang = self.tts_lang.get()
        if not text:
            messagebox.showwarning("Empty", "Please type something first.")
            return

        self._tts_status_show(f"⏳ Generating audio in {lang} ...")
        def worker():
            ok, msg, mp3 = text_to_speech(text, lang)
            self.after(0, lambda: self._tts_status_show(
                ("✅ " if ok else "❌ ") + msg
                + (f"\n\nFile: {mp3}" if mp3 else "")
            ))
            if ok:
                db.add_history(self.app.current_user["id"], "Text to Speech",
                               (text[:60] + "...") if len(text) > 60 else text,
                               "Played", None, lang)
        threading.Thread(target=worker, daemon=True).start()

    def _tts_save(self):
        text = self.tts_input.get("1.0", tk.END).strip()
        lang = self.tts_lang.get()
        if not text:
            messagebox.showwarning("Empty", "Please type something first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".mp3",
            filetypes=[("MP3", "*.mp3")]
        )
        if not path:
            return
        self._tts_status_show("⏳ Saving MP3 ...")
        def worker():
            ok, msg, mp3 = text_to_speech(text, lang, save_path=path)
            self.after(0, lambda: self._tts_status_show(
                ("✅ Saved: " if ok else "❌ ") + (path if ok else msg)
            ))
            if ok:
                db.add_history(self.app.current_user["id"], "Text to Speech",
                               (text[:60] + "...") if len(text) > 60 else text,
                               "Saved MP3", None, lang)
        threading.Thread(target=worker, daemon=True).start()

    # ==================================================================
    # TAB 3: SPEECH TO TEXT
    # ==================================================================
    def _build_stt_tab(self):
        f = self.tab_stt

        tk.Label(f, text="Speech  →  Text", bg="#0f2537",
                 fg="#4fc3f7", font=("Helvetica", 14, "bold")
                 ).pack(pady=(15, 10))

        lang_row = tk.Frame(f, bg="#0f2537")
        lang_row.pack(pady=5)
        tk.Label(lang_row, text="Language:", bg="#0f2537",
                 fg="#cfd8dc", font=("Helvetica", 11)).pack(side="left", padx=5)
        self.stt_lang = ttk.Combobox(lang_row, values=list(LANGUAGES.keys()),
                                     state="readonly", width=15)
        self.stt_lang.current(0)
        self.stt_lang.pack(side="left")

        tk.Label(f, text="Click 'Start Listening' and speak clearly. "
                         "Stop automatically after you finish.",
                 bg="#0f2537", fg="#b0bec5",
                 font=("Helvetica", 10)).pack(pady=10)

        btn_row = tk.Frame(f, bg="#0f2537")
        btn_row.pack(pady=5)

        tk.Button(btn_row, text="🎤  Start Listening", width=20,
                  bg="#26a69a", fg="white",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=self._stt_listen
                  ).grid(row=0, column=0, padx=8, ipady=6)

        tk.Button(btn_row, text="🗑  Clear", width=14,
                  bg="#ef5350", fg="white",
                  font=("Helvetica", 11, "bold"), bd=0, cursor="hand2",
                  command=lambda: self.stt_output.delete("1.0", tk.END)
                  ).grid(row=0, column=1, padx=8, ipady=6)

        tk.Label(f, text="You said:", bg="#0f2537", fg="#cfd8dc",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", padx=20,
                                                      pady=(15, 2))
        self.stt_output = scrolledtext.ScrolledText(
            f, height=12, font=("Helvetica", 13),
            bg="#0b1c2c", fg="#e0f7fa", wrap="word", bd=0
        )
        self.stt_output.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.stt_status = tk.Label(f, text="", bg="#0f2537",
                                   fg="#b2ff59", font=("Helvetica", 10))
        self.stt_status.pack(pady=(0, 15))

    def _stt_listen(self):
        lang = self.stt_lang.get()
        self.stt_status.config(text=f"🎤 Listening in {lang} ... speak now",
                               fg="#ffeb3b")
        self.stt_output.delete("1.0", tk.END)

        def worker():
            ok, msg, text = speech_to_text(lang, timeout=8,
                                           phrase_time_limit=15)
            def update():
                if ok:
                    self.stt_output.insert(tk.END, text)
                    self.stt_status.config(text="✅ " + msg, fg="#b2ff59")
                    db.add_history(self.app.current_user["id"],
                                   "Speech to Text",
                                   lang, text, None, lang)
                else:
                    self.stt_status.config(text="❌ " + msg, fg="#ef5350")
            self.after(0, update)

        threading.Thread(target=worker, daemon=True).start()