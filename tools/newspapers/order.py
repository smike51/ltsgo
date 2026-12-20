import sys, json
src, out = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(src, encoding='utf-8')]
TOP = ['1856-01-05_28_778', 'ddd:010788176', 'ddd:010483227', 'ddd:010924577', '1853-12-31_23_661', 'ddd:010788023', 'ddd:010482833', 'ddd:010482874',
       'MMCC01:048204029', 'ddd:010483287', '1855-10-20_27_766', '1855-10-06_27_764', '1853-11-19_23_654', '1854-11-25_25_714', '1853-01-01_22_601',
       'Commodore_Perry', 'ddd:000016203', 'ddd:010482841', 'MMCC01:048210201', '1855-01-27_26_725', 'ddd:010086707']
def rank(r):
    u = r.get('url_scan') or ''
    for i, k in enumerate(TOP):
        if k in u: return (0, i)
    d = r['date'].get('gregorian') or r['date'].get('year')
    return (1, d)
rows.sort(key=rank)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(rows))
