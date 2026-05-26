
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