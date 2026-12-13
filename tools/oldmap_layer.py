"""Old maps as a map layer: each tied sheet (proto/map/data/oldmaps.json, made by build_oldmaps.py) is warped
into Web Mercator so it lies under the route on the main map — the journey over the maps of its time.

    py -3 -P -X utf8 tools/oldmap_layer.py      (numpy + Pillow from the user site, hence -P, not -I)

For every pixel of the output the same polynomial + control-town residuals as the site's omXY() give the
pixel of the old sheet. The sheet is kept without its frame (INSET) and only as far
as the box of its control towns widened by WIDEN: far from them the polynomial runs away. A sheet is left out with "layer": false in its
kb/staging/<book>/oldmaps/<id>.json (the world map of 1852: one seam, the whole globe).
Out: proto/map/img/oldmaps/layer/<id>.webp and proto/map/data/oldlayers.json
     {journey: [{id, img, coords: [[w, n], [e, n], [e, s], [w, s]], short, year, author, license, source, page_url}]}
"""
import glob
import json
import math
import os

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, "proto", "map")
OUTDIR = os.path.join(MAP, "img", "oldmaps", "layer")
WIDEN, MAXPX, INSET = 1.4, 3200, .025


def merc_y(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def inv_merc_y(y):
    return np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2)


def to_px(m, lon0, lat0):
    """numpy version of omXY in app.js: lon/lat -> pixel of the web copy."""
    f = m["fit"]
    lon = np.where(lon0 < f["wrap"], lon0 + 360, lon0) if f.get("wrap") is not None else lon0
    lat = np.degrees(merc_y(lat0)) if f.get("proj") == "merc" else lat0
    u, v = lon - f["c"][0], lat - f["c"][1]
    T = [np.ones_like(u), u, v, u * u, u * v, v * v]
    x = sum(t * c for t, c in zip(T, f["x"]))
    y = sum(t * c for t, c in zip(T, f["y"]))
    sw = np.zeros_like(u); sx = np.zeros_like(u); sy = np.zeros_like(u)
    k = np.cos(np.radians(lat0))
    for lo, la, dx, dy in f["r"]:
        d2 = ((lon - lo) * k) ** 2 + (lat - la) ** 2
        w = 1 / np.maximum(d2 * d2, 1e-16)
        sw += w; sx += w * dx; sy += w * dy
    return x + sx / sw, y + sy / sw


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def in_poly(x, y, poly):
    inside = np.zeros_like(x, dtype=bool)
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i - 1], poly[i]
        c = ((ya > y) != (yb > y)) & (x < (xb - xa) * (y - ya) / ((yb - ya) or 1e-12) + xa)
        inside ^= c
    return inside


def build(m, flags):
    src = Image.open(os.path.join(MAP, m["img"])).convert("RGB")
    S = np.asarray(src)
    H, W = S.shape[:2]
    pts = [(r[0] - 360 if m["fit"].get("wrap") is not None and r[0] > 180 else r[0], r[1]) for r in m["fit"]["r"]]
    if m["fit"].get("proj") == "merc":
        pts = [(x, float(inv_merc_y(math.radians(y)))) for x, y in pts]
    h = hull(pts)
    cx, cy = sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
    # the sheet itself (less its frame), as far as WIDEN x the span of the control towns around their box
    w0, e0 = min(p[0] for p in h), max(p[0] for p in h)
    s0, n0 = min(p[1] for p in h), max(p[1] for p in h)
    dx, dy = (e0 - w0) * (WIDEN - 1), (n0 - s0) * (WIDEN - 1)
    w0, e0, s0, n0 = w0 - dx, e0 + dx, max(-80, s0 - dy), min(80, n0 + dy)
    # resolution: about one source pixel per output pixel at the centre
    a, b = to_px(m, np.array([cx, cx + .1]), np.array([cy, cy]))
    px_per_deg = math.hypot(a[1] - a[0], b[1] - b[0]) * 10
    ow = int(min(MAXPX, max(600, (e0 - w0) * px_per_deg)))
    ym0, ym1 = merc_y(s0), merc_y(n0)
    oh = int(ow * (ym1 - ym0) / math.radians(e0 - w0))
    if oh > MAXPX:
        ow, oh = int(ow * MAXPX / oh), MAXPX
    xs = w0 + (np.arange(ow) + .5) / ow * (e0 - w0)
    ys = inv_merc_y(ym1 - (np.arange(oh) + .5) / oh * (ym1 - ym0))
    LON, LAT = np.meshgrid(xs, ys)
    out = np.zeros((oh, ow, 4), dtype=np.uint8)
    step = 256  # rows per chunk: keeps memory small
    for r0 in range(0, oh, step):
        lo, la = LON[r0:r0 + step], LAT[r0:r0 + step]
        X, Y = to_px(m, lo, la)
        ok = (X >= W * INSET) & (X < W * (1 - INSET)) & (Y >= H * INSET) & (Y < H * (1 - INSET))
        xi, yi = np.clip(X, 0, W - 2), np.clip(Y, 0, H - 2)
        x0, y0 = xi.astype(int), yi.astype(int)
        fx, fy = (xi - x0)[..., None], (yi - y0)[..., None]
        c = (S[y0, x0] * (1 - fx) * (1 - fy) + S[y0, x0 + 1] * fx * (1 - fy)
             + S[y0 + 1, x0] * (1 - fx) * fy + S[y0 + 1, x0 + 1] * fx * fy)
        out[r0:r0 + step, :, :3] = c.astype(np.uint8)
        out[r0:r0 + step, :, 3] = np.where(ok, 255, 0)
    os.makedirs(OUTDIR, exist_ok=True)
    name = m["id"] + ".webp"
    Image.fromarray(out, "RGBA").save(os.path.join(OUTDIR, name), "WEBP", quality=72, method=5)
    size = os.path.getsize(os.path.join(OUTDIR, name))
    print(f"  {m['id']}: {ow}x{oh}, {size // 1024} KB, {w0:.2f}..{e0:.2f} / {s0:.2f}..{n0:.2f}")
    keep = ("id", "short", "title", "year", "author", "license", "source", "page_url")
    return {**{k: m[k] for k in keep if k in m}, "img": "img/oldmaps/layer/" + name,
            "coords": [[round(w0, 5), round(n0, 5)], [round(e0, 5), round(n0, 5)], [round(e0, 5), round(s0, 5)], [round(w0, 5), round(s0, 5)]],
            "area": (e0 - w0) * (n0 - s0)}


def main():
    flags = {}
    for p in glob.glob(os.path.join(ROOT, "kb", "staging", "*", "oldmaps", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        flags[d["id"]] = d
    maps = json.load(open(os.path.join(MAP, "data", "oldmaps.json"), encoding="utf-8"))
    res = {}
    for jk, ms in maps.items():
        print(jk)
        lay = [build(m, flags) for m in ms if flags.get(m["id"], {}).get("layer", True) is not False]
        lay.sort(key=lambda x: -x.pop("area"))  # big sheets under, detailed ones on top
        res[jk] = lay
    with open(os.path.join(MAP, "data", "oldlayers.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("wrote data/oldlayers.json")


if __name__ == "__main__":
    main()
