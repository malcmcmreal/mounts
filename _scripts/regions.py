#!/usr/bin/env python3
"""Region (state, province, territory, county…) for every sample with coordinates.

Runs after mount_state.py (see .github/workflows/site.yml). For each sample in
assets/samples-index.json with a latitude and longitude, finds the first-level administrative
area the point falls in, using Natural Earth's "Admin 1 – States, Provinces" boundaries, and
writes it into the row's region (index 11). Samples without coordinates keep the region from the
mineral split sheet ("Australia-Vic" → Victoria). Points just offshore take the nearest area
within ~25 km; points further out keep the sheet's region.

Lookups are cached in _scripts/regions_cache.json (keyed by lat,lon to 4 decimals), so the
boundary file (~40 MB) is only downloaded when there are new coordinates.
Usage: python3 _scripts/regions.py [path/to/ne_10m_admin_1_states_provinces.geojson]
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "assets", "samples-index.json")
CACHE = os.path.join(ROOT, "_scripts", "regions_cache.json")
NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
          "ne_10m_admin_1_states_provinces.geojson")
NEAR = 0.25   # degrees: how far offshore a point may be and still take the nearest area


def key(lat, lon):
    return f"{lat:.4f},{lon:.4f}"


def lookup(points, geo_path=None):
    """{key: region name or ''} for (lat, lon) points."""
    from shapely.geometry import shape, Point
    from shapely.strtree import STRtree
    if not geo_path:
        geo_path = "/tmp/ne_admin1.geojson"
        if not os.path.exists(geo_path):
            urllib.request.urlretrieve(NE_URL, geo_path)
    feats = json.load(open(geo_path, encoding="utf-8"))["features"]
    geoms, names = [], []
    for f in feats:
        p = f["properties"]
        name = p.get("name") or p.get("name_en") or ""
        if name and f.get("geometry"):
            geoms.append(shape(f["geometry"]))
            names.append(name)
    tree = STRtree(geoms)
    out = {}
    for lat, lon in points:
        pt = Point(lon, lat)
        hit = ""
        for i in tree.query(pt, predicate="intersects"):
            hit = names[i]
            break
        if not hit:
            i = tree.nearest(pt)
            if i is not None and geoms[i].distance(pt) <= NEAR:
                hit = names[i]
        out[key(lat, lon)] = hit
    return out


def main():
    d = json.load(open(INDEX, encoding="utf-8"))
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    pts = {(r[8], r[9]) for r in d["samples"] if isinstance(r[8], (int, float)) and isinstance(r[9], (int, float))}
    todo = [p for p in pts if key(*p) not in cache]
    if todo:
        print(f"looking up {len(todo)} new points")
        cache.update(lookup(todo, sys.argv[1] if len(sys.argv) > 1 else None))
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump(dict(sorted(cache.items())), f, ensure_ascii=False, indent=0)
    n = 0
    for r in d["samples"]:
        while len(r) < 12:
            r.append("")
        if isinstance(r[8], (int, float)) and isinstance(r[9], (int, float)):
            reg = cache.get(key(r[8], r[9]), "")
            if reg:
                r[11] = reg
                n += 1
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"region from coordinates for {n} samples; "
          f"{sum(1 for r in d['samples'] if r[11])} of {len(d['samples'])} have a region")


if __name__ == "__main__":
    main()
