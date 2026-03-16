"""
image_processor.py
Pure Pillow image logic — no UI dependencies.
"""

from pathlib import Path
from PIL import Image
from PIL.PngImagePlugin import PngInfo
import json


class ImageProcessor:
    """Handles all image loading, scaling, cropping and saving operations."""

    def __init__(self):
        self._original: Image.Image | None = None
        self._path: Path | None = None
        self.scale_x: float = 1.0
        self.scale_y: float = 1.0

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_loaded(self) -> bool:
        return self._original is not None

    @property
    def original_size(self) -> tuple[int, int]:
        """Returns (width, height) of the original image, or (0, 0)."""
        if self._original:
            return self._original.size
        return (0, 0)

    @property
    def filename(self) -> str:
        return self._path.name if self._path else ""

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def load(self, path: str) -> Image.Image:
        """Load an image from *path* and store it as the working original."""
        self._path = Path(path)
        self._original = Image.open(self._path).convert("RGBA")
        self.scale_x = 1.0
        self.scale_y = 1.0
        return self._original

    def get_display_image(self, max_w: int, max_h: int) -> Image.Image:
        """
        Return a fit-inside scaled copy of the original for canvas display.
        Updates self.scale_x / scale_y so callers can convert coordinates.
        """
        if not self.is_loaded:
            raise RuntimeError("No image loaded.")

        orig_w, orig_h = self._original.size
        ratio = min(max_w / orig_w, max_h / orig_h, 1.0)
        new_w = int(orig_w * ratio)
        new_h = int(orig_h * ratio)

        self.scale_x = orig_w / new_w
        self.scale_y = orig_h / new_h

        return self._original.resize((new_w, new_h), Image.LANCZOS)

    def crop(self, cx1: int, cy1: int, cx2: int, cy2: int) -> Image.Image:
        """
        Crop using *canvas-space* coordinates.
        Converts them to original-image coordinates via stored scale ratios.
        Returns the cropped PIL image.
        """
        if not self.is_loaded:
            raise RuntimeError("No image loaded.")

        # Normalise so top-left < bottom-right
        x1, x2 = sorted([cx1, cx2])
        y1, y2 = sorted([cy1, cy2])

        # Scale to original image coordinates
        ox1 = int(x1 * self.scale_x)
        oy1 = int(y1 * self.scale_y)
        ox2 = int(x2 * self.scale_x)
        oy2 = int(y2 * self.scale_y)

        orig_w, orig_h = self._original.size
        ox1 = max(0, min(ox1, orig_w))
        oy1 = max(0, min(oy1, orig_h))
        ox2 = max(0, min(ox2, orig_w))
        oy2 = max(0, min(oy2, orig_h))

        return self._original.crop((ox1, oy1, ox2, oy2))

    def save(
        self,
        image: Image.Image,
        path: str,
        md5: str = "",
        region: tuple[int, int, int, int] | None = None
    ) -> None:
        """Save *image* to *path*, embedding md5 and coordinates as metadata."""
        dest = Path(path)
        fmt = dest.suffix.lstrip(".").upper()
        if fmt == "JPG":
            fmt = "JPEG"

        kwargs = {}

        # Format metadata
        if md5 or region:
            if fmt == "PNG":
                png_info = PngInfo()
                if md5:
                    png_info.add_text("md5", md5)
                if region:
                    x, y, x2, y2 = region
                    w, h = x2 - x, y2 - y
                    png_info.add_text("region", f"{{{x},{y},{w},{h}}}")
                kwargs["pnginfo"] = png_info
            elif fmt in ("JPEG", "BMP"):
                exif = image.getexif()
                comment_data = {}
                if md5:
                    comment_data["md5"] = md5
                if region:
                    x, y, x2, y2 = region
                    w, h = x2 - x, y2 - y
                    comment_data["region"] = f"{{{x},{y},{w},{h}}}"
                # 0x9286 is 'UserComment' in Exif
                exif[0x9286] = json.dumps(comment_data)
                kwargs["exif"] = exif

        # JPEG does not support transparency — convert first
        if fmt == "JPEG" and image.mode in ("RGBA", "P"):
            image = image.convert("RGB")

        image.save(dest, format=fmt, **kwargs)
