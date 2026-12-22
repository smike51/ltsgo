"""Sound of a public-domain reading -> speech features for the aligner (MFCC, 100 frames a second). The audio is read as a stream, not kept.

  py -3 -P -X utf8 tools/audio/voice_features.py <recordings.json> <feature dir> [book ...]

recordings.json: {"by", "licence", "books": {"9": {"id": archive.org item, "file": mp3 name, "page"}}}
"""
import json, os, subprocess, sys
import numpy as np

SR, HOP, WIN, NF = 16000, 160, 400, 512


def mel():
    m = lambda f: 2595 * np.log10(1 + f / 700)
    pts = 700 * (10 ** (np.linspace(m(80), m(7600), 28) / 2595) - 1)
    b = np.floor((NF + 1) * pts / SR).astype(int)
    F = np.zeros((26, NF // 2 + 1))
    for i in range(26):
        F[i, b[i]:b[i + 1] + 1] = np.linspace(0, 1, b[i + 1] - b[i] + 1)
        F[i, b[i + 1]:b[i + 2] + 1] = np.linspace(1, 0, b[i + 2] - b[i + 1] + 1)
    return F.T


FB = mel()
DCT = np.cos(np.pi * np.outer(np.arange(26) + .5, np.arange(13)) / 26)
HAM = np.hamming(WIN)


def feats(x):
    n = (len(x) - WIN) // HOP + 1
    idx = np.arange(WIN)[None] + HOP * np.arange(n)[:, None]
    p = np.abs(np.fft.rfft(x[idx] * HAM, NF)) ** 2
    return (np.log(p @ FB + 1e-7) @ DCT).astype(np.float32), n


def main():
    rec, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
    for b in sys.argv[3:] or rec["books"]:
        f = os.path.join(out, f"{b}.npy")
        if os.path.exists(f):
            continue
        r = rec["books"][b]
        url = f"https://archive.org/download/{r['id']}/{r['file']}"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-reconnect", "1", "-reconnect_streamed", "1", "-i", url, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             stdout=subprocess.PIPE)
        buf, acc = np.zeros(0, np.float32), []
        while True:
            d = p.stdout.read(SR * 2 * 60)
            if not d:
                break
            buf = np.concatenate([buf, np.frombuffer(d[:len(d) // 2 * 2], np.int16).astype(np.float32) / 32768])
            if len(buf) < SR:
                continue
            m, n = feats(buf); acc.append(m); buf = buf[n * HOP:]
        if p.wait() or not acc:
            print(b, "stream failed"); continue
        X = np.concatenate(acc); np.save(f, X)
        print(b, r["id"], round(len(X) / 100), "s", flush=True)


main()
