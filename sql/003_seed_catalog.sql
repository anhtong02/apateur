-- =====================================================================
-- Apateur — Expanded gear catalog
-- Real Nikon F-mount lenses across categories, for the "next purchase" feature.
-- Idempotent — safe to re-run.
-- =====================================================================

-- ---------------------------------------------------------------------
-- More bodies
-- ---------------------------------------------------------------------
INSERT INTO camera_bodies (brand, model, mount_id, crop_factor) VALUES
  ('Nikon', 'D7500', 1, 1.5),
  ('Nikon', 'D850',  1, 1.0),
  ('Nikon', 'Df',    1, 1.0)
ON CONFLICT (brand, model) DO NOTHING;

-- ---------------------------------------------------------------------
-- More lenses (Nikon F-mount, organized by category)
-- ---------------------------------------------------------------------

-- Ultra-wide / wide
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Nikon',   'AF-S 14-24mm f/2.8G ED',          1, 14,   24, 2.8),
  ('Sigma',   '10-20mm f/3.5 EX DC HSM',         1, 10,   20, 3.5),
  ('Nikon',   'AF-S DX 12-24mm f/4G IF-ED',      1, 12,   24, 4.0)
ON CONFLICT (brand, model) DO NOTHING;

-- Normal / standard zooms
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Nikon',   'AF-S 24-70mm f/2.8E ED VR',       1, 24,   70, 2.8),
  ('Tamron',  'SP 24-70mm f/2.8 Di VC USD G2',   1, 24,   70, 2.8),
  ('Nikon',   'AF-S DX 16-80mm f/2.8-4E ED VR',  1, 16,   80, 2.8),
  ('Nikon',   'AF-S 24-120mm f/4G ED VR',        1, 24,  120, 4.0)
ON CONFLICT (brand, model) DO NOTHING;

-- Telephoto zooms
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Nikon',   'AF-S 70-200mm f/2.8E FL ED VR',   1,  70, 200, 2.8),
  ('Nikon',   'AF-S 70-200mm f/4G ED VR',        1,  70, 200, 4.0),
  ('Sigma',   '150-600mm f/5-6.3 DG OS HSM',     1, 150, 600, 5.0),
  ('Nikon',   'AF-P DX 70-300mm f/4.5-6.3G ED',  1,  70, 300, 4.5)
ON CONFLICT (brand, model) DO NOTHING;

-- Fast primes (popular for portraits and low light)
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Nikon',   'AF-S 24mm f/1.8G ED',             1,  24,  24, 1.8),
  ('Nikon',   'AF-S 50mm f/1.4G',                1,  50,  50, 1.4),
  ('Sigma',   '50mm f/1.4 DG HSM Art',           1,  50,  50, 1.4),
  ('Nikon',   'AF-S 85mm f/1.8G',                1,  85,  85, 1.8),
  ('Nikon',   'AF-S 85mm f/1.4G',                1,  85,  85, 1.4),
  ('Nikon',   'AF-S 105mm f/1.4E ED',            1, 105, 105, 1.4)
ON CONFLICT (brand, model) DO NOTHING;

-- Macro lenses
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Nikon',   'AF-S DX Micro 40mm f/2.8G',       1,  40,  40, 2.8),
  ('Nikon',   'AF-S Micro 60mm f/2.8G ED',       1,  60,  60, 2.8),
  ('Nikon',   'AF-S VR Micro 105mm f/2.8G IF-ED',1, 105, 105, 2.8),
  ('Tamron',  'SP 90mm f/2.8 Di Macro VC USD',   1,  90,  90, 2.8)
ON CONFLICT (brand, model) DO NOTHING;

-- Specialty: astro favorites + super-telephoto
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Rokinon', '24mm f/1.4 ED AS IF UMC',         1,  24,  24, 1.4),
  ('Sigma',   '20mm f/1.4 DG HSM Art',           1,  20,  20, 1.4),
  ('Nikon',   'AF-S 200-500mm f/5.6E ED VR',     1, 200, 500, 5.6)
ON CONFLICT (brand, model) DO NOTHING;

-- Auto-populate compatibility for every Nikon F-mount lens × body pair.
-- Modern AF-S/AF-P lenses all have in-lens motors, so AF works on all bodies including D3200.
INSERT INTO compatibility (body_id, lens_id, fit, autofocus, notes)
SELECT b.body_id, l.lens_id, 'native', TRUE, 'Auto-generated: AF-S/AF-P lens on Nikon F body'
FROM camera_bodies b
CROSS JOIN lenses l
WHERE b.mount_id = l.native_mount_id
ON CONFLICT (body_id, lens_id) DO NOTHING;