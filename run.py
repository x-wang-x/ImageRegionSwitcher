"""
run.py
Entry point — sets CTk appearance and launches the app.
Run with:  .\\venv\\Scripts\\python.exe run.py
"""

import customtkinter as ctk
from src.main_app import ImageCropperApp

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    app = ImageCropperApp()
    app.mainloop()
