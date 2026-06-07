import os
import pandas as pd
import requests

"""
download images from unspash

"""



TSV = r"data\unsplash\photos.csv000"
OUT = r"data\images"


def fetch_sample(n=500, size=256):
    """Download n images at small size for embedding. Skips ones already on disk."""
    os.makedirs(OUT, exist_ok=True)

    df = pd.read_csv(
        TSV, sep="\t",
        usecols=["photo_id", "photo_image_url"],
        dtype=str,
    ).dropna().head(n)

    ok = fail = skipped = 0
    for _, row in df.iterrows():
        pid = row["photo_id"]
        dest = os.path.join(OUT, f"{pid}.jpg")
        if os.path.exists(dest):
            skipped += 1
            continue

        # Unsplash URLs are resizable: ask for a small version.
        url = f"{row['photo_image_url']}?w={size}&fit=max"
        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
            with open(dest, "wb") as f:
                f.write(resp.content)
            ok += 1
        except Exception as e:
            fail += 1
            print(f"  failed {pid}: {e}")

    return {"downloaded": ok, "failed": fail, "skipped": skipped}


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    print(fetch_sample(n))