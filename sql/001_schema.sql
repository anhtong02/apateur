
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
)

