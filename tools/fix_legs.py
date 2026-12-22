"""Legs as they were travelled: the whole road (not OSRM's coarse overview), boats on rivers and lakes,
ships through open water, and legs made of several transports as the book tells them.

Called by enrich_stops.py for every journey (so also at the end of build_proto_data.py); runs on its own too:

    py -3 -I -X utf8 tools/fix_legs.py

1. Every land leg drawn by road is fetched again with the full geometry (route_legs.Roads(full=True), cached in
   kb/staging/<book>/route/road_legs.json) — no more 40-60 km straight pieces cutting corners. If the car route is
   far longer than the straight line (a closed border, a motorway detour) the foot route is tried.
   A land leg left as a straight line is tried by road again.
2. A water leg drawn as a straight line over land (a river: Lyon -> Trévoux on the Saône) follows the river.
3. kb/staging/<book>/route/leg_fix.json — what the book says about a leg, per stop key ("thun#2" = second visit):
   {"transport": "water", "vessel": "boat"|"ship"|"frigate", "transport_text": "...", "note": "why",
   "back": {"text": why the book itself returns to a place already visited, "para": "§ …"} - shown to the reader,
   "mark": marker file of img/markers for this leg instead of the default one (greek, raft, junk…), "mark_stop": the one
   standing at the stop (Odysseus tied to the mast at the Sirens),
    "parts": [{"tr": "carriage", "by": "road", "to": [lon, lat]}, {"tr": "water", "by": "river"}]}
   by: road (car), foot, river (Natural Earth centrelines), lake (through the lake polygon), sea (great circles
   through "via" points, checked against land), line (straight). The last part ends at the stop.
   The parts become stop.leg_parts (the site switches the traveller's figure where each part ends).
"""
import heapq
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_legs as rl  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "kb", "staging", "_shared", "geo")
LAKES_URL = "https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@v5.1.2/geojson/{}.geojson"
_cache = {}


def land():
    if "land" not in _cache:
        _cache["land"] = rl.Land(os.path.join(GEO, "ne_50m_land.geojson"))
    return _cache["land"]


def rivers():
    if "rivers" not in _cache:
        _cache["rivers"] = rl.Rivers(os.path.join(GEO, "ne_10m_rivers.geojson"))
    return _cache["rivers"]


def lakes():
    """Lake outlines (Natural Earth 10m, the European supplement first: it has the Swiss and Italian lakes)."""
    if "lakes" not in _cache:
        out = []
        for name in ("ne_10m_lakes_europe", "ne_10m_lakes"):
            p = os.path.join(GEO, name + ".geojson")
            if not os.path.exists(p):
                import urllib.request
                urllib.request.urlretrieve(LAKES_URL.format(name), p)
            for f in json.load(open(p, encoding="utf-8"))["features"]:
                g = f["geometry"]
                if not g:
                    continue
                for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
                    xs, ys = [c[0] for c in poly[0]], [c[1] for c in poly[0]]
                    out.append((min(xs), min(ys), max(xs), max(ys), poly))
        _cache["lakes"] = out
    return _cache["lakes"]


def in_ring(x, y, r):
    c = False
    for i in range(len(r)):
        (xa, ya), (xb, yb) = r[i - 1][:2], r[i][:2]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
            c = not c
    return c


def lake_leg(a, b, cell=0.0025, reach_km=6):
    """Through the lake whose outline comes nearest to both ends: A* on a grid of water cells, then string-pulled."""
    best = None
    for x0, y0, x1, y1, poly in lakes():
        if x0 - .1 <= min(a[0], b[0]) and max(a[0], b[0]) <= x1 + .1 and y0 - .1 <= min(a[1], b[1]) and max(a[1], b[1]) <= y1 + .1:
            area = (x1 - x0) * (y1 - y0)
            if best is None or area < best[0]:
                best = (area, x0, y0, x1, y1, poly)
    if not best:
        return None
    _, x0, y0, x1, y1, poly = best
    x0, y0 = x0 - cell, y0 - cell
    nx, ny = int((x1 - x0) / cell) + 3, int((y1 - y0) / cell) + 3
    water = [[in_ring(x0 + (i + .5) * cell, y0 + (j + .5) * cell, poly[0]) and
              not any(in_ring(x0 + (i + .5) * cell, y0 + (j + .5) * cell, h) for h in poly[1:])
              for j in range(ny)] for i in range(nx)]
    ctr = lambda i, j: (x0 + (i + .5) * cell, y0 + (j + .5) * cell)

    def snap(p):
        cs = [(rl.gc_dist(p, ctr(i, j)), i, j) for i in range(nx) for j in range(ny) if water[i][j]]
        d, i, j = min(cs)
        return (i, j) if d < reach_km else None
    s, t = snap(a), snap(b)
    if not s or not t:
        return None
    k = math.cos(math.radians(a[1]))
    h = lambda c: math.hypot((c[0] - t[0]) * k, c[1] - t[1])
    dist, prev, q = {s: 0}, {}, [(h(s), s)]
    while q:
        _, u = heapq.heappop(q)
        if u == t:
            break
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                v = (u[0] + di, u[1] + dj)
                if (di or dj) and 0 <= v[0] < nx and 0 <= v[1] < ny and water[v[0]][v[1]]:
                    nd = dist[u] + math.hypot(di * k, dj)
                    if nd < dist.get(v, 1e18):
                        dist[v], prev[v] = nd, u
                        heapq.heappush(q, (nd + h(v), v))
    if t not in dist:
        return None
    path = [t]
    while path[-1] != s:
        path.append(prev[path[-1]])
    path.reverse()

    def clear(c1, c2):  # straight line between two cells stays on water
        n = int(max(abs(c2[0] - c1[0]), abs(c2[1] - c1[1])) * 2) + 1
        return all(water[round(c1[0] + (c2[0] - c1[0]) * m / n)][round(c1[1] + (c2[1] - c1[1]) * m / n)] for m in range(n + 1))
    pulled, i = [path[0]], 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not clear(path[i], path[j]):
            j -= 1
        pulled.append(path[j])
        i = j
    return [list(a)] + [[round(c, 4) for c in ctr(*c)] for c in pulled] + [list(b)]


