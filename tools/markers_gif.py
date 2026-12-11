"""GIF fallbacks of the animated markers: headless Edge draws every frame (tools/markers_shot.mjs) (SMIL paused at time t), this script
cuts the screenshot into frames and writes an animated GIF with a transparent background (no PIL needed).

py -3 -I -X utf8 tools/markers_gif.py   ->  proto/map/img/markers/gif/<name>.gif  (64 px, 16 frames)
"""
import os, re, struct, subprocess, sys, tempfile, zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'proto', 'map', 'img', 'markers')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
SIZE, N = 64, 16
CYCLE = {'frigate': 3.2, 'steamer': 2.6, 'carriage': 1.0, 'sledge': 1.0, 'rider': .92, 'walker': 1.0, 'train': 1.4}
MATTE = (239, 231, 207)  # half-transparent edge pixels are mixed onto the map paper colour


def page(names):
    cells = []
    for r, n in enumerate(names):
        src = open(os.path.join(ROOT, n + '.svg'), encoding='utf-8').read()
        src = re.sub(r'<title>.*?</title>', '', src)
        for i in range(N):
            t = CYCLE[n] * i / N
            cells.append(f'<div style="position:absolute;left:{i * SIZE}px;top:{r * SIZE}px;width:{SIZE}px;height:{SIZE}px;'
                         f'display:flex;align-items:flex-end;justify-content:center" data-t="{t}">{src}</div>')
    return ('<!DOCTYPE html><html><head><style>html,body{margin:0;background:transparent}'
            'svg{display:block;max-width:100%;max-height:100%;width:auto;height:auto;filter:drop-shadow(0 0 1.2px #fff)}</style></head><body>'
            + ''.join(cells) +
            '<script>for(const d of document.querySelectorAll("[data-t]")){const s=d.querySelector("svg");'
            's.pauseAnimations();s.setCurrentTime(+d.dataset.t);}</script></body></html>')


def read_png(path):
    data = open(path, 'rb').read()
    pos, idat, w = 8, b'', 0
    while pos < len(data):
        ln, typ = struct.unpack('>I4s', data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b'IHDR':
            w, h, depth, ctype = struct.unpack('>IIBB', chunk[:10])
            assert depth == 8 and ctype in (2, 6), (depth, ctype)
            bpp = 4 if ctype == 6 else 3
        elif typ == b'IDAT':
            idat += chunk
        pos += 12 + ln
    raw, stride = zlib.decompress(idat), w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    return w, h, bpp, rows


def lzw(indices, min_size=8):
    clear, eoi = 1 << min_size, (1 << min_size) + 1
    out, buf, nbits = bytearray(), 0, 0
    def emit(code, size):
        nonlocal buf, nbits
        buf |= code << nbits; nbits += size
        while nbits >= 8:
            out.append(buf & 255); buf >>= 8; nbits -= 8
    table, size, nxt = {}, min_size + 1, eoi + 1
    emit(clear, size)
    cur = indices[0]
    for k in indices[1:]:
        key = (cur, k)
        if key in table:
            cur = table[key]; continue
        emit(cur, size)
        if nxt < 4096:
            table[key] = nxt; nxt += 1
            if nxt > (1 << size) and size < 12: size += 1
        else:
            emit(clear, size); table, size, nxt = {}, min_size + 1, eoi + 1
        cur = k
    emit(cur, size); emit(eoi, size)
    if nbits: out.append(buf & 255)
    blocks = bytearray()
    for i in range(0, len(out), 255):
        blocks += bytes([len(out[i:i + 255])]) + out[i:i + 255]
    return bytes([min_size]) + bytes(blocks) + b'\x00'


def gif(frames, delay_cs, path):
    """frames: list of SIZE*SIZE (r,g,b) or None (transparent)."""
    q = lambda c: (c[0] & 0xF0 | 8, c[1] & 0xF0 | 8, c[2] & 0xF0 | 8)
    count = {}
    for fr in frames:
        for c in fr:
            if c: count[q(c)] = count.get(q(c), 0) + 1
    pal = [c for c, _ in sorted(count.items(), key=lambda kv: -kv[1])[:255]]
    idx, cache = {c: i + 1 for i, c in enumerate(pal)}, {}
    def near(c):
        k = q(c)
        if k in idx: return idx[k]
        if k not in cache:
            cache[k] = 1 + min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], k)))
        return cache[k]
    out = bytearray(b'GIF89a' + struct.pack('<HHBBB', SIZE, SIZE, 0xF7, 0, 0))
    table = [(0, 0, 0)] + pal + [(0, 0, 0)] * (255 - len(pal))
    out += bytes(v for c in table for v in c)
    out += b'\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00'
    for fr in frames:
        out += b'\x21\xF9\x04' + bytes([0b00001001]) + struct.pack('<H', delay_cs) + b'\x00\x00'
        out += b'\x2C' + struct.pack('<HHHHB', 0, 0, SIZE, SIZE, 0)
        out += lzw([near(c) if c else 0 for c in fr])
    out += b'\x3B'
    open(path, 'wb').write(out)


def main():
    names = sys.argv[1:] or list(CYCLE)
    tmp = tempfile.mkdtemp()
    html, png = os.path.join(tmp, 'frames.html'), os.path.join(tmp, 'frames.png')
    open(html, 'w', encoding='utf-8').write(page(names))
    shot = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'markers_shot.mjs')
    subprocess.run(['node', shot, html, png, str(N * SIZE), str(len(names) * SIZE), os.path.join(tmp, 'prof')],
                   check=True, timeout=120)
    w, h, bpp, rows = read_png(png)
    os.makedirs(os.path.join(ROOT, 'gif'), exist_ok=True)
    for r, n in enumerate(names):
        frames = []
        for i in range(N):
            fr = []
            for y in range(r * SIZE, (r + 1) * SIZE):
                line = rows[y]
                for x in range(i * SIZE, (i + 1) * SIZE):
                    p = line[x * bpp:x * bpp + bpp]
                    a = p[3] if bpp == 4 else 255
                    if a < 110: fr.append(None); continue
                    k = a / 255
                    fr.append(tuple(int(p[j] * k + MATTE[j] * (1 - k)) for j in range(3)))
            frames.append(fr)
        out = os.path.join(ROOT, 'gif', n + '.gif')
        gif(frames, max(2, round(CYCLE[n] * 100 / N)), out)
        print(n, os.path.getsize(out))


if __name__ == '__main__':
    main()
