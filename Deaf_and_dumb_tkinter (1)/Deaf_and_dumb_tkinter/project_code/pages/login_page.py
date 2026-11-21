import tkinter as tk
from tkinter import messagebox
import database as db


class LoginPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#0b1c2c")
        self.app = app
        self._build()

    def _build(self):
        card = tk.Frame(self, bg="#0f2537", bd=0)
        card.place(relx=0.5, rely=0.5, anchor="center", width=420, height=420)

        tk.Label(card, text="Login", font=("Helvetica", 24, "bold"),
                 bg="#0f2537", fg="#4fc3f7").pack(pady=(30, 20))

        tk.Label(card, text="Username", bg="#0f2537", fg="#cfd8dc",
                 anchor="w").pack(fill="x", padx=40)
        self.user_entry = tk.Entry(card, font=("Helvetica", 12))
        self.user_entry.pack(padx=40, pady=(0, 12), fill="x", ipady=5)

        tk.Label(card, text="Password", bg="#0f2537", fg="#cfd8dc",
                 anchor="w").pack(fill="x", padx=40)
        self.pass_entry = tk.Entry(card, font=("Helvetica", 12), show="*")
        self.pass_entry.pack(padx=40, pady=(0, 20), fill="x", ipady=5)

        tk.Button(card, text="Login", bg="#4fc3f7", fg="#0b1c2c",
                  font=("Helvetica", 12, "bold"), bd=0, cursor="hand2",
                  command=self._login).pack(padx=40, fill="x", ipady=8)

        tk.Button(card, text="← Back to Home", bg="#0f2537", fg="#90a4ae",
                  font=("Helvetica", 10), bd=0, cursor="hand2",
                  command=lambda: self.app.show_page("home")
                  ).pack(pady=15)

        tk.Button(card, text="New user? Register here", bg="#0f2537",
                  fg="#26a69a", font=("Helvetica", 10, "underline"),
                  bd=0, cursor="hand2",
                  command=lambda: self.app.show_page("register")
                  ).pack()

    def _login(self):
        u = self.user_entry.get().strip()
        p = self.pass_entry.get().strip()
        if not u or not p:
            messagebox.showwarning("Missing", "Enter username and password.")
            return
        user = db.authenticate(u, p)
        if user:
            self.app.current_user = user
            self.user_entry.delete(0, tk.END)
            self.pass_entry.delete(0, tk.END)
            self.app.show_page("dashboard")
        else:
            messagebox.showerror("Login failed", "Invalid username or password.")