def sea_leg(a, b, via):
    pts = [list(a), *via, list(b)]
    out = [pts[0]]
    for p, q in zip(pts, pts[1:]):
        out += rl.gc_line(p, q, step_km=10)[1:]
    if rl.crosses_land(land(), out, skip_km=8):
        print("   ! sea leg touches land (50m coast):", [round(c, 2) for c in a], "->", [round(c, 2) for c in b])
    return out


def ratio_ok(seg, a, b, k=1.6, plus=5):
    km = sum(rl.gc_dist(seg[i], seg[i + 1]) for i in range(len(seg) - 1))
    return km <= k * rl.gc_dist(a, b) + plus


def road(roads, a, b, foot=False):
    seg = roads.leg(a, b, "foot" if foot else "car")
    if seg and (foot or ratio_ok(seg, a, b)):
        return seg
    alt = roads.leg(a, b, "foot") if not foot else None
    if alt and ratio_ok(alt, a, b, 1.8, 8):
        return alt
    return seg


def part(roads, by, a, b, via=()):
    if by in ("road", "foot"):
        return road(roads, a, b, by == "foot"), "road"
    if by == "river":
        seg = rivers().leg(a, b)
        # the town is beside the river: drop a first/last river vertex that lies beyond the next one (a spike)
        while seg and len(seg) > 3 and rl.gc_dist(seg[0], seg[2]) < rl.gc_dist(seg[0], seg[1]):
            del seg[1]
        while seg and len(seg) > 3 and rl.gc_dist(seg[-1], seg[-3]) < rl.gc_dist(seg[-1], seg[-2]):
            del seg[-2]
        return seg, "river"
    if by == "lake":
        return lake_leg(a, b), "lake"
    if by == "sea":
        return sea_leg(a, b, via), "sea"
    return rl.gc_line(a, b, 5), "gc"


def apply(D, book):
    S = D["stops"]
    fx_path = os.path.join(ROOT, "kb", "staging", book, "route", "leg_fix.json")
    FX = json.load(open(fx_path, encoding="utf-8")).get("legs", {}) if os.path.exists(fx_path) else {}
    roads = rl.Roads(os.path.join(ROOT, "kb", "staging", book, "route", "road_legs.json"), full=True)
    after = {w.get("after") for w in D.get("waypoints") or [] if not w.get("pass")}  # a pass is only a card
    seen, n_road, n_fix = {}, 0, 0
    for i in range(1, len(S)):
        a, b = S[i - 1], S[i]
        seen[b["key"]] = seen.get(b["key"], 0) + 1
        fx = FX.get(f'{b["key"]}#{seen[b["key"]]}') or (FX.get(b["key"]) if seen[b["key"]] == 1 else None)
        A, B = (a["lon"], a["lat"]), (b["lon"], b["lat"])
        if fx:
            for k in ("transport", "transport_text", "vessel", "back", "mark", "mark_stop"):
                if k in fx:
                    b[k] = fx[k]
            if fx.get("parts"):
                coords, hows, parts, p0 = [list(A)], [], [], A
                for n, p in enumerate(fx["parts"]):
                    q = tuple(p["to"]) if p.get("to") else B
                    seg, how = part(roads, p.get("by", "road"), p0, q, p.get("via", []))
                    if not seg:
                        print(f"   ! {b['key']}: part {n} by {p.get('by')} not found, straight line")
                        seg, how = rl.gc_line(p0, q, 5), "gc"
                    coords += seg[1:]
                    hows.append(how)
                    if n < len(fx["parts"]) - 1:
                        parts.append({"tr": p["tr"], "until": [round(q[0], 4), round(q[1], 4)]})
                    p0 = q
                b["transport"] = fx["parts"][-1]["tr"]
                b["leg"] = rl.unwrap(coords)
                b["leg_how"] = "+".join(dict.fromkeys(hows))
                if parts:
                    b["leg_parts"] = parts
                else:
                    b.pop("leg_parts", None)
                n_fix += 1
                continue
            n_fix += 1
        if (i - 1) in after or b.get("leg_parts"):
            continue  # a sea leg through the book's waypoints, or parts set elsewhere: keep
        tr = b.get("transport")
        if tr != "water" and b.get("leg_how") in ("road", "gc"):
            seg = road(roads, A, B, tr == "foot")
            if seg and ratio_ok(seg, A, B, 2.2, 25):
                b["leg"], b["leg_how"] = rl.unwrap(seg), "road"
                n_road += 1
        elif tr == "water" and b.get("leg_how") == "gc" and rl.crosses_land(land(), rl.gc_line(A, B, 2), skip_km=2):
            seg, _ = part(roads, "river", A, B)
            if seg:
                b["leg"], b["leg_how"] = rl.unwrap(seg), "river"
    roads.save()
    print(f"   legs: {n_road} by road in full detail, {n_fix} from leg_fix.json")


if __name__ == "__main__":
    import enrich_stops
    enrich_stops.enrich()
