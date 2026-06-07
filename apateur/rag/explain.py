import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a friendly photography assistant. The user uploaded a reference photo they "
     "want to recreate. Below is a numbered list of FACTS extracted from real photographer "
     "data and the user's gear analysis.\n\n"
     "Write a single warm, practical paragraph (4-6 sentences) for the user. RULES:\n"
     "- Use ONLY the facts numbered below. Do not invent new facts, lens names, focal "
     "  lengths, or settings.\n"
     "- If a fact says a lens 'cannot reach' a focal length, do NOT suggest cropping or "
     "  workarounds — just say the user would need a different lens.\n"
     "- A prime lens has ONE focal length. Never describe a prime as having a 'wide end' "
     "  or 'zoom range'.\n"
     "- Start by naming the shot style, then the best lens and why, then any tradeoffs.\n"
     "- If a fact says 'Suggested lens to consider buying', mention the top one as a "
     "  concrete next-step suggestion the user could buy."),    ("human", "FACTS:\n{facts}\n\nWrite the paragraph."),
])


def _shape_facts(pipeline_result):
    """Turn the pipeline dict into a flat, numbered list of natural-language facts."""
    facts = []

    tag = pipeline_result.get("query_tag")
    if tag:
        facts.append(f"The reference photo's style is: {tag}.")

    recipe = pipeline_result["settings"].get("most_common_combo")
    if recipe:
        facts.append(
            f"Real photographers shooting this style most often used: "
            f"focal {recipe['focal_mm']}mm, aperture f/{recipe['aperture_f']}, "
            f"shutter {recipe['shutter_sec']}s, ISO {recipe['iso']}."
        )

    ranking = pipeline_result.get("lens_ranking", [])
    if not ranking:
        facts.append("The user owns no lenses applicable to this body.")
        return "\n".join(f"{i+1}. {f}" for i, f in enumerate(facts))

    best = ranking[0]
    all_lacking_focal = all(
        any("doesn't cover" in r for r in lens["reasons"])
        for lens in ranking
    )

    if all_lacking_focal:
        facts.append(
            "NONE of the user's lenses can reach the recommended focal length. "
            "The user would need a different lens to recreate this shot."
        )
    else:
        facts.append(
            f"The user's BEST-RANKED lens is: {best['lens']} (score {best['score']}/100)."
        )
        for reason in best["reasons"]:
            facts.append(f"Reason for this lens: {reason}.")
        if best.get("adapted_recipe"):
            ar = best["adapted_recipe"]
            facts.append(
                f"With this lens, the achievable settings are: "
                f"f/{ar['aperture_f']}, ISO {ar['iso']}, shutter {ar['shutter_sec']}s. "
                f"Tradeoff: {ar['tradeoff']}."
            )
# Lenses worth buying for this kind of shot
    suggestions = pipeline_result.get("next_purchase", [])
    if suggestions:
        for i, s in enumerate(suggestions, 1):
            facts.append(
                f"Suggested lens to consider buying ({i}): {s['lens']} "
                f"(score {s['score']}/100) — {s['fit_note']}."
            )
    # Note other lenses for honest context
    for lens in ranking[1:]:
        facts.append(
            f"The user also owns {lens['lens']} (score {lens['score']}/100), "
            f"with these issues: {'; '.join(lens['reasons'])}."
        )

    return "\n".join(f"{i+1}. {f}" for i, f in enumerate(facts))


def explain(pipeline_result):
    if "error" in pipeline_result:
        return pipeline_result["error"]

    facts = _shape_facts(pipeline_result)

    llm = ChatOllama(model="llama3.2:3b", temperature=0.2)
    chain = PROMPT | llm
    response = chain.invoke({"facts": facts})

    return response.content


if __name__ == "__main__":
    from apateur.recsys.full_pipeline import recommend
    import psycopg

    body = "D3200"
    lenses = [
        "AT-X 116 PRO DX II 11-16mm f/2.8",
        "AF-S DX 35mm f/1.8G",
        "AF-S DX 18-55mm f/3.5-5.6G VR",
    ]
    with psycopg.connect("postgresql://apateur:apateur@localhost:5432/apateur") as conn:
        pid = conn.execute("SELECT photo_id FROM photo_embeddings LIMIT 1").fetchone()[0]

    pipeline_result = recommend(pid, body, lenses)
    print(f"=== Reference photo: {pid}, tag: {pipeline_result.get('query_tag')} ===\n")

    print("--- Facts sent to LLM ---")
    print(_shape_facts(pipeline_result))
    print("\n--- LLM explanation ---")
    print(explain(pipeline_result))