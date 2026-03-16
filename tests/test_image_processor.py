"""
test_image_processor.py
Unit tests for ImageProcessor — no UI dependency.
"""

import os
import tempfile
import pytest
from PIL import Image

from src.logic.image_processor import ImageProcessor


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_image_path(tmp_path):
    """Create a small 200×150 red PNG in a temp directory."""
    img = Image.new("RGBA", (200, 150), color=(200, 50, 50, 255))
    path = tmp_path / "sample.png"
    img.save(str(path))
    return str(path)


@pytest.fixture
def processor():
    return ImageProcessor()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestImageProcessor:

    def test_initial_state(self, processor):
        assert not processor.is_loaded
        assert processor.original_size == (0, 0)
        assert processor.filename == ""

    def test_load_valid_image(self, processor, sample_image_path):
        img = processor.load(sample_image_path)
        assert processor.is_loaded
        assert processor.original_size == (200, 150)
        assert processor.filename == "sample.png"
        assert img is not None

    def test_get_display_image_fits_inside(self, processor, sample_image_path):
        processor.load(sample_image_path)
        display = processor.get_display_image(100, 100)
        # Fit-inside → both dims ≤ max
        assert display.width <= 100
        assert display.height <= 100

    def test_get_display_image_preserves_aspect(self, processor, sample_image_path):
        processor.load(sample_image_path)
        display = processor.get_display_image(400, 400)
        orig_ratio = 200 / 150
        disp_ratio = display.width / display.height
        assert abs(orig_ratio - disp_ratio) < 0.01

    def test_scale_ratios_set_after_display(self, processor, sample_image_path):
        processor.load(sample_image_path)
        processor.get_display_image(100, 75)
        # scale_x = orig_w / disp_w, scale_y = orig_h / disp_h
        assert processor.scale_x > 0
        assert processor.scale_y > 0

    def test_crop_returns_correct_size(self, processor, sample_image_path):
        processor.load(sample_image_path)
        processor.get_display_image(200, 150)  # set scale (1:1 here since ≤ orig)
        cropped = processor.crop(10, 10, 60, 40)
        assert cropped.width > 0
        assert cropped.height > 0

    def test_crop_normalises_reversed_coords(self, processor, sample_image_path):
        processor.load(sample_image_path)
        processor.get_display_image(200, 150)
        # Drag from bottom-right to top-left
        c1 = processor.crop(60, 40, 10, 10)
        c2 = processor.crop(10, 10, 60, 40)
        assert c1.size == c2.size

    def test_save_png(self, processor, sample_image_path, tmp_path):
        processor.load(sample_image_path)
        processor.get_display_image(200, 150)
        crop = processor.crop(0, 0, 50, 50)
        out = tmp_path / "out.png"
        processor.save(crop, str(out), md5="dummy123", region=(0, 0, 50, 50))
        assert out.exists()
        reopened = Image.open(str(out))
        assert reopened.format == "PNG"
        assert reopened.text["md5"] == "dummy123"
        assert reopened.text["region"] == "{0,0,50,50}"

    def test_save_jpeg(self, processor, sample_image_path, tmp_path):
        processor.load(sample_image_path)
        processor.get_display_image(200, 150)
        crop = processor.crop(0, 0, 50, 50)
        out = tmp_path / "out.jpg"
        processor.save(crop, str(out), md5="dummy123", region=(0, 0, 50, 50))
        assert out.exists()
        reopened = Image.open(str(out))
        assert reopened.format == "JPEG"
        exif = reopened.getexif()
        assert 0x9286 in exif
        import json
        metadata = json.loads(exif[0x9286])
        assert metadata["md5"] == "dummy123"
        assert metadata["region"] == "{0,0,50,50}"

    def test_load_then_reload(self, processor, sample_image_path):
        processor.load(sample_image_path)
        processor.load(sample_image_path)   # reload same file — should not error
        assert processor.is_loaded
