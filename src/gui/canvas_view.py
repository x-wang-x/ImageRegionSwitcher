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

        # Fixed aspect ratio (width / height) or None for dynamic.
        self._aspect_ratio: float | None = None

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

    def set_aspect_ratio(self, ratio: float | None):
        """
        Enforce a fixed aspect ratio (width / height) for selections.
        Pass None for free-form (dynamic) selection.
        """
        self._aspect_ratio = ratio
        self.clear_selection()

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
        # Check if click is inside an existing selection to drag it instead
        if self._has_selection:
            coords = self.canvas.coords(self.RECT_TAG)
            if coords and len(coords) == 4:
                x0, y0, x1, y1 = coords
                if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                    self._move_mode = True
                    self._move_start = (event.x, event.y)
                    self._move_rect_start = (x0, y0, x1, y1)
                    return

        self._move_mode = False
        self.clear_selection()
        self._drag_start = (event.x, event.y)

    def _on_mouse_drag(self, event: tk.Event):
        if getattr(self, "_move_mode", False):
            mx_start, my_start = self._move_start
            rx0, ry0, rx1, ry1 = self._move_rect_start

            dx = event.x - mx_start
            dy = event.y - my_start

            # Image bounds
            min_x = self._img_offset_x
            max_x = self._img_offset_x + self._img_display_w
            min_y = self._img_offset_y
            max_y = self._img_offset_y + self._img_display_h

            # Clamp dx
            if rx0 + dx < min_x:
                dx = min_x - rx0
            elif rx1 + dx > max_x:
                dx = max_x - rx1

            # Clamp dy
            if ry0 + dy < min_y:
                dy = min_y - ry0
            elif ry1 + dy > max_y:
                dy = max_y - ry1

            nx0 = rx0 + dx
            ny0 = ry0 + dy
            nx1 = rx1 + dx
            ny1 = ry1 + dy

            self.canvas.coords(self.RECT_TAG, nx0, ny0, nx1, ny1)
            return

        if self._drag_start is None:
            return
        x0, y0 = self._drag_start
        x1, y1 = event.x, event.y

        # Apply aspect ratio constraint if set
        if self._aspect_ratio is not None:
            dx = x1 - x0
            dy = y1 - y0
            if dx != 0 and dy != 0:
                # Decide which axis is the "dominant" drag axis.
                # We do this by comparing the drag ratio to the target ratio.
                drag_ratio = abs(dx) / abs(dy)
                if drag_ratio > self._aspect_ratio:
                    # Mouse moved more horizontally -> adjust vertical (y)
                    target_dy = abs(dx) / self._aspect_ratio
                    y1 = y0 + (target_dy if dy > 0 else -target_dy)
                else:
                    # Mouse moved more vertically -> adjust horizontal (x)
                    target_dx = abs(dy) * self._aspect_ratio
                    x1 = x0 + (target_dx if dx > 0 else -target_dx)
            
            # Store the constrained coordinates for the release event
            self._last_drag_end = (x1, y1)
        else:
            self._last_drag_end = (event.x, event.y)

        self.canvas.delete(self.RECT_TAG)
        self.canvas.create_rectangle(
            x0, y0, x1, y1,
            outline=self.SELECT_COLOR,
            width=2,
            dash=self.SELECT_DASH,
            tags=self.RECT_TAG,
        )

    def _on_mouse_release(self, event: tk.Event):
        if getattr(self, "_move_mode", False):
            coords = self.canvas.coords(self.RECT_TAG)
            if not coords or len(coords) != 4:
                return
            x0, y0, x1, y1 = coords
            self._move_mode = False
        else:
            if self._drag_start is None:
                return
            x0, y0 = self._drag_start
            
            # Use the constrained drag end from _on_mouse_drag if available
            x1, y1 = getattr(self, "_last_drag_end", (event.x, event.y))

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
