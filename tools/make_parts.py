# Cut a book into agent-sized parts for crawl/TASK-book-pass.md, with "what we already have" at hand.
# Usage: python -I tools/make_parts.py <book> <target_chars> <seq_from> <seq_to> [prefix]
# Writes crawl/parts/<prefix>-NN.txt (text with "[§ passage.paragraph]" marks) and
# crawl/parts/<prefix>-NN.hand.jsonl (KB staging rows for the same passages: stops, facts, quotes,
# entity_links, and the entities they name). Paragraphs are never split.
import json, sys, os

book, target, s_from, s_to = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
prefix = sys.argv[5] if len(sys.argv) > 5 else book
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = [json.loads(l) for l in open(f'{root}/texts/{book}/passages.jsonl', encoding='utf-8')]
P = [p for p in P if s_from <= p['seq'] <= s_to]

# paragraphs -> parts
parts, cur, size = [], [], 0
for p in P:
    paras = [x for x in p['body'].split('\n\n') if x.strip()]
    for i, para in enumerate(paras, 1):
        if size and size + len(para) > target:
            parts.append(cur); cur, size = [], 0
        cur.append((p, i, para)); size += len(para)
if cur:
    parts.append(cur)

def rows(name):
    f = f'{root}/kb/staging/{book}/merged/{name}.jsonl'
    return [json.loads(l) for l in open(f, encoding='utf-8')] if os.path.exists(f) else []
KB = {n: rows(n) for n in ('stops', 'facts', 'quotes', 'entity_links', 'mentions')}
ENT = {}
for l in open(f'{root}/kb/staging/_shared/entities.jsonl', encoding='utf-8'):
    e = json.loads(l); ENT[e['key']] = e

def seq_of(r):
    return r.get('passage_seq') or r.get('passage_from')

os.makedirs(f'{root}/crawl/parts', exist_ok=True)
for n, part in enumerate(parts, 1):
    name = f'{prefix}-{n:02d}'
    seqs = sorted({p['seq'] for p, _, _ in part})
    with open(f'{root}/crawl/parts/{name}.txt', 'w', encoding='utf-8', newline='\n') as out:
        last = None
        for p, i, para in part:
            if p['seq'] != last:
                out.write(f"\n==== passage {p['seq']} | {p.get('part') or ''} | {p.get('heading') or ''} | {p.get('date_in_text') or ''}\n\n")
                last = p['seq']
            out.write(f"[§ {p['seq']}.{i}] {para}\n\n")
    keys, hand = set(), []
    for t in ('stops', 'facts', 'quotes', 'entity_links'):
        for r in KB[t]:
            s = seq_of(r)
            if s in seqs or (t == 'stops' and r.get('passage_from') and r['passage_from'] <= seqs[-1] and (r.get('passage_to') or r['passage_from']) >= seqs[0]):
                hand.append({'table': t, **r})
                for k in ('entity_key', 'from_key', 'to_key', 'place_key'):
                    if r.get(k): keys.add(r[k])
                keys.update(r.get('entity_keys') or [])
    for r in KB['mentions']:
        if r.get('passage_seq') in seqs: keys.add(r['entity_key'])
    for k in sorted(keys):
        if k in ENT: hand.append({'table': 'entities', **ENT[k]})
    with open(f'{root}/crawl/parts/{name}.hand.jsonl', 'w', encoding='utf-8', newline='\n') as out:
        for r in hand: out.write(json.dumps(r, ensure_ascii=False) + '\n')
    first, last_ = part[0], part[-1]
    print(name, f'{first[0]["seq"]}.{first[1]}-{last_[0]["seq"]}.{last_[1]}', sum(len(x[2]) for x in part), 'chars,', len(hand), 'kb rows')
