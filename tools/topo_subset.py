"""Cut a TopoJSON countries file down to the named countries, dropping unused arcs.
Usage: python tools/topo_subset.py in.json out.json "France,Switzerland,..." """
import json, sys

src, dst, names = sys.argv[1], sys.argv[2], set(sys.argv[3].split(','))
d = json.load(open(src, encoding='utf-8'))
geoms = [g for g in d['objects']['countries']['geometries'] if g.get('properties', {}).get('name') in names]
missing = names - {g['properties']['name'] for g in geoms}
if missing: print('not found:', sorted(missing))
used, remap = [], {}
def walk(a):
    if isinstance(a, int):
        i = a if a >= 0 else ~a
        if i not in remap: remap[i] = len(used); used.append(i)
        return remap[i] if a >= 0 else ~remap[i]
    return [walk(x) for x in a]
for g in geoms:
    g['arcs'] = walk(g['arcs'])
d['objects']['countries']['geometries'] = geoms
d['arcs'] = [d['arcs'][i] for i in used]
d.pop('bbox', None)
json.dump(d, open(dst, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
print(len(geoms), 'countries,', len(used), 'arcs')
