"""
sidebar_left.py
Left panel: Open Image button, file info, and usage instructions.
"""

from __future__ import annotations
from typing import Callable

import customtkinter as ctk


class LeftSidebar(ctk.CTkFrame):
    """
    Left panel containing:
    - App title / logo area
    - "Open Image" button
    - File name and dimension labels
    - Usage instructions
    """

    def __init__(
        self,
        master,
        on_open_callback: Callable[[], None],
        on_ratio_callback: Callable[[str], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        self._on_open = on_open_callback
        self._on_ratio = on_ratio_callback
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_rowconfigure(8, weight=1)   # push instructions to bottom
        self.grid_columnconfigure(0, weight=1)

        # --- Logo / title ---
        logo_frame = ctk.CTkFrame(self, fg_color="transparent")
        logo_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 4))

        ctk.CTkLabel(
            logo_frame,
            text="✂",
            font=("Segoe UI", 32),
            text_color="#4fc3f7",
        ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            logo_frame,
            text="Image\nCropper",
            font=("Segoe UI", 18, "bold"),
            justify="left",
        ).pack(side="left")

        ctk.CTkFrame(self, height=1, fg_color="#2a2a4a").grid(
            row=1, column=0, sticky="ew", padx=16, pady=(8, 16)
        )

        # --- Open button ---
        self._open_btn = ctk.CTkButton(
            self,
            text="Open Image",
            command=self._on_open,
            height=42,
            corner_radius=10,
            font=("Segoe UI", 14, "bold"),
            fg_color="#4fc3f7",
            hover_color="#0288d1",
            text_color="#000000",
        )
        self._open_btn.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 16))

        # --- File info card ---
        info_card = ctk.CTkFrame(self, corner_radius=10, fg_color="#16213e")
        info_card.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 8))
        info_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            info_card,
            text="FILE INFO",
            font=("Segoe UI", 10, "bold"),
            text_color="#4fc3f7",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        self._lbl_filename = ctk.CTkLabel(
            info_card,
            text="No file loaded",
            font=("Segoe UI", 12),
            wraplength=180,
            justify="left",
        )
        self._lbl_filename.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 2))

        self._lbl_dims = ctk.CTkLabel(
            info_card,
            text="—",
            font=("Segoe UI", 11),
            text_color="#888888",
        )
        self._lbl_dims.grid(row=2, column=0, sticky="w", padx=12, pady=(0, 10))

        # --- MD5 checksum card ---
        md5_card = ctk.CTkFrame(self, corner_radius=10, fg_color="#16213e")
        md5_card.grid(row=4, column=0, sticky="ew", padx=16, pady=(0, 8))
        md5_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            md5_card,
            text="MD5 CHECKSUM",
            font=("Segoe UI", 10, "bold"),
            text_color="#4fc3f7",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        self._lbl_md5 = ctk.CTkLabel(
            md5_card,
            text="—",
            font=("Courier New", 10),
            text_color="#888888",
            wraplength=186,
            justify="left",
        )
        self._lbl_md5.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))

        # --- Crop Settings card ---
        settings_card = ctk.CTkFrame(self, corner_radius=10, fg_color="#16213e")
        settings_card.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 8))
        settings_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            settings_card,
            text="CROP SETTINGS",
            font=("Segoe UI", 10, "bold"),
            text_color="#4fc3f7",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))
        
        self._ratio_var = ctk.StringVar(value="Dynamic")
        self._ratio_menu = ctk.CTkOptionMenu(
            settings_card,
            values=["Dynamic", "1:1", "3:2", "4:3", "16:9", "2:3", "3:4", "9:16"],
            variable=self._ratio_var,
            command=self._on_ratio,
            font=("Segoe UI", 12),
            fg_color="#2a2a4a",
            button_color="#3a3a5a",
            button_hover_color="#4a4a6a",
        )
        self._ratio_menu.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))

        # --- Instructions ---
        instructions = (
            "How to use:\n\n"
            "1. Click  Open Image\n"
            "   to load a file.\n\n"
            "2. Click & drag on the\n"
            "   canvas to select a\n"
            "   region.\n\n"
            "3. Click  Save Crop\n"
            "   to export the crop."
        )
        self._lbl_instructions = ctk.CTkLabel(
            self,
            text=instructions,
            font=("Segoe UI", 11),
            text_color="#666688",
            justify="left",
            wraplength=190,
        )
        self._lbl_instructions.grid(
            row=8, column=0, sticky="sw", padx=16, pady=(0, 20)
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_file_info(self, filename: str, width: int, height: int):
        """Update the file name and dimension labels."""
        self._lbl_filename.configure(text=filename)
        self._lbl_dims.configure(text=f"{width} × {height} px")

    def update_md5(self, md5: str) -> None:
        """Update the MD5 label. Pass an empty string to reset to '—'."""
        self._lbl_md5.configure(
            text=md5 if md5 else "—",
            text_color="#cccccc" if md5 else "#888888",
        )
