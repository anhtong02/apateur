
-- A lens mount standard (Nikon F, Nikon Z, Canon EF...)
CREATE TABLE mounts (
    mount_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    manufacturer TEXT NOT NULL
);

CREATE TABLE camera_bodies (
    body_id SERIAL PRIMARY KEY,
    brand TEXT NOT NULL,
    model TEXT NOT NULL, 
    mount_id INTEGER NOT NULL REFERENCES mounts(mount_id),
    crop_factor NUMERIC(4,2) NOT NULL,
    UNIQUE (brand, model)
);

-- lens table, perture + focal range drive the recommendation scoring later

CREATE TABLE lenses (
    lens_id SERIAL PRIMARY KEY,
    brand TEXT NOT NULL,
    model TEXT NOT NULL,
    native_mount_id INTEGER NOT NULL REFERENCES mounts(mount_id),
    focal_min_mm NUMERIC(6,1) NOT NULL,
    focal_max_mm NUMERIC(6,1) NOT NULL,
    aperture_max NUMERIC (4,2) NOT NULL,
    UNIQUE (brand, model)
);

-- Many-to-many: which lens works on which body, and how well.
CREATE TABLE compatibility (
    body_id    INTEGER NOT NULL REFERENCES camera_bodies(body_id),
    lens_id    INTEGER NOT NULL REFERENCES lenses(lens_id),
    fit        TEXT NOT NULL
               CHECK (fit IN ('native', 'adapter', 'incompatible')),
    autofocus  BOOLEAN NOT NULL DEFAULT TRUE,
    notes      TEXT,
    PRIMARY KEY (body_id, lens_id)
);

-- Photos and their extracted EXIF. All settings nullable (Risk 1: EXIF is often missing).
CREATE TABLE photos (
    photo_id      SERIAL PRIMARY KEY,
    source        TEXT NOT NULL,            -- where it came from: 'sample', 'unsplash', etc.
    source_path   TEXT NOT NULL,            -- original file path or id
    camera_make   TEXT,
    camera_model  TEXT,
    lens_model    TEXT,
    focal_mm      NUMERIC(6,1),
    aperture_f    NUMERIC(4,2),
    shutter_sec   NUMERIC(12,6),
    iso           INTEGER,
    credibility   NUMERIC(3,2) NOT NULL DEFAULT 0,   -- fraction of core fields present (0.00–1.00),   -- did we get the core 4 settings?
    ingested_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source, source_path)
);

CREATE TABLE photo_embeddings(
    photo_id INTEGER PRIMARY KEY REFERENCES photos(photo_id) ON DELETE CASCADE, --if a photo is delete, the embedding too
    model_name TEXT NOT NULL,
    embedding vector(512) NOT NULL,
    embedded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Photo categories (landscape, portrait, etc.), assigned by CLIP zero-shot tagging.
CREATE TABLE photo_shot_types (
    photo_id   INTEGER NOT NULL REFERENCES photos(photo_id) ON DELETE CASCADE,
    shot_type  TEXT NOT NULL,
    confidence NUMERIC(5,4) NOT NULL,
    PRIMARY KEY (photo_id, shot_type)
);

CREATE TABLE users(
    user_id SERIAL PRIMARY KEY,
    handle TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_gear(
    user_id INTEGER NOT NULL users(user_id) ON DELETE CASCADE
)