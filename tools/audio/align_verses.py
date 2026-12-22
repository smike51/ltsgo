"""Where each verse starts in a recording of the poem: the sounds of the voice are laid along the letters of the Greek text
(a small hidden-Markov aligner trained on the recording itself, no speech model, no download).

  py -3 -P -X utf8 tools/audio/align_verses.py <book id> <feature dir> <model.npz> <poem book> [...]

Out: texts/<book id>/audio/times/<n>.json {"starts": [seconds of every verse], "end": s, "check": {...}}
The first run without a model file trains it on the first poem book named (from rough guesses: silence is quiet, "s" is a high hiss,
vowels are loud), later books refine it for themselves.
"""
import json, os, subprocess, sys, tempfile, unicodedata
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PH = "sil gar a e i o u p t k f th x v dh gh s z m n l r".split()
ID = {p: i for i, p in enumerate(PH)}
ONE = {"α": "a", "ε": "e", "η": "i", "ι": "i", "ο": "o", "υ": "i", "ω": "o", "β": "v", "γ": "gh", "δ": "dh", "ζ": "z", "θ": "th",
       "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "k s", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "φ": "f", "χ": "x", "ψ": "p s"}
TWO = {"αι": "e", "ει": "i", "οι": "i", "υι": "i", "ου": "u", "αυ": "a v", "ευ": "e v", "ηυ": "i v", "γγ": "n k", "γκ": "n k",
       "λλ": "l", "σσ": "s", "ττ": "t", "ππ": "p", "μμ": "m", "νν": "n", "ρρ": "r", "κκ": "k"}


def phones(word):
    out, w, i = [], [], 0
    for c in unicodedata.normalize("NFD", word.lower()):
        if c == "\u0308" and w:
            w[-1] = (w[-1][0], True)
        elif c in ONE:
            w.append((c, False))
    while i < len(w):
        pair = w[i][0] + (w[i + 1][0] if i + 1 < len(w) else "")
        if len(pair) == 2 and pair in TWO and not w[i + 1][1]:
            out += TWO[pair].split(); i += 2
        else:
            out += ONE[w[i][0]].split(); i += 1
    return out


def states(verses):
    """phone id of every state; which states may be skipped (pauses); the first state of every verse"""
    ph, sil, first = [ID["gar"], ID["sil"]], [False, True], []
    for v in verses:
        first.append(len(ph))
        for w in v.split():
            p = phones(w)
            if p:
                ph += [ID[x] for x in p]; sil += [False] * len(p)
                ph.append(ID["sil"]); sil.append(True)
    ph.append(ID["gar"]); sil.append(False)
    return np.array(ph), np.array(sil), np.array(first)


def load(path):
    X = np.load(path)
    X = X[:len(X) // 2 * 2].reshape(-1, 2, X.shape[1]).mean(1)  # 50 frames a second
    lo, hi = np.percentile(X[:, 0], 5), np.percentile(X[:, 0], 90)
    X[:, 0] = np.clip(X[:, 0], lo - .3 * (hi - lo), None)
    X = (X - X.mean(0)) / X.std(0)
    d = np.zeros_like(X); d[1:-1] = (X[2:] - X[:-2]) / 2
    return np.hstack([X, d]).astype(np.float32)


def rough(D):
    M, V = np.zeros((len(PH), D)), np.ones((len(PH), D)) * 1.0
    for p in PH:
        k = ID[p]
        if p == "sil": M[k, 0], V[k, 0] = -1.9, .15
        elif p in "aeiou": M[k, 0], M[k, 1], V[k, 0] = .7, .5, .3
        elif p in ("s", "z"): M[k, 0], M[k, 1], V[k, 1] = 0, -1.6, .4
        elif p in ("m", "n", "l", "r"): M[k, 0], M[k, 1] = .2, .7
        elif p in ("p", "t", "k"): M[k, 0] = -.9
        elif p != "gar": M[k, 0], M[k, 1] = -.2, -.3
    return M, V


def loglik(X, M, V):
    return np.stack([-.5 * (((X - M[k]) ** 2 / V[k]).sum(1) + np.log(V[k]).sum()) for k in range(len(PH))], 1).astype(np.float32)


def viterbi(E, ph, skip, center, half):
    with tempfile.TemporaryDirectory() as d:  # the loop itself runs in node: 50 times faster than numpy here
        E.astype(np.float32).tofile(d + "/E.f32"); ph.astype(np.uint8).tofile(d + "/ph.u8"); skip.astype(np.uint8).tofile(d + "/skip.u8")
        center.astype(np.float32).tofile(d + "/center.f32"); open(d + "/half.txt", "w").write(str(half))
        subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "viterbi.mjs"), d], check=True)
        return np.fromfile(d + "/path.i32", np.int32), float(open(d + "/total.txt").read())


