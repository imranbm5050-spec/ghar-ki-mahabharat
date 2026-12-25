"""Synthesised sound effects + comedic music bed (numpy only)."""
import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def T(d):
    return np.arange(int(SR * d)) / SR


def lowpass_sweep(noise, a0, a1):
    a = np.linspace(a0, a1, len(noise))
    y = np.zeros_like(noise)
    p = 0.0
    for i in range(len(noise)):
        p = a[i] * p + (1 - a[i]) * noise[i]
        y[i] = p
    return y


def whoosh():
    x = T(0.5)
    y = lowpass_sweep(rng.standard_normal(len(x)), 0.97, 0.45)
    y *= np.sin(np.pi * x / 0.5) ** 2
    return y / (np.abs(y).max() + 1e-9) * 0.9


def ding():
    x = T(1.0)
    y = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-k * x) for f, a, k in ((1568, 1, 5), (3136, 0.5, 7), (4704, 0.25, 11)))
    return y / np.abs(y).max() * 0.8


def boing():
    x = T(0.55)
    f = 180 + 260 * np.exp(-5 * x) + 40 * np.sin(2 * np.pi * 14 * x)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-4.5 * x) * 0.8


def thud():
    x = T(0.35)
    y = np.sin(2 * np.pi * (55 + 50 * np.exp(-28 * x)) * x) * np.exp(-12 * x)
    y += lowpass_sweep(rng.standard_normal(len(x)), 0.8, 0.8) * np.exp(-55 * x) * 0.5
    return y / np.abs(y).max() * 0.95


def gulp():
    x = T(0.45)
    y = np.zeros_like(x)
    for st, f0, f1 in ((0.0, 320, 140), (0.2, 260, 110)):
        m = (x >= st) & (x < st + 0.14)
        lx = x[m] - st
        ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / SR
        y[m] += np.sin(ph) * np.sin(np.pi * lx / 0.14)
    return y * 0.8


def whack():
    x = T(0.3)
    y = lowpass_sweep(rng.standard_normal(len(x)), 0.55, 0.55) * np.exp(-45 * x)
    y += np.sin(2 * np.pi * 170 * x) * np.exp(-22 * x) * 0.9
    y[:30] += 0.6
    return y / np.abs(y).max() * 0.95


def scratch():
    x = T(0.45)
    saw = ((x * 900 * (1 + 0.6 * np.sin(2 * np.pi * 7 * x))) % 1) * 2 - 1
    y = saw * (np.sin(np.pi * x / 0.45) ** 0.6) * 0.5 + rng.standard_normal(len(x)) * 0.08
    return y


def tada():
    x = T(1.1)
    y = np.zeros_like(x)
    for i, f in enumerate((523, 659, 784, 1046)):
        s = int(i * 0.11 * SR)
        xx = x[: len(x) - s]
        y[s:] += (np.sin(2 * np.pi * f * xx) + 0.4 * np.sin(4 * np.pi * f * xx)) * np.exp(-3 * xx)
    return y / np.abs(y).max() * 0.8


SFX = dict(whoosh=whoosh, ding=ding, boing=boing, thud=thud, gulp=gulp, whack=whack, scratch=scratch, tada=tada)
_cache = {}


def get(name):
    if name not in _cache:
        _cache[name] = SFX[name]()
    return _cache[name]


def pluck(f, d=0.28):
    x = T(d)
    y = (np.sin(2 * np.pi * f * x) + 0.45 * np.sin(4 * np.pi * f * x) + 0.2 * np.sin(6 * np.pi * f * x)) * np.exp(-11 * x)
    return y * 0.5


def music(total, bpm=118):
    n = int(total * SR)
    out = np.zeros(n)
    step = 60.0 / bpm / 2  # eighth note
    notes = [261.6, 293.7, 329.6, 392.0, 440.0, 523.3]
    bass = [65.4, 65.4, 49.0, 49.0, 55.0, 55.0, 43.65, 43.65]
    mel = [0, 2, 4, 2, 3, 1, 4, 5, 4, 2, 3, 1, 0, 2, 1, 3]
    i = 0
    t = 0.0
    while t < total:
        s = int(t * SR)
        p = pluck(notes[mel[i % 16]])
        e = min(n, s + len(p))
        out[s:e] += p[: e - s] * 0.55
        if i % 2 == 0:
            xb = T(0.45)
            b = (np.sin(2 * np.pi * bass[(i // 2) % 8] * xb) + 0.3 * np.sin(4 * np.pi * bass[(i // 2) % 8] * xb)) * np.exp(-4 * xb)
            e = min(n, s + len(b))
            out[s:e] += b[: e - s] * 0.6
        if i % 2 == 0:  # kick on quarter notes
            k = np.sin(2 * np.pi * (50 + 80 * np.exp(-40 * T(0.2))) * T(0.2)) * np.exp(-18 * T(0.2))
            e = min(n, s + len(k))
            out[s:e] += k[: e - s] * 0.5
        if i % 4 == 2:  # off-beat tick
            tk = rng.standard_normal(int(0.04 * SR)) * np.exp(-90 * T(0.04)) * 0.25
            e = min(n, s + len(tk))
            out[s:e] += tk[: e - s]
        i += 1
        t += step
    return out / np.abs(out).max()


def music_soft(total, bpm=92):
    """Light, warm background: pad chords + soft marimba arpeggio + gentle shaker. No kick."""
    n = int(total * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]  # C Am F G
    bar = beat * 4
    t = 0.0
    ci = 0
    while t < total:
        ch = chords[ci % 4]
        d = bar + 0.6
        x = T(d)
        env = np.minimum(x / 0.5, 1) * np.exp(-0.35 * x)
        pad = sum(np.sin(2 * np.pi * f * x) + 0.25 * np.sin(2 * np.pi * f * 2 * x) for f in ch) / 3 * env * 0.35
        s = int(t * SR); e = min(n, s + len(pad))
        out[s:e] += pad[: e - s]
        # soft bass note on bar start
        bx = T(bar)
        bn = np.sin(2 * np.pi * (ch[0] / 2) * bx) * np.exp(-1.6 * bx) * 0.35
        e = min(n, s + len(bn)); out[s:e] += bn[: e - s]
        # marimba arpeggio, eighth notes
        arp = [ch[0], ch[1], ch[2], ch[1] * 2, ch[2], ch[1], ch[0] * 2, ch[1]]
        for k in range(8):
            ts = t + k * beat / 2
            if ts >= total:
                break
            mx = T(0.42)
            m = (np.sin(2 * np.pi * arp[k] * 2 * mx) + 0.35 * np.sin(2 * np.pi * arp[k] * 6 * mx) * np.exp(-30 * mx)) * np.exp(-9 * mx) * 0.22
            s2 = int(ts * SR); e = min(n, s2 + len(m)); out[s2:e] += m[: e - s2]
        # shaker on off-beats
        for k in range(4):
            ts = t + k * beat + beat / 2
            if ts >= total:
                break
            sh = rng.standard_normal(int(0.06 * SR)) * np.exp(-60 * T(0.06)) * 0.05
            s3 = int(ts * SR); e = min(n, s3 + len(sh)); out[s3:e] += sh[: e - s3]
        t += bar
        ci += 1
    # gentle lowpass for warmth
    k = np.ones(6) / 6
    out = np.convolve(out, k, mode='same')
    return out / np.abs(out).max()
