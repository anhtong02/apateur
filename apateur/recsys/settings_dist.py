from collections import Counter
import psycopg
from pgvector.psycopg import register_vector
import numpy as np

DB = "postgresql://apateur:apateur@localhost:5432/apateur"


def recommend_settings(query_photo_id, k=20):
    """For the query photo, find k visual neighbors and summarize their settings."""
    with psycopg.connect(DB) as conn:
        register_vector(conn)

        # Step 1: get the query photo's embedding.
        query_vec = conn.execute(
            "SELECT embedding FROM photo_embeddings WHERE photo_id = %s",
            (query_photo_id,),
        ).fetchone()

        if query_vec is None:
            return None
        query_vec = query_vec[0]

        # First: what's the query's dominant tag?
        tag_row = conn.execute(
            "SELECT shot_type FROM photo_shot_types WHERE photo_id = %s",
            (query_photo_id,),
        ).fetchone()
        query_tag = tag_row[0] if tag_row else None

        # Neighbors: visually close AND share the query's tag (if it has one).
        neighbors = conn.execute(
            """
            SELECT p.focal_mm, p.aperture_f, p.shutter_sec, p.iso
            FROM photo_embeddings e
            JOIN photos p ON p.photo_id = e.photo_id
            JOIN photo_shot_types t ON t.photo_id = e.photo_id
            WHERE p.credibility = 1.0
              AND e.photo_id <> %s
              AND (t.shot_type = %s OR %s::text IS NULL)
            ORDER BY e.embedding <=> %s
            LIMIT %s
            """,
            (query_photo_id, query_tag, query_tag, query_vec, k),
        ).fetchall()

    if not neighbors:
        return None

    summary = _summarize(neighbors)
    if summary is not None:
        summary["query_tag"] = query_tag
    return summary

def recommend_settings_for_vector(query_vec, query_tag=None, k=20):
    """Same as recommend_settings, but the query is an arbitrary CLIP vector
    (from an uploaded photo) rather than a photo_id already in the database."""
    query_vec = np.array(query_vec, dtype=np.float32)   # <-- add this line
    with psycopg.connect(DB) as conn:
        register_vector(conn)

        # Same neighbor query as before, but without the "exclude self" clause
        # since the query isn't in the database.
        if query_tag:
            sql = """
                SELECT p.focal_mm, p.aperture_f, p.shutter_sec, p.iso
                FROM photo_embeddings e
                JOIN photos p ON p.photo_id = e.photo_id
                JOIN photo_shot_types t ON t.photo_id = e.photo_id
                WHERE p.credibility = 1.0 AND t.shot_type = %s
                ORDER BY e.embedding <=> %s
                LIMIT %s
            """
            params = (query_tag, query_vec, k)
        else:
            sql = """
                SELECT p.focal_mm, p.aperture_f, p.shutter_sec, p.iso
                FROM photo_embeddings e
                JOIN photos p ON p.photo_id = e.photo_id
                WHERE p.credibility = 1.0
                ORDER BY e.embedding <=> %s
                LIMIT %s
            """
            params = (query_vec, k)

        neighbors = conn.execute(sql, params).fetchall()

    if not neighbors:
        return None

    summary = _summarize(neighbors)
    if summary is not None:
        summary["query_tag"] = query_tag
    return summary

# Buckets per field, mapped to how photographers actually think.
BUCKETS = {
    "focal_mm":    [(0, 24, "<24mm"), (24, 35, "24-35mm"), (35, 50, "35-50mm"),
                    (50, 85, "50-85mm"), (85, 135, "85-135mm"), (135, 200, "135-200mm"),
                    (200, float("inf"), ">200mm")],
    "aperture_f":  [(0, 2.0, "<f/2.0"), (2.0, 2.8, "f/2.0-2.8"), (2.8, 4.0, "f/2.8-4.0"),
                    (4.0, 5.6, "f/4.0-5.6"), (5.6, 8.0, "f/5.6-8.0"),
                    (8.0, float("inf"), ">f/8.0")],
    "shutter_sec": [(1, float("inf"), ">1s (long exp)"),
                    (1/15, 1, "1/15-1s (tripod)"),
                    (1/60, 1/15, "1/60-1/15s"),
                    (1/250, 1/60, "1/250-1/60s (handheld)"),
                    (1/1000, 1/250, "1/1000-1/250s"),
                    (0, 1/1000, "<1/1000s (action)")],
    "iso":         [(0, 200, "<200"), (200, 400, "200-400"), (400, 800, "400-800"),
                    (800, 1600, "800-1600"), (1600, 3200, "1600-3200"),
                    (3200, float("inf"), ">3200")],
}


def _summarize(rows):
    """Turn a list of (focal, aperture, shutter, iso) into a distribution per field."""
    fields = ["focal_mm", "aperture_f", "shutter_sec", "iso"]
    result = {"neighbors_used": len(rows)}

    # Per-field bucketed distributions.
    for i, name in enumerate(fields):
        values = [float(r[i]) for r in rows if r[i] is not None]
        if not values:
            result[name] = None
            continue
        counts = []
        for lo, hi, label in BUCKETS[name]:
            n = sum(1 for v in values if lo <= v < hi)
            if n > 0:
                counts.append({"range": label, "count": n})
        counts.sort(key=lambda x: x["count"], reverse=True)
        result[name] = {"buckets": counts, "n": len(values)}

    # Most common full combination — settings that genuinely co-occurred.
    combos = [tuple(r) for r in rows]
    top_combo, top_count = Counter(combos).most_common(1)[0]
    focal, aperture, shutter, iso = top_combo
    result["most_common_combo"] = {
        "focal_mm":    float(focal)    if focal    is not None else None,
        "aperture_f":  float(aperture) if aperture is not None else None,
        "shutter_sec": float(shutter)  if shutter  is not None else None,
        "iso":         int(iso)        if iso      is not None else None,
        "used_by": top_count,
        "of": len(rows),
    }
    return result


if __name__ == "__main__":
    import sys
    from pprint import pprint
    if len(sys.argv) > 1:
        pid = int(sys.argv[1])
    else:
        with psycopg.connect(DB) as conn:
            pid = conn.execute("SELECT photo_id FROM photo_embeddings LIMIT 1").fetchone()[0]
    print(f"Recommending settings using neighbors of photo_id {pid}")
    pprint(recommend_settings(pid))