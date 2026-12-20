import sys, os, json, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import np_lib
ROOT = sys.argv[1]; out = sys.argv[2]; parts = sys.argv[3:]
def load(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(os.path.dirname(os.path.abspath(__file__)), n + '.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
stops = {}; 
for j in ('goncharov-1852', 'karamzin-1789'):
    d = json.load(open(os.path.join(ROOT, 'proto/map/data', j + '.json'), encoding='utf-8'))
    stops[j] = [s['key'] for s in d['stops']]
people = {p['key'] if isinstance(p, dict) else p for p in json.load(open(os.path.join(ROOT, 'proto/map/data/people/index.json'), encoding='utf-8'))}
rows = []; err = 0
for part in parts:
    m = load(part)
    for it in m.ITEMS:
        it = dict(it); src = it.pop('src', None)
        try:
            if src and src[0] == 'delpher': base = np_lib.delpher(src[1], src[2], src[3])
            elif src and src[0] == 'iln': base = np_lib.iln(src[1], src[2], src[3], src[4])
            else: base = {}
        except Exception as e:
            print('ERR', src, e); err += 1; continue
        j = it.get('journey', m.J)
        if it.get('stop') and it['stop'] not in stops[j]: print('BAD STOP', it['stop']); err += 1
        if it.get('stop_i') is not None and stops[j][it['stop_i']] != it['stop']: print('BAD STOP_I', it['stop'], it['stop_i']); err += 1
        for p in it.get('people', []):
            if p not in people: print('BAD PERSON', p); err += 1
        title = it.pop('title', None) or base.get('title')
        row = {'journey': j, 'paper': it.pop('paper', None) or base.get('paper'), 'place': it.pop('place', None),
               'date': it.pop('date', None) or base.get('date'), 'title': title, 'lang': it.pop('lang'),
               'summary_ru': it.pop('summary_ru'), 'quote': it.pop('quote', None) or base.get('quote'), 'translation_ru': it.pop('translation_ru', None),
               'url_scan': it.pop('url_scan', None) or base.get('url_scan'), 'url_item': it.pop('url_item', None) or base.get('url_item'),
               'image': it.pop('image', None), 'stop': it.pop('stop', None)}
        if 'stop_i' in it: row['stop_i'] = it.pop('stop_i')
        row.update({'people': it.pop('people', []), 'event': it.pop('event', None), 'source_archive': it.pop('source_archive', None) or base.get('source_archive')})
        if base.get('ocr_url'): row['ocr_url'] = base['ocr_url']
        row.update({'status': 'proposal', 'why': it.pop('why', '')})
        row.update(it)
        rows.append(row)
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('rows', len(rows), 'errors', err)
