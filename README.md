# Apateur

**For the amateur behind the aperture.**
A photography recommendation engine — upload a reference photo, tell it your gear, get the settings real photographers actually used for that kind of shot.

---

## What it does

```
$ py -m apateur.cli inspiration.jpg \
    --body D3200 \
    --lens "AF-S DX 35mm f/1.8G" \
    --lens "AF-S DX 18-55mm f/3.5-5.6G VR"

Reference: inspiration.jpg
Body:      D3200
Lenses:    ['AF-S DX 35mm f/1.8G', 'AF-S DX 18-55mm f/3.5-5.6G VR']

Embedding your photo with CLIP...
Classifying shot style...
  -> 'wildlife' (confidence 0.25)
Finding similar real photographers' shots...
Ranking your lenses against the recommended recipe...
Looking for lenses worth buying for this kind of shot...
Generating natural-language explanation...
============================================================
To recreate a wildlife shot like this, you'll want a lens that
reaches around 90mm. Unfortunately none of your current lenses
do, so it's worth considering an upgrade. A great fit would be
the Tamron SP 90mm f/2.8 Di Macro — it has faster aperture than
you need and the macro capabilities double for close subjects.
============================================================
```

No exact settings promises because same shot could have been created by different settings, in another word, there's no one right answer. The system reports the *distribution* of what real photographers used for visually similar shots.

---

## Why it's interesting

Three layers that each do real work:

**1. Visual understanding (CLIP).** Every photo's pixels are encoded into a 512-dim style vector with OpenAI's CLIP, stored in pgvector for similarity search. Same model's text encoder powers zero-shot tagging into 12 photographic categories, classifies all 22k photos in minutes.e

**2. Recommendation engine.** Nearest-neighbor search (visually similar and same category) yields a settings distribution in photographic units (f-stops, ISO bands, shutter ranges) rather than a single fake-precise number. A lens ranker scores the user's gear against the recipe and computes adapted recipes thru real exposure-equivalence math, for example: "shoot at f/3.5 ISO 400 with the kit lens, expect more noise" instead of "your lens can't do it.

**3. Grounded LLM explanation (RAG).** A LangChain pipeline transforms the structured recommendation into a numbered list of plain-English facts, then a local Llama 3.2 (Ollama) paraphrases with some strict rules like "never suggest cropping," "primes have one focal length."
---

## Architecture

```
                       ┌─────────────────────────────────┐
  reference photo ───▶ │  CLIP image encoder             │ ───▶ 512-d vector
                       └─────────────────────────────────┘
                                       │
                                       ▼
                       ┌─────────────────────────────────┐
                       │  CLIP zero-shot tagger          │ ───▶ shot type
                       └─────────────────────────────────┘
                                       │
                                       ▼
        ┌───────────────────────────────────────────────────────────┐
        │  pgvector nearest-neighbor search                         │
        │  (similar vector AND same tag AND credibility = 1.0)      │
        └───────────────────────────────────────────────────────────┘
                                       │
                                       ▼
                       ┌─────────────────────────────────┐
                       │  Bucketed settings distribution │
                       │  + most common recipe           │
                       └─────────────────────────────────┘
                                       │
       ┌───────────────────────────────┼───────────────────────────────┐
       ▼                                                               ▼
 ┌──────────────────┐                                       ┌──────────────────┐
 │  Lens ranker     │                                       │  Next-purchase   │
 │  (user's gear +  │                                       │  (unowned lenses │
 │  adapted recipe) │                                       │  in catalog)     │
 └──────────────────┘                                       └──────────────────┘
                                       │
                                       ▼
                       ┌─────────────────────────────────┐
                       │  RAG (LangChain + Llama 3.2)    │
                       │  retrieval shaping → paragraph  │
                       └─────────────────────────────────┘
                                       │
                                       ▼
                              grounded explanation
```

---

## Stack

| Layer | Tech |
|---|---|
| Database | PostgreSQL 16 + pgvector (Docker) |
| Ingestion | Pandas (chunked TSV), Pillow (EXIF), Python |
| ML / Embeddings | PyTorch, HuggingFace CLIP (`clip-vit-base-patch32`) |
| RAG / LLM | LangChain, Ollama (Llama 3.2 3B, local) |
| CI | GitHub Actions (schema + integration test on every push) |

22k Unsplash photos embedded and tagged. 27 different kind of lenses. Real Nikon F-mount gear modeling including the D3200's no-AF-motor quirk.

---

## Run it locally

```bash
# 1. Start the database
docker compose up -d

# 2. Load the schema and seed data
psql "$DATABASE_URL" -f sql/001_schema.sql
psql "$DATABASE_URL" -f sql/002_seed_gear.sql
psql "$DATABASE_URL" -f sql/003_seed_catalog.sql

# 3. Set up Python and Ollama
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2:3b

# 4. (Optional) Ingest the Unsplash Lite dataset
#    Download https://unsplash.com/data/lite/latest, unzip into data/unsplash/
py -m apateur.ingestion.unsplash data/unsplash/photos.csv000

# 5. Download images and embed
py -m apateur.embeddings.fetch_images 500   # or more
py -m apateur.embeddings.store
py -m apateur.embeddings.tag

# 6. Try the CLI
py -m apateur.cli your_reference_photo.jpg --body D3200 --lens "AF-S DX 35mm f/1.8G"
```

---


