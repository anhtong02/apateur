from PIL import Image
from PIL.ExifTags import TAGS

path = r"data\samples\Canon_40D.jpg"
img = Image.open(path)
exif = img.getexif()

print("=== Top-level EXIF ===")
for tag_id, value in exif.items():
    print(f"{TAGS.get(tag_id, tag_id)}: {value}")

print("\n=== Nested EXIF (camera settings live here) ===")
exif_ifd = exif.get_ifd(0x8769)   # 0x8769 = the EXIF sub-block
if not exif_ifd:
    print("Nested EXIF block is empty — this photo's settings were stripped.")
else:
    for tag_id, value in exif_ifd.items():
        print(f"{TAGS.get(tag_id, tag_id)}: {value}")