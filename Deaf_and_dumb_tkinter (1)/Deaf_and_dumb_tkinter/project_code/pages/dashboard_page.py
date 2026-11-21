import tkinter as tk
from tkinter import ttk, messagebox
import database as db


class DashboardPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#0b1c2c")
        self.app = app
        self._build()

    def _build(self):
        # top bar
        bar = tk.Frame(self, bg="#0f2537", height=60)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        self.welcome_lbl = tk.Label(bar, text="", bg="#0f2537",
                                    fg="#4fc3f7",
                                    font=("Helvetica", 14, "bold"))
        self.welcome_lbl.pack(side="left", padx=20)

        tk.Button(bar, text="Predict", bg="#26a69a", fg="white",
                  bd=0, cursor="hand2", font=("Helvetica", 11, "bold"),
                  command=lambda: self.app.show_page("predict")
                  ).pack(side="right", padx=8, pady=10, ipadx=12, ipady=4)

        tk.Button(bar, text="Refresh", bg="#4fc3f7", fg="#0b1c2c",
                  bd=0, cursor="hand2", font=("Helvetica", 11, "bold"),
                  command=self.refresh).pack(side="right", padx=8, pady=10,
                                             ipadx=12, ipady=4)

        tk.Button(bar, text="Logout", bg="#ef5350", fg="white",
                  bd=0, cursor="hand2", font=("Helvetica", 11, "bold"),
                  command=self._logout
                  ).pack(side="right", padx=8, pady=10, ipadx=12, ipady=4)

        tk.Button(bar, text="Clear History", bg="#ff9800", fg="white",
                  bd=0, cursor="hand2", font=("Helvetica", 11, "bold"),
                  command=self._clear
                  ).pack(side="right", padx=8, pady=10, ipadx=12, ipady=4)

        # table
        table_frame = tk.Frame(self, bg="#0b1c2c")
        table_frame.pack(fill="both", expand=True, padx=15, pady=15)

        cols = ("id", "module", "input_summary", "result",
                "confidence", "language", "timestamp")
        self.tree = ttk.Treeview(table_frame, columns=cols,
                                 show="headings", height=20)

        headings = {
            "id": ("#", 50),
            "module": ("Module", 150),
            "input_summary": ("Input", 250),
            "result": ("Result", 250),
            "confidence": ("Confidence", 100),
            "language": ("Language", 100),
            "timestamp": ("Timestamp", 160),
        }
        for c, (txt, w) in headings.items():
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w, anchor="w")

        sb = ttk.Scrollbar(table_frame, orient="vertical",
                           command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview",
                        background="#0f2537", foreground="white",
                        fieldbackground="#0f2537", rowheight=26)
        style.configure("Treeview.Heading",
                        background="#1c3b52", foreground="#4fc3f7",
                        font=("Helvetica", 10, "bold"))

    def on_show(self):
        user = self.app.current_user
        if user:
            self.welcome_lbl.config(text=f"Welcome, {user['username']}")
        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        user = self.app.current_user
        if not user:
            return
        rows = db.get_history(user["id"])
        for r in rows:
            conf = f"{r['confidence']*100:.1f}%" if r['confidence'] else "-"
            self.tree.insert("", "end", values=(
                r["id"], r["module"], r["input_summary"] or "-",
                r["result"], conf, r["language"] or "-", r["timestamp"]
            ))

    def _clear(self):
        if not self.app.current_user:
            return
        if messagebox.askyesno("Confirm", "Delete all history records?"):
            db.clear_history(self.app.current_user["id"])
            self.refresh()

    def _logout(self):
        self.app.current_user = None
        self.app.show_page("home")