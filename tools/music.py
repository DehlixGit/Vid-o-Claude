"""Original soundtrack synthesized from scratch: 100 BPM dark trap/pop beat,
plus whooshes on cuts, pops on caption reveals and booms on impacts.
Usage: python3 tools/music.py events.json out.wav [semitones]
Scenes flagged `muffle` get a low-passed mix and a distant siren.
"""
import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 100
BEAT = 60 / BPM
rng = np.random.default_rng(7)

ev = json.load(open(sys.argv[1]))
KEY = int(sys.argv[3]) if len(sys.argv) > 3 else 0
TOTAL = ev["total"] + 1.0
N = int(TOTAL * SR)
L = np.zeros(N)
R = np.zeros(N)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i + len(sig) <= 0:
        return
    s = sig[: max(0, N - i)]
    L[i : i + len(s)] += s * gain * (1 - max(0, pan))
    R[i : i + len(s)] += s * gain * (1 + min(0, pan))


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


# ---------- instruments ----------
def kick():
    n = int(.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(2.2 * np.sin(ph) * np.exp(-t * 7)) * .9


def clap():
    n = int(.3 * SR)
    x = bp(rng.standard_normal(n), 900, 4000) * env(n, .001, .07)
    return x * 1.6


def hat(open_=False):
    n = int((.25 if open_ else .06) * SR)
    return hp(rng.standard_normal(n), 7000) * env(n, .0005, .09 if open_ else .018) * .5


def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune, 0, detune):
        out += 2 * ((t * f * (1 + d)) % 1) - 1
    return out / 3


def bass(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * midi(m) * t) + .35 * np.sin(4 * np.pi * midi(m) * t)
    return np.tanh(1.8 * x) * env(n, .005, dur * .9) * .55


def pluck(m, dur=.35):
    n = int(dur * SR)
    return lp(saw(midi(m), n, .004), 2500) * env(n, .002, .12) * .22


def pad(ms, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(saw(midi(m), n, .006) for m in ms) / len(ms)
    a = np.minimum(1, t / .6) * np.minimum(1, (dur - t) / .5)
    return lp(x, 1400) * a * .28


def whoosh(dur=.5):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    sweep = np.linspace(400, 5000, n)
    out = np.zeros(n)
    for k in range(0, n, 2048):
        out[k:k + 2048] = bp(x[k:k + 2048], sweep[k] * .7, min(sweep[k] * 1.6, 18000))
    return out * (t / dur) ** 2 * .7


def pop():
    n = int(.08 * SR); t = np.arange(n) / SR
    f = 1400 * np.exp(-t * 25) + 500
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .001, .02) * .35


def boom():
    n = int(1.4 * SR); t = np.arange(n) / SR
    f = 30 + 90 * np.exp(-t * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    x += lp(rng.standard_normal(n), 300) * np.exp(-t * 4) * .6
    return np.tanh(1.5 * x) * .9


def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 2000) * (t / dur) ** 3 * .25
    return x + np.sin(2 * np.pi * np.cumsum(np.linspace(200, 900, n)) / SR) * (t / dur) ** 2 * .08


def siren(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 600 + 250 * np.sin(2 * np.pi * t / 2.4)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return x * np.minimum(1, t / .5) * np.minimum(1, (dur - t) / .5) * .06


# ---------- arrangement ----------
# A minor: Am - F - C - G (one bar each)
CHORDS = [(r + KEY, [m + KEY for m in c]) for r, c in
          [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62])]]
BAR = 4 * BEAT
scenes = ev["scenes"]
end_start = scenes[-1]["start"]
muf = [e for e in ev["events"] if e["type"] == "muffle"]
shelter = (muf[0]["t"], muf[-1]["t"] + muf[-1]["d"]) if muf else (-1, -1)
nbars = int(np.ceil(TOTAL / BAR))

for b in range(nbars):
    t0 = b * BAR
    if t0 >= ev["total"]:
        break
    root, chord = CHORDS[b % 4]
    outro = t0 >= end_start
    in_shelter = shelter[0] <= t0 < shelter[1]
    add(pad(chord + [chord[0] + 12], BAR + .4), t0, .9 if not outro else 2.4)
    if outro:
        continue
    for s in range(8):  # eighth notes
        t = t0 + s * BEAT / 2
        if t >= end_start:
            break
        add(bass(root - 12, BEAT / 2 * .95), t, .9 if s % 2 == 0 else .55)
        arp = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 24][s % 4]
        add(pluck(arp), t, .8, pan=.35 if s % 2 else -.35)
        add(hat(open_=(s % 4 == 3)), t, .55 if s % 2 else .35, pan=.2)
    intro = b < 1
    for q in range(4):
        t = t0 + q * BEAT
        if t >= end_start:
            break
        if not intro or q in (0, 2):
            add(kick(), t, .95)
        if q in (1, 3) and not intro:
            add(clap(), t, .5, pan=-.05)
    if b % 4 == 3:  # little kick fill
        add(kick(), t0 + 3.5 * BEAT, .6)

if muf:
    add(siren(shelter[1] - shelter[0]), shelter[0], 1.0)
add(riser(BAR), scenes[1]["start"] - BAR, .9)
add(riser(BAR), end_start - BAR, .7)
add(boom(), end_start, 1.0)

for e in ev["events"]:
    if e["type"] == "cut" and e["i"] > 0:
        add(whoosh(.45), e["t"] - .45, .55)
    elif e["type"] == "pop":
        add(pop(), e["t"], .7)
    elif e["type"] == "pop2":
        add(pop(), e["t"], .9)
        add(kick(), e["t"], .35)
    elif e["type"] == "impact":
        add(boom(), e["t"], .9)

# ---------- master ----------
mix = np.stack([L, R], 1)
mix[:, 0] = hp(mix[:, 0], 30); mix[:, 1] = hp(mix[:, 1], 30)
# muffle the bomb-shelter section (we hear the beat "through the walls")
a, b_ = int(shelter[0] * SR), int(shelter[1] * SR)
for ch in ((0, 1) if muf else ()):
    seg = mix[a:b_, ch]
    muff = lp(seg, 700)
    x = np.linspace(0, 1, len(seg))
    w = np.clip(np.minimum(x / .05, (1 - x) / .05), 0, 1)
    mix[a:b_, ch] = muff * w + seg * (1 - w)
mix = np.tanh(mix * 1.2)
fade = int(1.2 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix[: int(ev["total"] * SR)]
mix /= np.max(np.abs(mix)) / .89
wavfile.write(sys.argv[2], SR, (mix * 32767).astype(np.int16))
print("wrote", sys.argv[2], f"{len(mix) / SR:.1f}s")
