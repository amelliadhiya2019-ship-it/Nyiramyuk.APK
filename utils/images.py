"""Image upload validation, auto-resize/compression, and safe cleanup."""

import os
import uuid
from PIL import Image, ImageOps

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_DIMENSION = 1200


def is_allowed_image(filename):
    """Return True if filename has a supported image extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def save_compressed_photo(file_storage, upload_dir, max_bytes=5 * 1024 * 1024):
    """Validate, resize, compress, and save an uploaded image as WebP.

    Returns:
        Relative static path (e.g. 'uploads/growth_photos/<uuid>.webp') or None.
    Raises:
        ValueError: When file extension, size, or image data is invalid.
    """
    if not file_storage or not file_storage.filename:
        return None

    if not is_allowed_image(file_storage.filename):
        raise ValueError("Format foto harus JPG, JPEG, PNG, atau WEBP.")

    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValueError(f"Ukuran foto maksimal {max_mb} MB.")
    if size == 0:
        raise ValueError("File foto kosong.")

    os.makedirs(upload_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.webp"
    dest_path = os.path.join(upload_dir, filename)

    try:
        with Image.open(file_storage.stream) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)
            img.save(dest_path, format="WEBP", quality=82, method=6)
    except Exception as exc:
        raise ValueError("File bukan gambar yang valid.") from exc

    return f"uploads/growth_photos/{filename}"


def delete_upload_file(static_root, rel_path):
    """Delete an uploaded photo safely if it resides inside static/uploads."""
    if not rel_path or not rel_path.startswith("uploads/growth_photos/"):
        return
    full_path = os.path.abspath(os.path.join(static_root, rel_path))
    allowed_root = os.path.abspath(os.path.join(static_root, "uploads", "growth_photos"))
    if full_path.startswith(allowed_root) and os.path.isfile(full_path):
        try:
            os.remove(full_path)
        except OSError:
            pass
