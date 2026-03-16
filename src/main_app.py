"""
main_app.py
Root CTk window — orchestrates all GUI panels and logic module.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from src.gui.canvas_view import CanvasView
from src.gui.sidebar_left import LeftSidebar
from src.gui.sidebar_right import RightSidebar
from src.logic.image_processor import ImageProcessor
from src.logic.checksum import ImageChecksum


class ImageCropperApp(ctk.CTk):
    """
    Main application window.
    Composes LeftSidebar | CanvasView | RightSidebar in a 3-column grid
    and wires all inter-component callbacks.
    """

    WINDOW_TITLE = "Image Cropper"
    MIN_W, MIN_H = 1000, 680
    SIDEBAR_W = 220

    def __init__(self):
        super().__init__()

        self._processor = ImageProcessor()
        self._checksum = ImageChecksum()
        self._current_crop = None   # stores the last cropped PIL image
        self._current_crop_coords = None  # (x1, y1, x2, y2) of the original image

        self._configure_window()
        self._build_layout()

    # ------------------------------------------------------------------
    # Window setup
    # ------------------------------------------------------------------

    def _configure_window(self):
        self.title(self.WINDOW_TITLE)
        self.geometry(f"{self.MIN_W}x{self.MIN_H}")
        self.minsize(self.MIN_W, self.MIN_H)
        self.configure(fg_color="#0f0f23")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, minsize=self.SIDEBAR_W)   # left sidebar
        self.grid_columnconfigure(1, weight=1)                  # canvas (expands)
        self.grid_columnconfigure(2, minsize=self.SIDEBAR_W)   # right sidebar

    # ------------------------------------------------------------------
    # Layout construction
    # ------------------------------------------------------------------

    def _build_layout(self):
        # Left sidebar
        self._left = LeftSidebar(
            self,
            on_open_callback=self._handle_open,
            on_ratio_callback=self._handle_ratio,
            fg_color="#12122a",
            corner_radius=0,
            width=self.SIDEBAR_W,
        )
        self._left.grid(row=0, column=0, sticky="nsew")

        # Vertical divider left
        ctk.CTkFrame(self, width=1, fg_color="#2a2a4a", corner_radius=0).grid(
            row=0, column=0, sticky="nse"
        )

        # Canvas view (centre)
        self._canvas_view = CanvasView(
            self,
            on_selection_callback=self._handle_selection,
            fg_color="#0f0f23",
            corner_radius=0,
        )
        self._canvas_view.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)

        # Vertical divider right
        ctk.CTkFrame(self, width=1, fg_color="#2a2a4a", corner_radius=0).grid(
            row=0, column=2, sticky="nsw"
        )

        # Right sidebar
        self._right = RightSidebar(
            self,
            on_save_callback=self._handle_save,
            fg_color="#12122a",
            corner_radius=0,
            width=self.SIDEBAR_W,
        )
        self._right.grid(row=0, column=2, sticky="nsew")

    # ------------------------------------------------------------------
    # Callback handlers
    # ------------------------------------------------------------------

    def _handle_open(self):
        """Open a file dialog, load the image, and update the UI."""
        path = filedialog.askopenfilename(
            title="Select an Image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return

        try:
            self._processor.load(path)
        except Exception as exc:
            messagebox.showerror("Load Error", f"Could not load image:\n{exc}")
            return

        # Reset state
        self._current_crop = None
        self._current_crop_coords = None
        self._right.clear()
        self._canvas_view.clear_selection()
        self._left.update_md5("")          # clear stale hash

        # Update canvas — wait for canvas to be realised before measuring
        self.update_idletasks()
        cw = self._canvas_view.canvas.winfo_width() or 800
        ch = self._canvas_view.canvas.winfo_height() or 600
        display_img = self._processor.get_display_image(cw, ch)
        self._canvas_view.load_image(display_img)

        # Update left panel info
        w, h = self._processor.original_size
        self._left.update_file_info(self._processor.filename, w, h)

        # Compute MD5 — show placeholder immediately, update when done
        self._left.update_md5("Computing…")
        self.update_idletasks()            # let the label render first
        try:
            md5 = self._checksum.compute(path)
            self._left.update_md5(md5)
        except Exception:
            self._left.update_md5("(error)")

    def _handle_ratio(self, choice: str):
        """Parse aspect ratio choice and update canvas mode."""
        if choice == "Dynamic":
            self._canvas_view.set_aspect_ratio(None)
            return
            
        try:
            w_str, h_str = choice.split(":")
            ratio = float(w_str) / float(h_str)
            self._canvas_view.set_aspect_ratio(ratio)
        except Exception:
            self._canvas_view.set_aspect_ratio(None)

    def _handle_selection(self, cx1: int, cy1: int, cx2: int, cy2: int):
        """Crop in canvas-space coords, update preview."""
        if not self._processor.is_loaded:
            return

        try:
            cropped = self._processor.crop(cx1, cy1, cx2, cy2)
        except Exception as exc:
            messagebox.showerror("Crop Error", f"Could not crop image:\n{exc}")
            return

        if cropped.width == 0 or cropped.height == 0:
            return

        self._current_crop = cropped

        # Convert canvas coords → original-image coords for display
        ox1 = int(min(cx1, cx2) * self._processor.scale_x)
        oy1 = int(min(cy1, cy2) * self._processor.scale_y)
        ox2 = int(max(cx1, cx2) * self._processor.scale_x)
        oy2 = int(max(cy1, cy2) * self._processor.scale_y)
        
        # Store for metadata saving
        self._current_crop_coords = (ox1, oy1, ox2, oy2)
        
        self._right.update_preview(cropped, (ox1, oy1, ox2, oy2))

    def _handle_save(self):
        """Open save dialog and write the cropped image to disk."""
        if self._current_crop is None:
            messagebox.showwarning("No Selection", "Please select a region first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Crop As",
            defaultextension=".png",
            filetypes=[
                ("PNG image", "*.png"),
                ("JPEG image", "*.jpg"),
                ("BMP image", "*.bmp"),
            ],
        )
        if not path:
            return

        try:
            md5 = self._checksum.value
            self._processor.save(
                self._current_crop,
                path,
                md5=md5,
                region=self._current_crop_coords
            )
            messagebox.showinfo("Saved", f"Crop saved to:\n{path}")
        except Exception as exc:
            messagebox.showerror("Save Error", f"Could not save file:\n{exc}")
