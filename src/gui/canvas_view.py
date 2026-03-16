"""
canvas_view.py
CTkFrame containing a tk.Canvas that displays an image and supports
rubber-band region selection via mouse drag.
"""

from __future__ import annotations
from typing import Callable

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk


class CanvasView(ctk.CTkFrame):
    """
    Displays a PIL image on a tk.Canvas.
    Fires on_selection_callback(x1, y1, x2, y2) in image-display-space coords
    (relative to the image top-left, not the canvas origin)
    when the user finishes a drag-select.
    """

    RECT_TAG = "selection"
    SELECT_COLOR = "#4fc3f7"      # light-blue outline
    SELECT_DASH = (6, 3)

    def __init__(
        self,
        master,
        on_selection_callback: Callable[[int, int, int, int], None],
        **kwargs,
    ):
        super().__init__(master, **kwargs)
        self._on_selection = on_selection_callback
        self._photo: ImageTk.PhotoImage | None = None

        # Drag state
        self._drag_start: tuple[int, int] | None = None
        self._has_selection = False

        # Image position on the canvas (top-left corner in canvas-space).
        # Updated every time load_image() is called.
        self._img_offset_x: int = 0
        self._img_offset_y: int = 0
        self._img_display_w: int = 0
        self._img_display_h: int = 0

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self,
            bg="#1a1a2e",
            cursor="crosshair",
            highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

        # Placeholder label shown when no image is loaded
        self._placeholder = self.canvas.create_text(
            0, 0,
            text="Open an image to get started",
            fill="#555577",
            font=("Segoe UI", 14),
            anchor="center",
        )
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        # Mouse bindings
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load_image(self, pil_image: Image.Image):
        """Display *pil_image* centred on the canvas and record its offset."""
        self.clear_selection()
        self._photo = ImageTk.PhotoImage(pil_image)
        self.canvas.delete("image")

        cw = self.canvas.winfo_width() or pil_image.width
        ch = self.canvas.winfo_height() or pil_image.height
        cx = cw // 2
        cy = ch // 2
        self.canvas.create_image(cx, cy, image=self._photo, anchor="center", tags="image")
        self.canvas.tag_lower("image")       # keep image below selection rect

        # Record image top-left in canvas-space for coordinate conversion.
        self._img_display_w = pil_image.width
        self._img_display_h = pil_image.height
        self._img_offset_x = cx - pil_image.width  // 2
        self._img_offset_y = cy - pil_image.height // 2

        self._hide_placeholder()

    def clear_selection(self):
        """Remove the rubber-band rectangle from the canvas."""
        self.canvas.delete(self.RECT_TAG)
        self._drag_start = None
        self._has_selection = False

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _hide_placeholder(self):
        self.canvas.itemconfigure(self._placeholder, state="hidden")

    def _show_placeholder(self):
        self.canvas.itemconfigure(self._placeholder, state="normal")
        self._centre_placeholder()

    def _centre_placeholder(self):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        self.canvas.coords(self._placeholder, cw // 2, ch // 2)

    def _on_canvas_resize(self, event):
        self._centre_placeholder()

    # ------------------------------------------------------------------
    # Mouse event handlers
    # ------------------------------------------------------------------

    def _on_mouse_press(self, event: tk.Event):
        self.clear_selection()
        self._drag_start = (event.x, event.y)

    def _on_mouse_drag(self, event: tk.Event):
        if self._drag_start is None:
            return
        x0, y0 = self._drag_start
        self.canvas.delete(self.RECT_TAG)
        self.canvas.create_rectangle(
            x0, y0, event.x, event.y,
            outline=self.SELECT_COLOR,
            width=2,
            dash=self.SELECT_DASH,
            tags=self.RECT_TAG,
        )

    def _on_mouse_release(self, event: tk.Event):
        if self._drag_start is None:
            return
        x0, y0 = self._drag_start
        x1, y1 = event.x, event.y

        # Ignore trivially small selections (< 4 px)
        if abs(x1 - x0) < 4 or abs(y1 - y0) < 4:
            self.clear_selection()
            return

        # Convert canvas-space coords -> image-relative display-space coords.
        # The displayed image is centred on the canvas; its top-left corner is
        # at (_img_offset_x, _img_offset_y). Clamp to image bounds so that
        # dragging into the empty canvas margin doesn't exceed the image edges.
        def to_img(cx: int, cy: int) -> tuple[int, int]:
            ix = max(0, min(cx - self._img_offset_x, self._img_display_w))
            iy = max(0, min(cy - self._img_offset_y, self._img_display_h))
            return ix, iy

        ix0, iy0 = to_img(x0, y0)
        ix1, iy1 = to_img(x1, y1)

        self._has_selection = True
        self._on_selection(ix0, iy0, ix1, iy1)
