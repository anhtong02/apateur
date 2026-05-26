import pandas as pd
import psycopg
import re

DB = "postgresql://apateur:apateur@localhost:5432/apateur"

# Map Unsplash's column names -> our photos table columns.
COLS = {
    "exif_camera_make":  "camera_make",
    "exif_camera_model": "camera_model",
    "exif_focal_length": "focal_mm",
    "exif_aperture_value": "aperture_f",
    "exif_exposure_time":  "shutter_sec",
    "exif_iso":            "iso",
}

def _shutter_to_float(value):
    """Unsplash stores shutter as text like '1/125' or '0.5'. -> float seconds."""
    if value is None:
        return None
    value = str(value).strip()
    try:
        if "/" in value:
            num, den = value.split("/")
            result = float(num) / float(den)
        else:
            result = float(value)
        if result != result:   # NaN check: NaN is the only value not equal to itself
            return None
        return round(result, 6)
    except (ValueError, ZeroDivisionError):
        return None
    
def _clean(value):
    """Blank / NaN -> None. Strip null bytes from any string."""
    if pd.isna(value):
        return None
    if isinstance(value, str):
        value = value.replace("\x00", "").strip()
        return value or None
    return value


def _num(value):
    if value is None:
        return None
    m = re.search(r"\d+\.?\d*", str(value))
    if not m:
        return None
    result = float(m.group())
    if result != result:   # NaN
        return None
    return round(result, 6)


def _bounded(value, lo, hi):
    """Reject implausible values (bad EXIF) by returning None."""
    if value is None:
        return None
    return value if lo <= value <= hi else None



def load_unsplash(path, chunksize=5000, limit=None):
    """Stream a (huge) Unsplash photos.tsv in chunks. Constant memory."""
    total = inserted = dropped = 0

    reader = pd.read_csv(
        path, sep="\t", chunksize=chunksize,
        usecols=["photo_id"] + list(COLS.keys()),
        dtype=str,                 # read everything as text; we coerce later
        on_bad_lines="skip",       # a few malformed rows won't kill the run
    )

    with psycopg.connect(DB) as conn:
        for chunk in reader:
            rows = []
            for _, r in chunk.iterrows():
                total += 1

                focal   = _bounded(_num(r["exif_focal_length"]), 1, 2000)      # mm
                apert   = _bounded(_num(r["exif_aperture_value"]), 0.7, 99)     # f-number
                shutter = _bounded(_shutter_to_float(r["exif_exposure_time"]), 0, 3600)  # seconds
                iso     = _bounded(_num(r["exif_iso"]), 1, 500000)              # ISO

                core = [focal, apert, shutter, iso]
                present = sum(1 for v in core if v is not None)
                credibility = round(present / 4, 2)
                if credibility == 0:
                    dropped += 1
                    continue

                rows.append({
                    "source": "unsplash",
                    "path": _clean(r["photo_id"]),
                    "camera_make":  _clean(r["exif_camera_make"]),
                    "camera_model": _clean(r["exif_camera_model"]),
                    "lens_model":   None,   # Unsplash doesn't provide lens
                    "focal_mm":   focal,
                    "aperture_f": apert,
                    "shutter_sec": shutter,
                    "iso": iso,
                    "credibility": credibility,
                })

            if rows:
                conn.cursor().executemany(
                    """
                    INSERT INTO photos
                        (source, source_path, camera_make, camera_model, lens_model,
                         focal_mm, aperture_f, shutter_sec, iso, credibility)
                    VALUES
                        (%(source)s, %(path)s, %(camera_make)s, %(camera_model)s, %(lens_model)s,
                         %(focal_mm)s, %(aperture_f)s, %(shutter_sec)s, %(iso)s, %(credibility)s)
                    ON CONFLICT (source, source_path) DO NOTHING
                    """,
                    rows,
                )
                conn.commit()
                inserted += len(rows)

            if limit and total >= limit:
                break

    return {"seen": total, "inserted": inserted, "dropped": dropped}


if __name__ == "__main__":
    import sys
    path = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    print(load_unsplash(path, limit=limit))