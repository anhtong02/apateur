from PIL import Image
from PIL.ExifTags import TAGS

# The only fields we care about, by their EXIF tag name.
WANTED = {
    "Make": "camera_make",
    "Model": "camera_model",
    "LensModel": "lens_model",
    "FocalLength": "focal_mm",
    "FNumber": "aperture_f",
    "ExposureTime": "shutter_sec",
    "ISOSpeedRatings": "iso",
}

def _to_float(value):
    """Pillow sometimes returns IFDRational or odd types. Force a clean float."""
    if value is None:
        return None
    try:
        return round(float(value), 6)
    except (ValueError, TypeError, ZeroDivisionError):
        return None


def _to_int(value):
    if value is None:
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def shutter_to_text(seconds):
    """0.00625 -> '1/160'. For display only; we still store the float."""
    if seconds is None:
        return None
    if seconds >= 1:
        return f"{seconds:g}s"
    return f"1/{round(1 / seconds)}"



def extract_exif(path):
    """Read one photo, return a dict of the settings we care about.
    Missing fields come back as None. Never raises on bad EXIF."""
    result = {field: None for field in WANTED.values()}

    try:
        img = Image.open(path)
        exif = img.getexif()
    except Exception:
        return result  # not an image / unreadable — all None

    # Merge top-level tags and the nested camera-settings block.
    tags = dict(exif)
    tags.update(exif.get_ifd(0x8769))

    for tag_id, value in tags.items():
        name = TAGS.get(tag_id, tag_id)
        if name in WANTED:
            result[WANTED[name]] = value

    # Normalize types so the database gets clean values.
    result["focal_mm"]    = _to_float(result["focal_mm"])
    result["aperture_f"]  = _to_float(result["aperture_f"])
    result["shutter_sec"] = _to_float(result["shutter_sec"])
    result["iso"]         = _to_int(result["iso"])
    return result


if __name__ == "__main__":
    import sys
    from pprint import pprint
    data = extract_exif(sys.argv[1])
    pprint(data)
    print("shutter as text:", shutter_to_text(data["shutter_sec"]))