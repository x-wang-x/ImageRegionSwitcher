"""
sidebar_right.py
Right panel: crop preview, coordinate info, and Save Crop button.
"""

from __future__ import annotations
from typing import Callable

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk


class RightSidebar(ctk.CTkFrame):
    """
    Right panel containing:
    - Crop preview thumbnail
    - Crop coordinate / size labels
    - "Save Crop" button
    """

    PREVIEW_SIZE = (200, 200)

    def __init__(self, master, on_save_callback: Callable[[], None], **kwargs):
        super().__init__(master, **kwargs)
        self._on_save = on_save_callback
        # Holds a strong reference to the preview PhotoImage so Python's GC
        # never collects it while tkinter still references it by name.
        self._preview_photo: ImageTk.PhotoImage | None = None
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_rowconfigure(5, weight=1)   # spacer
        self.grid_columnconfigure(0, weight=1)

        # --- Section title ---
        ctk.CTkLabel(
            self,
            text="CROP PREVIEW",
            font=("Segoe UI", 10, "bold"),
            text_color="#4fc3f7",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(20, 8))

        # --- Preview box ---
        preview_frame = ctk.CTkFrame(
            self,
            width=self.PREVIEW_SIZE[0] + 8,
            height=self.PREVIEW_SIZE[1] + 8,
            corner_radius=10,
            fg_color="#16213e",
        )
        preview_frame.grid(row=1, column=0, padx=16, pady=(0, 12))
        preview_frame.grid_propagate(False)
        preview_frame.grid_rowconfigure(0, weight=1)
        preview_frame.grid_columnconfigure(0, weight=1)

        # Use a plain tk.Label so we own the PhotoImage lifecycle ourselves.
        # CTkLabel re-creates PhotoImages internally on certain events and can
        # de-reference the old one while tkinter still holds its name → TclError.
        self._preview_label = tk.Label(
            preview_frame,
            text="No selection",
            fg="#444466",
            bg="#16213e",
            font=("Segoe UI", 12),
            compound="center",
        )
        self._preview_label.grid(row=0, column=0, sticky="nsew")

        ctk.CTkFrame(self, height=1, fg_color="#2a2a4a").grid(
            row=2, column=0, sticky="ew", padx=16, pady=(0, 12)
        )

        # --- Coordinate info card ---
        coords_card = ctk.CTkFrame(self, corner_radius=10, fg_color="#16213e")
        coords_card.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 12))
        coords_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            coords_card,
            text="COORDINATES",
            font=("Segoe UI", 10, "bold"),
            text_color="#4fc3f7",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 6))

        labels = [("X", "_lbl_x"), ("Y", "_lbl_y"), ("W", "_lbl_w"), ("H", "_lbl_h")]
        for i, (text, attr) in enumerate(labels, start=1):
            ctk.CTkLabel(
                coords_card,
                text=f"{text}:",
                font=("Segoe UI", 11, "bold"),
                text_color="#888888",
                width=28,
                anchor="w",
            ).grid(row=i, column=0, sticky="w", padx=(12, 4), pady=1)

            lbl = ctk.CTkLabel(
                coords_card,
                text="—",
                font=("Segoe UI", 11),
                anchor="w",
            )
            lbl.grid(row=i, column=1, sticky="w", pady=1)
            setattr(self, attr, lbl)

        # bottom padding
        ctk.CTkLabel(coords_card, text="").grid(row=len(labels) + 1, column=0)

        # --- Save button ---
        self._save_btn = ctk.CTkButton(
            self,
            text="Save Crop",
            command=self._on_save,
            height=42,
            corner_radius=10,
            font=("Segoe UI", 14, "bold"),
            fg_color="#4fc3f7",
            hover_color="#0288d1",
            text_color="#000000",
            state="disabled",
        )
        self._save_btn.grid(row=6, column=0, sticky="sew", padx=16, pady=(0, 20))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_preview(self, pil_image: Image.Image, coords: tuple[int, int, int, int]):
        """
        Display a thumbnail of *pil_image* and show the crop *coords*
        as (orig_x1, orig_y1, orig_x2, orig_y2).
        """
        x1, y1, x2, y2 = coords
        w = abs(x2 - x1)
        h = abs(y2 - y1)

        # Build thumbnail that fits in the preview box.
        thumb = pil_image.copy()
        thumb.thumbnail(self.PREVIEW_SIZE, Image.LANCZOS)

        # Create the new PhotoImage, then assign to self._preview_photo BEFORE
        # configuring the label.  This ensures the old PhotoImage is still alive
        # (via self._preview_photo) while the label transitions, preventing the
        # 'image pyimageN doesn't exist' TclError on subsequent crops.
        new_photo = ImageTk.PhotoImage(thumb)
        self._preview_photo = new_photo          # ← strong reference on self
        self._preview_label.configure(image=self._preview_photo, text="")

        # Update coordinate labels.
        self._lbl_x.configure(text=str(min(x1, x2)))
        self._lbl_y.configure(text=str(min(y1, y2)))
        self._lbl_w.configure(text=str(w))
        self._lbl_h.configure(text=str(h))

        self._save_btn.configure(state="normal")

    def clear(self):
        """Reset preview and coordinate labels."""
        # Set image="" (empty string) to detach the image from the tk.Label
        # BEFORE nulling self._preview_photo; this avoids a stale reference.
        self._preview_label.configure(image="", text="No selection")
        self._preview_photo = None
        for attr in ("_lbl_x", "_lbl_y", "_lbl_w", "_lbl_h"):
            getattr(self, attr).configure(text="—")
        self._save_btn.configure(state="disabled")
