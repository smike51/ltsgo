"""Old maps of a journey: tie a scanned map to coordinates and write proto/map/data/oldmaps.json.

Input: kb/staging/<book>/oldmaps/<id>.json — the map (title, year, author, license, source), its web copy
`img` under proto/map, the size of the original scan and control points `gcp` [name, lon, lat, x, y]
(pixels of the original). Options: `proj: merc`, `wrap: <lon>` (sheet seam),
`crop: [x0, y0, x1, y1]` (an inset cut out as its own picture); a gcp name starting with '-' is skipped. A second-order polynomial lon/lat -> x/y is fitted by least squares; the site
uses it to put the traveller's stop and the route on the old sheet. Residuals are printed per point and
kept in `fit.r`: the site adds them back weighted by inverse distance, so the control towns fall exactly.

    py -3 -I -X utf8 tools/build_oldmaps.py
"""
import glob
import math
import json
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'proto', 'map', 'data', 'oldmaps.json')


def to_uv(m, lon, lat):
    """Map coordinates before the fit: longitudes past the seam of the sheet (`wrap`) moved by 360,
    latitude stretched as on Mercator's projection (`proj: merc`)."""
    if m.get('wrap') is not None and lon < m['wrap']:
        lon += 360
    if m.get('proj') == 'merc':
        lat = math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
    return lon, lat


def terms(u, v):
    return [1.0, u, v, u * u, u * v, v * v]


def solve(A, b):
    """Least squares by normal equations and Gauss elimination (tiny systems)."""
    n = len(A[0])
    M = [[sum(r[i] * r[j] for r in A) for j in range(n)] + [sum(r[i] * y for r, y in zip(A, b))] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * e for a, e in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def jpeg_size(path):
    with open(path, 'rb') as f:
        data = f.read()
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        mk = data[i + 1]
        ln = struct.unpack('>H', data[i + 2:i + 4])[0]
        if mk in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', data[i + 5:i + 9])
            return w, h
        i += 2 + ln
    raise ValueError('no size in ' + path)


def build_one(m):
    img = os.path.join(ROOT, 'proto', 'map', m['img'])
    w, h = jpeg_size(img)
    ow, oh = (m['crop'][2] - m['crop'][0], m['crop'][3] - m['crop'][1]) if m.get('crop') else m['orig_size']
    k = w / ow
    x0, y0 = (m.get('crop') or [0, 0])[:2]  # a part of the sheet (an inset) cut out as its own picture
    gcp = [[g[0], *to_uv(m, g[1], g[2]), g[3] - x0, g[4] - y0] for g in m['gcp'] if not str(g[0]).startswith('-')]
    lons = [g[1] for g in gcp]
    lats = [g[2] for g in gcp]
    c = [sum(lons) / len(lons), sum(lats) / len(lats)]  # centre, to keep the numbers small
    A = [terms(g[1] - c[0], g[2] - c[1]) for g in gcp]
    fx = solve(A, [g[3] * k for g in gcp])
    fy = solve(A, [g[4] * k for g in gcp])
    worst, resid = 0, []
    for g, row in zip(gcp, A):
        dx = sum(a * b for a, b in zip(row, fx)) - g[3] * k
        dy = sum(a * b for a, b in zip(row, fy)) - g[4] * k
        d = (dx * dx + dy * dy) ** 0.5 / k
        worst = max(worst, d)
        resid.append([g[1], g[2], round(-dx, 1), round(-dy, 1)])  # the site adds these back, weighted by distance
        print(f"  {g[0]:<22} {d:6.1f} px")
    print(f"  {m['id']}: worst {worst:.1f} px of the original ({ow}x{oh})")
    keep = ('id', 'title', 'short', 'year', 'author', 'license', 'source', 'source_url', 'page_url', 'img', 'note',
            'from_stop', 'to_stop', 'intro_stop')
    out = {x: m[x] for x in keep if x in m}
    fit = {'c': c, 'x': [round(v, 4) for v in fx], 'y': [round(v, 4) for v in fy], 'r': resid}
    for x in ('wrap', 'proj'):
        if m.get(x) is not None:
            fit[x] = m[x]
    out.update(w=w, h=h, fit=fit)
    return out


def main():
    res = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'kb', 'staging', '*', 'oldmaps', '*.json'))):
        m = json.load(open(p, encoding='utf-8'))
        res.setdefault(m['journey'], []).append(build_one(m))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print('wrote', OUT, sum(len(v) for v in res.values()), 'maps')


if __name__ == '__main__':
    main()
