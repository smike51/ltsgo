import json,re,sys
book=sys.argv[1]; refs=sys.argv[2].split(','); kw=re.compile(sys.argv[3] if len(sys.argv)>3 else r'трактир|отел|hotel|гостиниц|корчм|кофейн|таверн|ночев|ночлег|пансион', re.I)
P={p['seq']:p for p in map(json.loads,open(f'texts/{book}/passages.jsonl',encoding='utf8'))}
for r in refs:
    q,k=map(int,r.split('.')); t=' '.join(P[q]['body'].split('\n\n')[k-1].split())
    ms=[m.start() for m in kw.finditer(t)] or [0]
    a=max(0,ms[0]-220); b=min(len(t),ms[-1]+220)
    print(f'## {r} [{P[q]["heading"]}]', t[a:b]); print()
