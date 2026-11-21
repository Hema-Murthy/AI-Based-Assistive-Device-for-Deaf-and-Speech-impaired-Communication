import os
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
from config import BACKGROUND_IMAGE, APP_TITLE, APP_SUBTITLE


class HomePage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#0b1c2c")
        self.app = app
        self._bg_photo = None
        self._build()

    def _build(self):
        # background
        try:
            img = Image.open(BACKGROUND_IMAGE)
            img = img.resize((self.app.WIDTH, self.app.HEIGHT))
            self._bg_photo = ImageTk.PhotoImage(img)
            bg = tk.Label(self, image=self._bg_photo)
            bg.place(x=0, y=0, relwidth=1, relheight=1)
            overlay = tk.Frame(self, bg="#000000")
            overlay.place(x=0, y=0, relwidth=1, relheight=1)
            overlay.configure(bg="#0b1c2c")
            overlay.attributes = None
            # Make overlay semi-transparent by using a stipple pattern
            overlay.destroy()
        except Exception:
            bg = tk.Label(self, bg="#0b1c2c")
            bg.place(x=0, y=0, relwidth=1, relheight=1)

        card = tk.Frame(self, bg="#0f2537", bd=0)
        card.place(relx=0.5, rely=0.5, anchor="center", width=760, height=480)

        title_font = tkfont.Font(family="Helvetica", size=30, weight="bold")
        sub_font = tkfont.Font(family="Helvetica", size=14)
        body_font = tkfont.Font(family="Helvetica", size=12)

        tk.Label(card, text=APP_TITLE, font=title_font,
                 bg="#0f2537", fg="#4fc3f7").pack(pady=(30, 5))
        tk.Label(card, text=APP_SUBTITLE, font=sub_font,
                 bg="#0f2537", fg="#cfd8dc").pack(pady=(0, 20))

        details = (
            "This system helps deaf and hard-of-hearing users recognise important\n"
            "environmental sounds in real time, and provides two-way communication\n"
            "through speech-to-text and text-to-speech in English, Kannada & Hindi.\n\n"
            "Recognised sounds:\n"
            "    Alarm Clock • Baby Crying • Door Knock • Doorbell • Fire Alarm\n"
            "    Phone Ringing • Security Alarm • Siren • Vehicle Horn\n\n"
            "Modules:\n"
            "    1.  Sound Classification (file or live microphone)\n"
            "    2.  Text to Speech  (English / Kannada / Hindi)\n"
            "    3.  Speech to Text  (English / Kannada / Hindi)"
        )
        tk.Label(card, text=details, font=body_font, justify="left",
                 bg="#0f2537", fg="#eceff1").pack(padx=40, pady=10)

        btns = tk.Frame(card, bg="#0f2537")
        btns.pack(pady=25)

        tk.Button(btns, text="Login", width=14, bg="#4fc3f7", fg="#0b1c2c",
                  font=("Helvetica", 12, "bold"), bd=0, cursor="hand2",
                  command=lambda: self.app.show_page("login")
                  ).grid(row=0, column=0, padx=10, ipady=6)

        tk.Button(btns, text="Register", width=14, bg="#26a69a", fg="white",
                  font=("Helvetica", 12, "bold"), bd=0, cursor="hand2",
                  command=lambda: self.app.show_page("register")
                  ).grid(row=0, column=1, padx=10, ipady=6)

        tk.Button(btns, text="Exit", width=14, bg="#ef5350", fg="white",
                  font=("Helvetica", 12, "bold"), bd=0, cursor="hand2",
                  command=self.app.destroy
                  ).grid(row=0, column=2, padx=10, ipady=6)