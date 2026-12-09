"""vostlit.info page(s) -> plain text of the document.

    py -3 -I -X utf8 tools/vostlit_to_text.py <dir with raw/*.htm> [--dump]

Reads raw/*.htm (cp1251) in name order, keeps the document body: paragraphs between the page
header and the publisher's footer ("Текст воспроизведен по изданию"), drops scripts, menus and
the site's own comments. Page marks like [231] are kept (they point to the printed page).
Writes text.txt (UTF-8, blank line between paragraphs). --dump writes dump.txt with every
block and its tag, to see where the body starts.
"""
import html, os, re, sys

BLOCK = re.compile(r'<(p|h[1-6]|blockquote|div|td|li)\b[^>]*>(.*?)(?=<(?:p|h[1-6]|blockquote|div|td|li|/td|/div|table|/table|hr)\b)',
                   re.S | re.I)


def clean(s):
    s = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<!--.*?-->', ' ', s, flags=re.S)
    return s


def text_of(frag):
    frag = re.sub(r'<sup>\s*<a[^>]*>(.*?)</a>\s*</sup>', r'[\1]', frag, flags=re.S | re.I)   # footnote marks
    frag = ' '.join(frag.split())                      # source line breaks are not paragraph breaks
    frag = re.sub(r'\s*<br\s*/?>\s*', '\n', frag, flags=re.I)
    frag = re.sub(r'<[^>]+>', '', frag)
    frag = html.unescape(frag).replace('\xa0', ' ')
    return '\n'.join(' '.join(x.split()) for x in frag.split('\n') if x.strip()).strip()


def blocks(path):
    raw = open(path, 'rb').read().decode('cp1251', 'replace')
    raw = clean(raw) + '<p>'
    for m in BLOCK.finditer(raw):
        t = text_of(m.group(2))
        if t:
            yield m.group(1).lower(), t


def main():
    d = sys.argv[1]
    dump = '--dump' in sys.argv
    out, log = [], []
    for name in sorted(os.listdir(os.path.join(d, 'raw'))):
        if not name.lower().endswith(('.htm', '.html', '.phtml')):
            continue
        body, on = [], False
        for tag, t in blocks(os.path.join(d, 'raw', name)):
            log.append(f'{name} <{tag}> {t[:160]}')
            if re.match(r'^(Текст воспроизведен по изданию|Текст приводится по изданию)', t):
                break
            if on and out and len(body) < 6 and t in out[0][1][:6]:
                continue                                     # the title repeated on a continuation page
            if on:
                body.append(t)
            elif tag.startswith('h') or re.match(r'^[А-ЯЁ«» .,\-]{12,}$', t):
                on = True; body.append(t)
        if not on:                                           # a title in mixed case: the page body starts at once
            body = []
            for tag, t in blocks(os.path.join(d, 'raw', name)):
                if re.match(r'^(Текст воспроизведен по изданию|Текст приводится по изданию)', t):
                    break
                body.append(t)
        out.append((name, body))
    if dump:
        open(os.path.join(d, 'dump.txt'), 'w', encoding='utf-8').write('\n'.join(log))
    txt = '\n\n'.join('\n\n'.join(b) for _, b in out)
    open(os.path.join(d, 'text.txt'), 'w', encoding='utf-8').write(txt + '\n')
    print(d, 'chars', len(txt), 'paragraphs', sum(len(b) for _, b in out))


main()
