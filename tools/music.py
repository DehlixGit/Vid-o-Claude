"""Original soundtrack synthesized from scratch: 100 BPM dark trap/pop beat,
plus whooshes on cuts, pops on caption reveals and booms on impacts.
Usage: python3 tools/music.py events.json out.wav [semitones] [groove|intense|phonk] [bpm]
The tempo comes from the timeline (events.json "bpm").
Scenes flagged `muffle` get a low-passed mix and a distant siren.
"""
import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(7)

ev = json.load(open(sys.argv[1]))
BPM = float(sys.argv[5]) if len(sys.argv) > 5 else ev.get("bpm", 100)
BEAT = 60 / BPM
STYLE = sys.argv[4] if len(sys.argv) > 4 else "groove"
KEY = int(sys.argv[3]) if len(sys.argv) > 3 else 0
TOTAL = ev["total"] + 1.0
N = int(TOTAL * SR)
L = np.zeros(N)
R = np.zeros(N)
DL = np.zeros(N)  # "duck" bus: sidechained to the kick (intense style)
DR = np.zeros(N)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def add(sig, t, gain=1.0, pan=0.0, duck=False):
    i = int(t * SR)
    if i < 0:
        sig, i = sig[-i:], 0
    if i >= N or len(sig) == 0:
        return
    s = sig[: max(0, N - i)]
    l, r = (DL, DR) if duck else (L, R)
    l[i : i + len(s)] += s * gain * (1 - max(0, pan))
    r[i : i + len(s)] += s * gain * (1 + min(0, pan))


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

# ---------- intense style ----------
def sawbass(m, dur):
    n = int(dur * SR)
    return np.tanh(2 * lp(saw(midi(m), n, .004), 900)) * env(n, .002, dur * .7) * .5


def stab(ms, dur=.2):
    n = int(dur * SR)
    x = sum(saw(midi(m), n, .012) for m in ms) / len(ms)
    return lp(x, 3500) * env(n, .003, .09) * .5


def crash():
    n = int(1.8 * SR)
    return hp(rng.standard_normal(n), 5000) * env(n, .001, .5) * .35


def snare():
    n = int(.2 * SR)
    t = np.arange(n) / SR
    return (bp(rng.standard_normal(n), 1500, 7000) * .9 + np.sin(2 * np.pi * 190 * t) * .5) * env(n, .001, .06)


