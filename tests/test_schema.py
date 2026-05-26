import psycopg

DB = "postgresql://apateur:apateur@localhost:5432/apateur"

def test_d3200_lens_ranking():
    with psycopg.connect(DB) as conn:
        rows = conn.execute("""
            SELECT l.model, l.aperture_max, c.autofocus
            FROM compatibility c
            JOIN lenses l        ON l.lens_id = c.lens_id
            JOIN camera_bodies b ON b.body_id = c.body_id
            WHERE b.model = 'D3200'
            ORDER BY l.aperture_max ASC
        """).fetchall()

    assert len(rows) == 3
    assert rows[0][1] < rows[-1][1]          # sorted widest aperture first
    assert all(r[2] is True for r in rows)   # all three autofocus on D3200