"""Gutenberg plain text -> texts/<key>/text.txt + passages.jsonl (one passage per chapter).
Usage: python tools/split_gutenberg.py <key> <raw file> <heading regex> [part regex]
Strips the Gutenberg header/licence; paragraphs are re-joined into single lines."""
import json, re, sys, pathlib

key, raw, head_re = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
part_re = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
s = open(raw, encoding='utf-8', errors='replace').read().replace('\r\n', '\n')
a = re.search(r'\*\*\* ?START OF[^\n]*\*\*\*\n', s); b = re.search(r'\n\*\*\* ?END OF', s)
s = s[a.end():b.start()] if a and b else s
s = re.split(r'\nEnd of the Project Gutenberg', s)[0]
paras = [re.sub(r'\s*\n\s*', ' ', p).strip() for p in re.split(r'\n\s*\n', s)]
paras = [p for p in paras if p]
out = pathlib.Path('texts') / key; out.mkdir(parents=True, exist_ok=True)
(out / 'text.txt').write_text('\n\n'.join(paras) + '\n', encoding='utf-8')
cur, part, rows = None, None, []
for p in paras:
    if part_re and part_re.fullmatch(p): part = p.title(); continue
    if head_re.fullmatch(p):
        cur = {'seq': len(rows) + 1, 'part': part, 'heading': p, 'date_in_text': None, 'paras': []}; rows.append(cur); continue
    if cur: cur['paras'].append(p)
rows = [r for r in rows if r['paras']]  # a table of contents matches the heading pattern but has no body
for i, r in enumerate(rows, 1): r['seq'] = i
with open(out / 'passages.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        body = '\n\n'.join(r.pop('paras')); r['chars'] = len(body); r['body'] = body
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(paras), 'paragraphs,', len(rows), 'passages')