def arrange_intense():
    # D minor, i - VI - VII - V (Dm Bb C A): driving and tense
    chords = [(50, [62, 65, 69]), (46, [58, 62, 65]), (48, [60, 64, 67]), (45, [61, 64, 69])]
    chords = [(r + KEY, [m + KEY for m in c]) for r, c in chords]
    s16 = BEAT / 4
    brk = [(e["t"], e["t"] + e["d"]) for e in ev["events"] if e["type"] == "breakdown"]
    in_brk = lambda t: any(a <= t < b - 1e-6 for a, b in brk)
    kicks = []
    nsteps = int(ev["total"] / s16)
    for k in range(nsteps):
        t = k * s16
        bar, st = divmod(k, 16)
        root, ch = chords[bar % 4]
        outro = t >= end_start
        if st == 0:
            add(pad(ch + [ch[0] + 12, ch[1] + 12], BAR + .3), t, .75 if not outro else 3.5, duck=True)
        arp = [ch[0] + 12, ch[2] + 12, ch[1] + 24, ch[2] + 12][k % 4]
        if outro or in_brk(t):
            if k % 2 == 0:
                add(lp(pluck(arp), 1200), t, .9, pan=.3 if k % 4 else -.3)
            continue
        add(pluck(arp), t, .55, pan=.3 if k % 4 else -.3, duck=True)
        if st % 4 != 0:
            add(sawbass(root - 12, s16 * .9), t, .8, duck=True)
        if st in (0, 3, 6, 10, 12):
            add(stab(ch + [ch[0] + 12]), t, .55, pan=-.15 if st % 2 else .15, duck=True)
        add(hat(), t, .42 if st % 2 else .22, pan=.25)
        if st % 4 == 2:
            add(hat(open_=True), t, .3, pan=-.2)
        if st % 4 == 0:
            add(kick(), t, 1.0)
            kicks.append(t)
        if st in (4, 12):
            add(clap(), t, .55)
            add(snare(), t, .35)
        if bar % 4 == 3 and st >= 12:
            add(snare(), t, .25 + (st - 12) * .1)
        if st == 0 and bar % 8 == 0:
            add(crash(), t, .8)
    for a, b in brk:  # build-up: riser + accelerating snare roll, then drop
        add(riser(b - a), a, 1.2)
        n = int((b - a) / s16)
        for j in range(n // 2, n):
            add(snare(), a + j * s16, .1 + .5 * (j - n // 2) / (n - n // 2))
        add(boom(), b, 1.0)
        add(crash(), b, 1.0)
    duck = np.ones(N)
    dl = int(.3 * SR)
    shape = 1 - .7 * np.exp(-np.arange(dl) / SR / .09)
    for tk in kicks:
        i = int(tk * SR)
        seg = duck[i:i + dl]
        duck[i:i + dl] = np.minimum(seg, shape[:len(seg)])
    L[:] += DL * duck
    R[:] += DR * duck
    add(boom(), 0.0, .8)
    add(crash(), 0.0, .7)

# ---------- phonk style (epic, light phonk) ----------
def cowbell(m, dur=.25):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    x = np.sign(np.sin(2 * np.pi * f * t)) + .8 * np.sign(np.sin(2 * np.pi * f * 1.48 * t))
    return bp(x, f * .8, min(f * 4, 16000)) * env(n, .001, .085) * .32


def b808(m, dur, glide=None):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.full(n, midi(m))
    if glide is not None:
        g = int(.07 * SR); f[:g] = midi(glide) * (midi(m) / midi(glide)) ** (np.arange(g) / g)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + .25 * np.sin(2 * ph)
    e = np.minimum(1, t / .004) * np.exp(-t / max(dur * .9, .05))
    return lp(np.tanh(2.6 * x * e), 1800) * .62


def choir(ms, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + .004 * np.sin(2 * np.pi * 5.2 * t)
    x = np.zeros(n)
    for m in ms:
        for d in (-.007, -.002, .003, .008):
            x += 2 * ((np.cumsum(np.full(n, midi(m) * (1 + d)) * vib) / SR) % 1) - 1
    x /= len(ms) * 4
    y = bp(x, 550, 1250) + .15 * bp(x, 2300, 3100) + .6 * lp(x, 450)
    a = np.minimum(1, t / .45) * np.minimum(1, np.maximum(0, dur - t) / .4)
    return y * a * .9


def orch_hit(ms):
    n = int(1.2 * SR); t = np.arange(n) / SR
    x = sum(saw(midi(m), n, .01) for m in ms) / len(ms)
    y = lp(x, 7000) * np.exp(-t / .07) + lp(x, 1100) * np.exp(-t / .45) * .8
    return np.tanh(1.6 * y) * .7


def dark_clap():
    n = int(.25 * SR); t = np.arange(n) / SR
    return (bp(rng.standard_normal(n), 500, 2000) * env(n, .001, .05) * 1.3
            + np.sin(2 * np.pi * 200 * t) * env(n, .001, .05) * .6)


def dark_snare():
    n = int(.25 * SR); t = np.arange(n) / SR
    return (lp(rng.standard_normal(n), 2200) * env(n, .001, .07) * .7
            + np.sin(2 * np.pi * np.cumsum(170 + 80 * np.exp(-t * 40)) / SR) * env(n, .001, .09))


def low_pop():
    n = int(.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(260 * np.exp(-t * 18) + 70) / SR) * env(n, .001, .04) * .5


def arrange_phonk():
    # D minor, epic: Dm Bb Gm A, cowbell line in D phrygian over it
    chords = [(50, [62, 65, 69]), (46, [58, 62, 65]), (43, [55, 58, 62]), (45, [57, 61, 64])]
    chords = [(r + KEY, [m + KEY for m in c]) for r, c in chords]
    bell = [{0: 0, 3: 3, 6: 1, 8: 0, 10: -5, 12: 0, 14: 3},
            {0: 5, 3: 3, 6: 1, 8: 0, 10: 1, 12: 3, 14: -2}]
    bass_pat = [(0, 0, 3, None), (3, 0, 2, None), (6, 12, 2, 0), (8, 0, 2, 12), (10, 0, 2, None), (11, 12, 2, 0), (14, 7, 2, 0)]
    s16 = BEAT / 4
    brk = [(e["t"], e["t"] + e["d"]) for e in ev["events"] if e["type"] == "breakdown"]
    in_brk = lambda t: any(a <= t < b - 1e-6 for a, b in brk)
    kicks = []
    for k in range(int(ev["total"] / s16)):
        t = k * s16
        bar, st = divmod(k, 16)
        root, ch = chords[bar % 4]
        outro, quiet = t >= end_start, in_brk(t)
        if st == 0:
            add(choir(ch + [ch[0] - 12], BAR + .35), t, .55 if not outro else 1.1, duck=True)
        note = bell[bar % 2].get(st)
        if note is not None:
            c = lp(cowbell(62 + KEY + note), 1600)
            add(lp(c, 1200) if (outro or quiet) else c, t, 1.25, pan=.15, duck=True)
        if outro or quiet:
            if outro and st == 0:
                add(b808(root - 24, BAR * .9), t, .6)
            continue
        for s0, off, ln, gl in bass_pat:
            if st == s0:
                add(b808(root - 24 + off, ln * s16, None if gl is None else root - 24 + gl), t, .85)
        if st in (0, 6, 10) or (st == 14 and bar % 2 == 0) or (st == 3 and bar % 2):
            add(kick(), t, 1.0); kicks.append(t)
        if st in (4, 12):
            add(dark_clap(), t, .7); add(dark_snare(), t, .6)
        if bar % 2 == 1 and st >= 13:  # snare fill
            add(dark_snare(), t, .25 + (st - 13) * .12)
    for a, b in brk:
        add(riser(b - a), a, 1.2)
        n = int((b - a) / s16)
        for j in range(n // 2, n):
            add(dark_snare(), a + j * s16, .1 + .6 * (j - n // 2) / (n - n // 2))
        add(boom(), b, 1.0)
        add(orch_hit([50 + KEY, 57 + KEY, 62 + KEY, 65 + KEY, 69 + KEY]), b, 1.0)
    for e in ev["events"]:
        if e["type"] == "impact":
            add(orch_hit([50 + KEY, 57 + KEY, 62 + KEY, 65 + KEY]), e["t"], .7)
    duck = np.ones(N)
    dl = int(.3 * SR)
    shape = 1 - .72 * np.exp(-np.arange(dl) / SR / .1)
    for tk in kicks:
        i = int(tk * SR)
        seg = duck[i:i + dl]
        duck[i:i + dl] = np.minimum(seg, shape[:len(seg)])
    L[:] += DL * duck
    R[:] += DR * duck
    add(boom(), 0.0, .8)
    add(orch_hit([50 + KEY, 57 + KEY, 62 + KEY, 65 + KEY, 69 + KEY]), 0.0, .9)


BAR = 4 * BEAT
scenes = ev["scenes"]
end_start = scenes[-1]["start"]
muf = [e for e in ev["events"] if e["type"] == "muffle"]
shelter = (muf[0]["t"], muf[-1]["t"] + muf[-1]["d"]) if muf else (-1, -1)
nbars = int(np.ceil(TOTAL / BAR))

if STYLE == "intense":
    arrange_intense()
elif STYLE == "phonk":
    arrange_phonk()
else:
    # A minor: Am - F - C - G (one bar each)
    CHORDS = [(r + KEY, [m + KEY for m in c]) for r, c in
              [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62])]]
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
if STYLE == "groove":
    add(riser(BAR), scenes[1]["start"] - BAR, .9)
add(riser(BAR), end_start - BAR, .7)
add(boom(), end_start, 1.0)

DARK = STYLE == "phonk"
for e in ev["events"]:
    if e["type"] == "cut" and e["i"] > 0:
        add(lp(whoosh(.45), 2500) if DARK else whoosh(.45), e["t"] - .45, .8 if DARK else .55)
    elif e["type"] == "pop":
        add(low_pop() if DARK else pop(), e["t"], .7)
    elif e["type"] == "pop2":
        add(low_pop() if DARK else pop(), e["t"], .9)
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
if STYLE == "phonk":
    mix[:, 0] = lp(mix[:, 0], 6000, 4); mix[:, 1] = lp(mix[:, 1], 6000, 4)
mix = np.tanh(mix * 1.2)
fade = int(1.2 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix[: int(ev["total"] * SR)]
mix /= np.max(np.abs(mix)) / .89
wavfile.write(sys.argv[2], SR, (mix * 32767).astype(np.int16))
print("wrote", sys.argv[2], f"{len(mix) / SR:.1f}s")
