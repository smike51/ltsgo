import sys, os, gzip
d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'iln-dl')
n = int(sys.argv[1])
for a in sys.argv[2:]:
    i, _, s = a.partition('@')
    t = ' '.join(gzip.open(os.path.join(d, i + '_hocr_searchtext.txt.gz')).read().decode('utf-8', 'replace').split())
    k = t.find(s); print('##', i, k); print(t[k:k + n]); print()
