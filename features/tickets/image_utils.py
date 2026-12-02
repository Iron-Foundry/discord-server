"""Image detection and WebP conversion for ticket attachments.

Pillow opens only the formats Discord shows inline. A member can post any file,
and most Pillow advisories sit in the decoders of other formats (TIFF, FPX,
PDF, EPS), so those decoders never see member data.
"""

import io

from PIL import Image

PILLOW_FORMATS = ("JPEG", "PNG", "GIF", "WEBP", "AVIF")
IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/avif"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"}
WEBP_QUALITY = 85


def is_image(content_type: str | None, filename: str) -> bool:
    """True if the attachment is an image format we convert and upload."""
    if content_type is not None:
        return content_type.split(";")[0].strip().lower() in IMAGE_TYPES
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return f".{ext}" in IMAGE_EXTENSIONS


def to_webp(data: bytes) -> bytes:
    """Convert image bytes to WebP; raise for a format outside `PILLOW_FORMATS`."""
    img = Image.open(io.BytesIO(data), formats=PILLOW_FORMATS)

    buf = io.BytesIO()
    if getattr(img, "is_animated", False):
        # Preserve animated GIF frames
        frames = []
        try:
            while True:
                frames.append(img.copy().convert("RGBA"))
                img.seek(img.tell() + 1)
        except EOFError:
            pass
        frames[0].save(
            buf,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            quality=WEBP_QUALITY,
            loop=0,
        )
    else:
        mode = "RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB"
        img.convert(mode).save(buf, format="WEBP", quality=WEBP_QUALITY)

    return buf.getvalue()
