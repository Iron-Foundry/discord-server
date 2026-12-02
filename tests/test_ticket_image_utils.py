"""Ticket attachment images: only the formats Discord shows inline reach Pillow."""

from __future__ import annotations

import io

import pytest
from PIL import Image, UnidentifiedImageError

from features.tickets.image_utils import is_image, to_webp


def _encoded(fmt: str) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, format=fmt)
    return buf.getvalue()


@pytest.mark.parametrize(
    ("content_type", "filename", "expected"),
    [
        ("image/png", "a.png", True),
        ("image/jpeg; charset=binary", "a.jpg", True),
        ("image/tiff", "a.tiff", False),
        ("image/svg+xml", "a.svg", False),
        (None, "shot.WEBP", True),
        (None, "scan.bmp", False),
    ],
)
def test_is_image_accepts_inline_formats_only(
    content_type: str | None, filename: str, expected: bool
) -> None:
    assert is_image(content_type, filename) is expected


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "GIF"])
def test_to_webp_converts_inline_format(fmt: str) -> None:
    with Image.open(io.BytesIO(to_webp(_encoded(fmt)))) as out:
        assert out.format == "WEBP"


@pytest.mark.parametrize("fmt", ["TIFF", "BMP"])
def test_to_webp_refuses_other_formats(fmt: str) -> None:
    with pytest.raises(UnidentifiedImageError):
        to_webp(_encoded(fmt))
