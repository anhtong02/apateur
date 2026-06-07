"""Apateur CLI: upload a reference photo, enter your gear, get a recommendation."""
import argparse
from apateur.embeddings.clip_embed import embed_image
from apateur.embeddings.tag import tag_vector
from apateur.recsys.settings_dist import recommend_settings_for_vector
from apateur.rag.explain import explain
from apateur.recsys.lens_rank import rank_lenses, suggest_next_purchase


def run(image_path, body, lenses):
    print(f"\nReference: {image_path}")
    print(f"Body:      {body}")
    print(f"Lenses:    {lenses}\n")

    print("Embedding your photo with CLIP...")
    vec = embed_image(image_path)

    print("Classifying shot style...")
    tag, conf = tag_vector(vec)
    print(f"  -> '{tag}' (confidence {conf})\n")

    print("Finding similar real photographers' shots...")
    settings = recommend_settings_for_vector(vec, query_tag=tag, k=20)
    if settings is None:
        print("No similar photos found in the database for this style.")
        return
    recipe = settings.get("most_common_combo")

    print("Ranking your lenses against the recommended recipe...")
    ranking = rank_lenses(body, lenses, recipe)

    print("Looking for lenses worth buying for this kind of shot...")
    next_purchase = suggest_next_purchase(body, lenses, recipe)
    print(f"DEBUG next_purchase: {next_purchase}")

    pipeline_result = {
        "query_tag": tag,
        "settings": settings,
        "lens_ranking": ranking,
        "next_purchase": next_purchase,
    }

    print("Generating natural-language explanation (this takes ~30s on CPU)...\n")
    print("=" * 60)
    print(explain(pipeline_result))
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apateur — photo-based settings + lens recommendation")
    parser.add_argument("image", help="Path to a reference photo (.jpg)")
    parser.add_argument("--body", default="D3200", help="Your camera body model")
    parser.add_argument("--lens", action="append", default=[], help="A lens you own (repeat for each)")
    args = parser.parse_args()

    # Fallback default lenses if user passes none
    lenses = args.lens or [
        "AT-X 116 PRO DX II 11-16mm f/2.8",
        "AF-S DX 35mm f/1.8G",
        "AF-S DX 18-55mm f/3.5-5.6G VR",
    ]

    run(args.image, args.body, lenses)