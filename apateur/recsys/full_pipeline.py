from apateur.recsys.settings_dist import recommend_settings
from apateur.recsys.lens_rank import rank_lenses


def recommend(query_photo_id, body_model, lens_models):
    """The full demo loop: settings + lens ranking + adapted recipes.

    Returns a dict containing:
      - settings: the bucketed distribution + most_common_combo (the 'ideal' recipe)
      - lens_ranking: each user lens scored, with an adapted recipe if needed
      - query_tag: the CLIP-assigned shot type of the reference photo
    """
    settings = recommend_settings(query_photo_id)
    if settings is None:
        return {"error": f"No recommendation possible — photo {query_photo_id} has no embedding."}

    recipe = settings.get("most_common_combo")
    if recipe is None:
        return {"error": "Settings recommendation has no recipe to rank lenses against."}

    ranking = rank_lenses(body_model, lens_models, recipe)

    return {
        "query_tag":   settings.get("query_tag"),
        "settings":    settings,
        "lens_ranking": ranking,
    }


if __name__ == "__main__":
    from pprint import pprint
    body = "D3200"
    lenses = [
        "AT-X 116 PRO DX II 11-16mm f/2.8",
        "AF-S DX 35mm f/1.8G",
        "AF-S DX 18-55mm f/3.5-5.6G VR",
    ]
    # Pick a tagged photo with an embedding to test on.
    import psycopg
    with psycopg.connect("postgresql://apateur:apateur@localhost:5432/apateur") as conn:
        pid = conn.execute("SELECT photo_id FROM photo_embeddings LIMIT 1").fetchone()[0]

    print(f"Reference photo: {pid}")
    print(f"User gear: {body} + {lenses}\n")
    pprint(recommend(pid, body, lenses))