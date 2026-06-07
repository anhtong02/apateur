from PIL import Image
from PIL.ExifTags import TAGS

# fields we care about from the unsplash each pic, by their EXIF tag name.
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
    """Pillow sometimes returns weird types. This func forces a float"""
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
    """0.00625 -> '1/160'. For display only; still store the float"""
    if seconds is None:
        return None
    if seconds >= 1:
        return f"{seconds:g}s"
    return f"1/{round(1 / seconds)}"



def extract_exif(path):
    """open and read 1 photo, return a dict of the settings we care about.
    Missing fields come back as None"""
    result = {field: None for field in WANTED.values()}

    try:
        img = Image.open(path)
        exif = img.getexif()
    except Exception:
        return result  # this not an image and unreadable so return all None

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