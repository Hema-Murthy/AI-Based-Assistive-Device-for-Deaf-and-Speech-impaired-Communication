import tkinter as tk
from tkinter import font as tkfont

import database as db
from pages.home_page import HomePage
from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from pages.dashboard_page import DashboardPage
from pages.predict_page import PredictPage
from config import APP_TITLE


class App(tk.Tk):
    WIDTH = 1100
    HEIGHT = 700

    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.minsize(950, 620)
        self.configure(bg="#0b1c2c")

        # center window
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}"
                      f"+{(sw-self.WIDTH)//2}+{(sh-self.HEIGHT)//2}")

        # default font
        try:
            tkfont.nametofont("TkDefaultFont").configure(size=10)
        except Exception:
            pass

        self.current_user = None

        # init db
        db.init_db()

        # create pages
        self.pages = {
            "home":      HomePage(self, self),
            "login":     LoginPage(self, self),
            "register":  RegisterPage(self, self),
            "dashboard": DashboardPage(self, self),
            "predict":   PredictPage(self, self),
        }
        self.current_page_name = None
        self.show_page("home")

    def show_page(self, name):
        if self.current_page_name:
            self.pages[self.current_page_name].pack_forget()

        page = self.pages[name]
        page.pack(fill="both", expand=True)
        self.current_page_name = name

        # hooks
        if hasattr(page, "on_show"):
            page.on_show()


if __name__ == "__main__":
    app = App()
    app.mainloop()