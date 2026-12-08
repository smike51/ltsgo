# Assemble the public static site (history.ltsgo.ru) into deploy/history/site/:
#   /            landing (landing/)
#   /map/        the journey map app (proto/map/)
#   /<slug>/     one address per book: the map page with <base href="../map/">; app.js opens the journey
#                whose "slug" in map/data/index.json equals the last path segment (slugs: JOURNEYS in build_proto_data.py)
# Usage: python -I -X utf8 tools/build_site.py
import json, os, shutil, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'deploy', 'history', 'site')
shutil.rmtree(out, ignore_errors=True)  # a dev server or OneDrive may hold folders: leftovers are overwritten below
shutil.copytree(os.path.join(root, 'landing'), out, dirs_exist_ok=True)
shutil.copytree(os.path.join(root, 'proto', 'map'), os.path.join(out, 'map'), dirs_exist_ok=True)
page = open(os.path.join(root, 'proto', 'map', 'index.html'), encoding='utf-8').read()
mark = '<meta charset="utf-8">'
if mark not in page:
    sys.exit('proto/map/index.html: no charset meta to put <base> after')
page = page.replace(mark, mark + '\n<base href="../map/">', 1)
slugs = [x['slug'] for x in json.load(open(os.path.join(out, 'map', 'data', 'index.json'), encoding='utf-8')) if x.get('slug')]
for s in slugs:
    if os.path.exists(os.path.join(root, 'landing', s)):
        sys.exit(f'slug {s} clashes with a landing file')
    os.makedirs(os.path.join(out, s), exist_ok=True)
    open(os.path.join(out, s, 'index.html'), 'w', encoding='utf-8', newline='\n').write(page)
print('ok', out, 'books:', ', '.join(slugs))
