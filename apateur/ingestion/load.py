import psycopg
from apateur.ingestion.exif import extract_exif
import os

DB = "postgresql://apateur:apateur@localhost:5432/apateur"


def load_photo(path, source="sample"):
    """Extract EXIF from one photo and insert it into the photos table."""
    data = extract_exif(path)

    # The four core settings that make a photo useful for recommendations.
    core = [data["focal_mm"], data["aperture_f"], data["shutter_sec"], data["iso"]]
    data["exif_complete"] = all(v is not None for v in core)

    with psycopg.connect(DB) as conn:
        conn.execute(
            """
            INSERT INTO photos
                (source, source_path, camera_make, camera_model, lens_model,
                 focal_mm, aperture_f, shutter_sec, iso, exif_complete)
            VALUES
                (%(source)s, %(path)s, %(camera_make)s, %(camera_model)s, %(lens_model)s,
                 %(focal_mm)s, %(aperture_f)s, %(shutter_sec)s, %(iso)s, %(exif_complete)s)
            ON CONFLICT (source, source_path) DO NOTHING
            """,
            {**data, "source": source, "path": path},
        )
    return data



def load_folder(folder, source="sample"):
    """Load every .jpg/.jpeg in a folder. Return a small ingestion report."""
    total = complete = 0

    for name in os.listdir(folder):
        if not name.lower().endswith((".jpg", ".jpeg")):
            continue
        path = os.path.join(folder, name)
        data = load_photo(path, source=source)
        total += 1
        if data["exif_complete"]:
            complete += 1

    report = {
        "total": total,
        "complete": complete,
        "missing": total - complete,
    }
    return report


if __name__ == "__main__":
    import sys
    target = sys.argv[1]
    if os.path.isdir(target):
        report = load_folder(target)
        print(f"Ingested {report['total']} photos: "
              f"{report['complete']} complete, {report['missing']} missing settings.")
    else:
        from pprint import pprint
        pprint(load_photo(target))