def fit(X, lab, M, V, g):
    M, V = M.copy(), V.copy()
    for k in range(len(PH)):
        m = lab == k
        if PH[k] != "gar" and m.sum() > 40:
            M[k] = X[m].mean(0); V[k] = np.maximum(X[m].var(0), .05)
    M[ID["gar"]], V[ID["gar"]] = g
    return M, V


def align(X, verses, M, V, passes, half=1400):
    ph, sk, first = states(verses)
    g = (X.mean(0), X.var(0) + .05)
    M[ID["gar"]], V[ID["gar"]] = g
    # start guess: the text lies evenly over the spoken frames
    talk = np.cumsum(X[:, 0] > -1.2); center = talk / talk[-1] * len(ph)
    for n in range(passes):
        E = loglik(X, M, V)
        path, tot = viterbi(E, ph, sk, center, half)
        lab = ph[path]
        M, V = fit(X, lab, M, V, g)
        center = path.astype(float)
        print(f"   pass {n + 1}: {tot / len(X):.3f} a frame", flush=True)
        if n >= 1: half = 500
    return path, first, M, V, tot / len(X), E, ph


def main():
    book, fd, mp, books = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    od = os.path.join(ROOT, "texts", book, "audio", "times"); os.makedirs(od, exist_ok=True)
    P = {json.loads(l)["seq"]: json.loads(l)["body"].split("\n\n") for l in open(os.path.join(ROOT, "texts", book, "passages.jsonl"), encoding="utf-8")}
    for b in books:
        X = load(os.path.join(fd, b + ".npy"))
        if os.path.exists(mp):
            z = np.load(mp); M, V, passes = z["M"], z["V"], 3
        else:
            M, V = rough(X.shape[1]); passes = 7
        path, first, M, V, tot, E, ph = align(X, P[int(b)], M, V, passes)
        if not os.path.exists(mp):
            np.savez(mp, M=M, V=V)
        t = np.searchsorted(path, first)                       # first frame of every verse
        quiet = X[:, 0] < -1.2
        q = np.array([quiet[max(0, i - 12):i + 5].sum() for i in t])  # is there a pause where the verse begins?
        rnd = np.random.default_rng(1).integers(100, len(X) - 100, 4000)
        base = np.mean([quiet[max(0, i - 12):i + 5].sum() >= 6 for i in rnd])
        end = np.searchsorted(path, len(ph) - 1)
        chk = {"verses": len(first), "pause_at_start": round(float((q >= 6).mean()), 3), "pause_at_random": round(float(base), 3),
               "first": round(t[0] / 50, 1), "seconds_per_verse": round(float((end - t[0]) / 50 / len(first)), 2),
               "longest": round(float(np.diff(np.append(t, end)).max() / 50), 1), "shortest": round(float(np.diff(np.append(t, end)).min() / 50), 1)}
        json.dump({"starts": [round(float(x) / 50, 2) for x in t], "end": round(float(end) / 50, 2), "check": chk},
                  open(os.path.join(od, b + ".json"), "w", encoding="utf-8", newline="\n"))
        print(b, chk, flush=True)


if __name__ == "__main__":
    main()
