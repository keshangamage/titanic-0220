"""
Builds public/assets/stars.bin and src/data/sky.json: the real sky over the
North Atlantic in the early hours (GMT) of 15 April 1912.

Input: Yale Bright Star Catalogue, 5th rev. ed. (bsc5.dat) and JPL DE421.
Usage: python build_stars.py <path to bsc5.dat> <folder for ephemeris cache>

stars.bin: little-endian int16 x 5 per star: x, y, z (unit vector, equatorial
frame of date, /32767), V magnitude x1000, B-V x1000. Sorted bright to faint.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from skyfield.api import Loader, Star, wgs84

bsc, cache = Path(sys.argv[1]), Path(sys.argv[2])
root = Path(__file__).resolve().parents[2]
load = Loader(str(cache))
ts = load.timescale()
eph = load("de421.bsp")
LAT, LON = 41.7667, -49.95           # near the collision, ~41 46 N 49-50 W
GMT_OFFSET = 2 + 58 / 60             # ship time + 2h58m = GMT (Halpern)
t0 = ts.utc(1912, 4, 14, 23, 35 + GMT_OFFSET * 60)
t1 = ts.utc(1912, 4, 14, 23, 35 + GMT_OFFSET * 60 + 165)
earth = eph["earth"]

rows = []
for line in bsc.read_text("latin-1").splitlines():
    try:
        h, m, s = int(line[75:77]), int(line[77:79]), float(line[79:83])
        sg = -1 if line[83] == "-" else 1
        d, dm, ds = int(line[84:86]), int(line[86:88]), int(line[88:90])
        mag = float(line[102:107])
    except ValueError:
        continue
    bv = line[109:114].strip()
    pmra, pmde = line[148:154].strip(), line[154:160].strip()
    rows.append((h + m / 60 + s / 3600, sg * (d + dm / 60 + ds / 3600), mag,
                 float(bv) if bv else 0.6, float(pmra or 0) * 1000, float(pmde or 0) * 1000))
rows = [r for r in rows if r[2] <= 6.3]
rows.sort(key=lambda r: r[2])
a = np.array(rows)
star = Star(ra_hours=a[:, 0], dec_degrees=a[:, 1],
            ra_mas_per_year=a[:, 4],
            dec_mas_per_year=a[:, 5])
ra, dec, _ = earth.at(t0).observe(star).radec(epoch="date")
ra, dec = ra.radians, dec.radians
xyz = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], 1)
out = np.zeros((len(a), 5), dtype="<i2")
out[:, :3] = np.round(xyz * 32767)
out[:, 3] = np.round(a[:, 2] * 1000)
out[:, 4] = np.round(np.clip(a[:, 3], -0.4, 2.2) * 1000)
(root / "public/assets/stars.bin").write_bytes(out.tobytes())

obs = earth + wgs84.latlon(LAT, LON)
bodies = {}
for name, key in [("Moon", "moon"), ("Sun", "sun"), ("Mercury", "mercury"), ("Venus", "venus"),
                  ("Mars", "mars"), ("Jupiter", "jupiter barycenter"), ("Saturn", "saturn barycenter")]:
    r = {}
    for tag, t in (("start", t0), ("end", t1)):
        app = obs.at(t).observe(eph[key]).apparent()
        alt, az, _ = app.altaz()
        r[tag] = {"alt": round(alt.degrees, 1), "az": round(az.degrees, 1)}
    pra, pdec, _ = earth.at(t0).observe(eph[key]).radec(epoch="date")
    r["dir"] = [round(float(v), 5) for v in (math.cos(pdec.radians) * math.cos(pra.radians),
                math.cos(pdec.radians) * math.sin(pra.radians), math.sin(pdec.radians))]
    bodies[name] = r
json.dump({"latitude": LAT, "longitude": LON, "gastHoursAtStart": round(t0.gast, 6),
           "starCount": len(a), "bodies": bodies}, open(root / "src/data/sky.json", "w"), indent=2)
print(len(a), "stars;", t0.utc_iso(), "->", t1.utc_iso())
for k, v in bodies.items():
    print(k, v["start"], v["end"])
names = {"Vega": (18.6156, 38.78), "Arcturus": (14.261, 19.18), "Spica": (13.42, -11.16), "Regulus": (10.139, 11.97),
         "Capella": (5.278, 46.0), "Pollux": (7.755, 28.03), "Deneb": (20.69, 45.28), "Antares": (16.49, -26.43),
         "Altair": (19.846, 8.87), "Dubhe": (11.062, 61.75), "Polaris": (2.53, 89.26), "Procyon": (7.655, 5.22)}
for n, (r, d) in names.items():
    s = Star(ra_hours=r, dec_degrees=d)
    p = [obs.at(t).observe(s).apparent().altaz() for t in (t0, t1)]
    print(n, [(round(q[0].degrees), round(q[1].degrees)) for q in p])
