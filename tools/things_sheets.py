"""Contact sheets of the 'things' candidates, to pick by eye: one sheet per theme, tiles labelled with the review id.

  py -3 -P -X utf8 tools/things_sheets.py <out folder> [theme ...]     (-P: Pillow in the user site)

Thumbnails: Commons through Special:FilePath?width=240 (pause 1.5 s), museums from their own image link.
"""
import io, os, sys, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from things_review import SETS

UA = {"User-Agent": "ltsgo-kb/0.1 (literary travel guide)"}
W, H, COLS = 240, 200, 6


def thumb(r):
    p = r.get("page") or ""
    if "commons.wikimedia.org/wiki/File:" in p:
        u = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(urllib.parse.unquote(p.split("File:", 1)[1])) + "?width=240"
        time.sleep(1.5)
    else:
        u = r.get("file_url")
    for _ in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
            im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((W, H - 18)); return im
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(45)
            else: return None
        except Exception:
            return None


out = sys.argv[1]
os.makedirs(out, exist_ok=True)
themes = sys.argv[2:]
for theme in themes:
    tiles = [(pre + str(n), r) for pre, L in SETS.items() for n, r in enumerate(L, 1) if r["theme"] == theme]
    for part in range(0, len(tiles), 36):
        chunk = tiles[part:part + 36]
        rows = -(-len(chunk) // COLS)
        sheet = Image.new("RGB", (W * COLS, H * rows), "white")
        d = ImageDraw.Draw(sheet)
        for k, (rid, r) in enumerate(chunk):
            x, y = (k % COLS) * W, (k // COLS) * H
            im = thumb(r)
            if im: sheet.paste(im, (x + (W - im.width) // 2, y + 18))
            d.text((x + 4, y + 2), rid, fill="red")
        name = f"{out}/{theme}-{part // 36 + 1}.jpg"
        sheet.save(name, quality=80)
        print(name, len(chunk), flush=True)
