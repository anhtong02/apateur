-- Mount 
INSERT INTO mounts (name, manufacturer) VALUES ('Nikon F', 'Nikon')
ON CONFLICT (name) DO NOTHING;

-- camera body
INSERT INTO camera_bodies (brand, model, mount_id, crop_factor)
VALUES ('Nikon', 'D3200', 1, 1.5)
ON CONFLICT (brand, model) DO NOTHING;

-- A few lenses (mount_id 1 = Nikon F)
INSERT INTO lenses (brand, model, native_mount_id, focal_min_mm, focal_max_mm, aperture_max) VALUES
  ('Tokina', 'AT-X 116 PRO DX II 11-16mm f/2.8', 1, 11, 16, 2.8),
  ('Nikon',  'AF-S DX 35mm f/1.8G',           1, 35, 35, 1.8),
  ('Nikon',  'AF-S DX 18-55mm f/3.5-5.6G VR', 1, 18, 55, 3.5)
ON CONFLICT (brand, model) DO NOTHING;

INSERT INTO compatibility (body_id, lens_id, fit, autofocus, notes) VALUES
  (1, 1, 'native', TRUE, 'AF-S DX II; in-lens motor, full autofocus on D3200'),
  (1, 2, 'native', TRUE, 'AF-S; ideal everyday prime'),
  (1, 3, 'native', TRUE, 'Kit lens; AF-S VR')
ON CONFLICT (body_id, lens_id) DO NOTHING;