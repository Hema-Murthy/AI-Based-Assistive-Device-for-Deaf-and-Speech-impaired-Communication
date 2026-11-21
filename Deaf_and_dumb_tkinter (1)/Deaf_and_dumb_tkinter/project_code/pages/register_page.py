import tkinter as tk
from tkinter import messagebox
import database as db


class RegisterPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#0b1c2c")
        self.app = app
        self._build()

    def _build(self):
        card = tk.Frame(self, bg="#0f2537")
        card.place(relx=0.5, rely=0.5, anchor="center", width=440, height=500)

        tk.Label(card, text="Create Account", font=("Helvetica", 22, "bold"),
                 bg="#0f2537", fg="#26a69a").pack(pady=(30, 20))

        def field(label, show=None):
            tk.Label(card, text=label, bg="#0f2537", fg="#cfd8dc",
                     anchor="w").pack(fill="x", padx=40)
            e = tk.Entry(card, font=("Helvetica", 12), show=show)
            e.pack(padx=40, pady=(0, 12), fill="x", ipady=5)
            return e

        self.user_entry = field("Username")
        self.email_entry = field("Email")
        self.pass_entry = field("Password", show="*")
        self.conf_entry = field("Confirm Password", show="*")

        tk.Button(card, text="Register", bg="#26a69a", fg="white",
                  font=("Helvetica", 12, "bold"), bd=0, cursor="hand2",
                  command=self._register).pack(padx=40, pady=(10, 10),
                                               fill="x", ipady=8)

        tk.Button(card, text="← Back to Login", bg="#0f2537", fg="#90a4ae",
                  font=("Helvetica", 10), bd=0, cursor="hand2",
                  command=lambda: self.app.show_page("login")).pack()

    def _register(self):
        u = self.user_entry.get().strip()
        e = self.email_entry.get().strip()
        p = self.pass_entry.get().strip()
        c = self.conf_entry.get().strip()

        if not u or not p:
            messagebox.showwarning("Missing", "Username and password required.")
            return
        if p != c:
            messagebox.showerror("Mismatch", "Passwords do not match.")
            return
        if len(p) < 4:
            messagebox.showwarning("Weak", "Password must be ≥ 4 chars.")
            return

        ok, msg = db.register_user(u, e, p)
        if ok:
            messagebox.showinfo("Success", msg)
            for ent in (self.user_entry, self.email_entry,
                        self.pass_entry, self.conf_entry):
                ent.delete(0, tk.END)
            self.app.show_page("login")
        else:
            messagebox.showerror("Failed", msg)