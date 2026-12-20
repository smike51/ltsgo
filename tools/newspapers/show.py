import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import np_lib
n = int(sys.argv[1])
for u in sys.argv[2:]:
    a, _, s = u.partition('@')
    t = np_lib.delpher_text(a + ':ocr'); i = t.find(s) if s else 0
    print('##', a, len(t)); print(t[max(0, i):max(0, i) + n]); print()
