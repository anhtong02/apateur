import torch
import psycopg
from pgvector.psycopg import register_vector
from apateur.embeddings.clip_embed import _model, _processor

DB = "postgresql://apateur:apateur@localhost:5432/apateur"

TYPES = [
    "landscape",
    "portrait",
    "astrophotography",
    "long exposure",
    "architecture",
    "street photography",
    "macro close-up",
    "wildlife",
    "food",
    "indoor",
    "black and white",
    "sunset golden hour",
]

def _embed_tags():
    prompts = [f"a photo of {t}" for t in TYPES]
    inputs = _processor(text=prompts, return_tensors="pt", padding=True)
    with torch.no_grad():
        out = _model.get_text_features(**inputs)
    features = out.pooler_output if hasattr(out, "pooler_output") else out
    features = features / features.norm(dim=-1, keepdim=True)
    return features

def tag_all_photos():
    tag_vectors = _embed_tags()           # shape: (num_tags, 512)

    with psycopg.connect(DB) as conn:
        register_vector(conn)

        # Pull every photo embedding once.
        rows = conn.execute(
            "SELECT photo_id, embedding FROM photo_embeddings"
        ).fetchall()

        total = len(rows)
        print(f"Tagging {total} photos against {len(TYPES)} categories")

        for i, (photo_id, embedding) in enumerate(rows, 1):
            # Turn the image vector into a tensor and compare against all tags.
            img = torch.tensor(embedding).unsqueeze(0)        # (1, 512)
            sims = (img @ tag_vectors.T).squeeze(0)           # (num_tags,)
            best_idx = int(sims.argmax())
            best_tag = TYPES[best_idx]
            best_score = float(sims[best_idx])

            conn.execute(
                """
                INSERT INTO photo_shot_types (photo_id, shot_type, confidence)
                VALUES (%s, %s, %s)
                ON CONFLICT (photo_id, shot_type) DO NOTHING
                """,
                (photo_id, best_tag, round(best_score, 4)),
            )

            if i % 500 == 0 or i == total:
                conn.commit()
                print(f"  {i}/{total} tagged")

        conn.commit()

def tag_vector(image_vec):
    """Given a single CLIP image vector (list or tensor), return its best tag."""
    tag_vectors = _embed_tags()
    img = torch.tensor(image_vec).unsqueeze(0)
    sims = (img @ tag_vectors.T).squeeze(0)
    best_idx = int(sims.argmax())
    return TYPES[best_idx], round(float(sims[best_idx]), 4)


if __name__ == "__main__":
    tag_all_photos()