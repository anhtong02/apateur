import os
import psycopg
from pgvector.psycopg import register_vector
from apateur.embeddings.clip_embed import embed_image, MODEL_NAME

DB = "postgresql://apateur:apateur@localhost:5432/apateur"
IMG_DIR = r"data\images"


def store_embeddings():
    files = [f for f in os.listdir(IMG_DIR) if f.lower().endswith(".jpg")]
    total = len(files)
    done = skipped = failed = 0

    with psycopg.connect(DB) as conn:
        register_vector(conn)   # teach psycopg how to handle vector columns

        for i, fname in enumerate(files, 1):
            photo_id_str = fname[:-4]          # strip ".jpg" -> the Unsplash id

            # Find this photo's row in our table by its source_path (the Unsplash id).
            row = conn.execute(
                "SELECT photo_id FROM photos WHERE source='unsplash' AND source_path=%s",
                (photo_id_str,),
            ).fetchone()

            if row is None:
                skipped += 1                   # image exists but photo was dropped in ingestion
                continue
            db_photo_id = row[0]

            try:
                vec = embed_image(os.path.join(IMG_DIR, fname))
            except Exception as e:
                failed += 1
                print(f"  failed {fname}: {e}")
                continue

            conn.execute(
                """
                INSERT INTO photo_embeddings (photo_id, model_name, embedding)
                VALUES (%s, %s, %s)
                ON CONFLICT (photo_id) DO NOTHING
                """,
                (db_photo_id, MODEL_NAME, vec),
            )
            conn.commit()
            done += 1

            if i % 25 == 0 or i == total:
                print(f"  {i}/{total} processed (stored {done}, skipped {skipped}, failed {failed})")

    return {"stored": done, "skipped": skipped, "failed": failed}


if __name__ == "__main__":
    print(store_embeddings())