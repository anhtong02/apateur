import math
import psycopg

DB = "postgresql://apateur:apateur@localhost:5432/apateur"


def rank_lenses(body_model, lens_models, recipe):
    """Rank a user's lenses against a settings recipe.

    body_model: str; FOR Example "D3200"
    lens_models: list of strings — lenses the user owns
    recipe: dict with 'focal_mm' and 'aperture_f' (from the recommender)

    Returns a list of {lens, score, reasons}, best-to-worst.
    """
    target_focal = recipe.get("focal_mm")
    target_aperture = recipe.get("aperture_f")

    with psycopg.connect(DB) as conn:
        # Look up each lens spec + how it behaves on this body.
        # ANY(%s) lets us pass a Python list directly into the SQL IN-clause.
        rows = conn.execute(
            """
            SELECT l.brand, l.model,
                   l.focal_min_mm, l.focal_max_mm, l.aperture_max,
                   c.autofocus, c.fit
            FROM lenses l
            JOIN camera_bodies b ON b.model = %s
            LEFT JOIN compatibility c
              ON c.lens_id = l.lens_id AND c.body_id = b.body_id
            WHERE l.model = ANY(%s)
            """,
            (body_model, lens_models),
        ).fetchall()

    if not rows:
        return []

    ranked = []
    for brand, model, fmin, fmax, ap_widest, has_af, fit in rows:
        # Unknown/incompatible combos → 0 with explanation.
        if fit is None:
            ranked.append({
                "lens": f"{brand} {model}",
                "score": 0,
                "reasons": [f"compatibility with {body_model} unknown in our database"],
            })
            continue
        if fit == "incompatible":
            ranked.append({
                "lens": f"{brand} {model}",
                "score": 0,
                "reasons": [f"does not mount on {body_model}"],
            })
            continue

        score = 100.0
        reasons = []

        # 1) Aperture: can it open as wide as the recipe asks?
        if target_aperture is not None:
            if float(ap_widest) <= float(target_aperture):
                reasons.append(f"opens to f/{ap_widest} — fast enough")
            else:
                shortfall = _stops_diff(float(ap_widest), float(target_aperture))
                penalty = min(60, 20 * shortfall)
                score -= penalty
                reasons.append(
                    f"max f/{ap_widest} can't reach recipe f/{target_aperture} "
                    f"(~{shortfall:.1f} stops slower)"
                )

        # 2) Focal length: covers the recipe's focal?
        if target_focal is not None:
            tf = float(target_focal)
            if float(fmin) <= tf <= float(fmax):
                reasons.append(
                    f"prime at {fmin}mm" if fmin == fmax
                    else f"{fmin}-{fmax}mm covers {tf}mm"
                )
            else:
                score -= 50
                reasons.append(f"{fmin}-{fmax}mm doesn't cover {tf}mm")

        # 3) Autofocus: soft penalty for MF-only on this body.
        if not has_af:
            score -= 10
            reasons.append("manual focus only on this body")

        ranked.append({
            "lens": f"{brand} {model}",
            "score": max(0, round(score)),
            "reasons": reasons,
            "adapted_recipe": _adapt_recipe(recipe, ap_widest),
        })
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked


def suggest_next_purchase(body_model, owned_lens_models, recipe, top_n=3):
    """Suggest lenses the user doesn't own that would deliver the recipe well.

    Returns up to top_n suggestions ranked by fit.
    """
    target_focal = recipe.get("focal_mm")
    target_aperture = recipe.get("aperture_f")

    if target_focal is None or target_aperture is None:
        return []

    with psycopg.connect(DB) as conn:
        # All lenses compatible with the body, excluding what the user already owns.
        rows = conn.execute(
            """
            SELECT l.brand, l.model,
                   l.focal_min_mm, l.focal_max_mm, l.aperture_max
            FROM lenses l
            JOIN camera_bodies b ON b.model = %s
            JOIN compatibility c
              ON c.lens_id = l.lens_id AND c.body_id = b.body_id
            WHERE c.fit = 'native'
              AND NOT (l.model = ANY(%s))
            """,
            (body_model, owned_lens_models),
        ).fetchall()

    suggestions = []
    for brand, model, fmin, fmax, ap_widest in rows:
        # Only consider lenses that actually cover the focal length.
        if not (float(fmin) <= float(target_focal) <= float(fmax)):
            continue

        # Score by aperture margin (how much faster than the recipe asks).
        # A lens that exactly hits the target gets ~baseline; faster gets bonus.
        if float(ap_widest) <= float(target_aperture):
            ap_margin_stops = _stops_diff(float(target_aperture), float(ap_widest))
            score = 80 + min(20, 5 * ap_margin_stops)
            note = (
                f"Hits f/{target_aperture} exactly" if ap_margin_stops < 0.1
                else f"Faster than needed by ~{ap_margin_stops:.1f} stops "
                     f"(extra low-light headroom)"
            )
        else:
            # Lens covers focal but can't reach recipe aperture — partial fit.
            shortfall = _stops_diff(float(ap_widest), float(target_aperture))
            score = max(20, 80 - 20 * shortfall)
            note = (
                f"Covers focal but maxes at f/{ap_widest} "
                f"(~{shortfall:.1f} stops slower than ideal)"
            )

        # Tiny preference for primes when the recipe is a prime focal.
        if fmin == fmax:
            score += 2

        suggestions.append({
            "lens": f"{brand} {model}",
            "score": round(score),
            "fit_note": note,
        })

    suggestions.sort(key=lambda s: s["score"], reverse=True)
    return suggestions[:top_n]


def _stops_diff(slower_f, faster_f):
    """How many stops slower is `slower_f` than `faster_f`? f/2.8 vs f/1.8 ~ 1.3 stops."""
    return 2 * math.log2(slower_f / faster_f)

def _adapt_recipe(recipe, lens_max_aperture):
    """Given an ideal recipe and a lens's actual max aperture,
    return the achievable recipe with ISO compensated for the aperture shortfall."""
    target_aperture = recipe.get("aperture_f")
    target_iso = recipe.get("iso")
    target_shutter = recipe.get("shutter_sec")

    if target_aperture is None or float(lens_max_aperture) <= float(target_aperture):
        # Lens can hit the recipe aperture — no adaptation needed.
        return None

    # How many stops slower is the lens's max aperture?
    stops_short = _stops_diff(float(lens_max_aperture), float(target_aperture))

    # Compensate by raising ISO (default). Each stop = 2x ISO.
    adapted = {
        "aperture_f":  float(lens_max_aperture),
        "shutter_sec": target_shutter,
        "iso":         round(float(target_iso) * (2 ** stops_short)) if target_iso else None,
        "tradeoff":    f"~{stops_short:.1f} stops higher ISO than the ideal recipe — expect more noise and less background blur",
    }
    return adapted

if __name__ == "__main__":
    from pprint import pprint
    # Demo: you uploaded a 50mm f/1.8 reference, here's your gear:
    body = "D3200"
    lenses = [
        "AT-X 116 PRO DX II 11-16mm f/2.8",
        "AF-S DX 35mm f/1.8G",
        "AF-S DX 18-55mm f/3.5-5.6G VR",
    ]
    recipe = {
        "focal_mm": 50.0,
        "aperture_f": 1.8,
        "shutter_sec": 1/125,
        "iso": 100,
    }

    print(f"Body: {body}")
    print(f"Lenses: {lenses}")
    print(f"Recipe: {recipe}\n")
    pprint(rank_lenses(body, lenses, recipe))