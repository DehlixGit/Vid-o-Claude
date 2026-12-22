"""10 math functions that ARE the sound.

Each function y(x) is evaluated at audio rate and played as-is (x runs from -8
to 8 over 6.4 s, i.e. 1 unit of x = 1 beat at 150 BPM). The very same samples
are reduced to a per-pixel min/max outline that the canvas animation draws,
so what you see is exactly what you hear.

Usage: python3 functions.py <out_dir>   -> out_dir/audio.wav, out_dir/data.json
"""
import json
import os
import re
import sys

import numpy as np
from scipy.io import wavfile

SR = 44100
BEAT = 0.4                      # seconds per x unit (150 BPM)
X0, X1 = -8.0, 8.0
DUR = (X1 - X0) * BEAT          # 6.4 s per function
COLS = 960                      # horizontal resolution of the drawn curve

NS = {
    "mod": np.mod, "exp": np.exp, "sin": np.sin, "cos": np.cos, "tanh": np.tanh,
    "asin": np.arcsin, "floor": np.floor, "abs": np.abs, "sqrt": np.sqrt,
    "pi": np.pi, "piecewise": lambda c, a, b: np.where(c, a, b),
}

def table(var, vals):
    """Nested piecewise picking vals[var] (var takes the integer values 0..len-1)."""
    out = str(vals[-1])
    for i in range(len(vals) - 2, -1, -1):
        out = f"piecewise({var} < {i + 1}, {vals[i]}, {out})"
    return out


# Phonk kit. Hits for kick and 808: beats 0, 0.75 and 2.5 of each bar ("Memphis" bounce).
TAU = "tau = piecewise(b < 0.75, b, piecewise(b < 2.5, b - 0.75, b - 2.5))"
# Cowbell line in D phrygian (semitones from D4), one value per eighth note
BELL = [0, 0, 3, 1, 0, -2, 1, 3]
BELL16 = [0, 3, 0, 1, 0, -2, 0, 1]

# Each entry: (sound name, [assignments..., "y = ..."]). Formulas are shown on screen verbatim.
FUNCS = [
    ("cowbell", [
        "n = floor(2*mod(x, 4))",
        f"s = {table('n', BELL)}",
        "w = 738*2**(s/12)",
        "y = 2.4*tanh(3*sin(w*x) + 2*sin(1.48*w*x))*exp(-9*mod(x, 0.5))",
    ]),
    ("kick", [
        "b = mod(x, 4)",
        TAU,
        "y = 3*tanh(2.5*sin(110*tau + 45*(1 - exp(-20*tau))))*exp(-3*tau)",
    ]),
    ("snare", [
        "u = mod(x + 1, 2)",
        "y = 2.2*exp(-10*u)*sin(470*u + 30*(1 - exp(-30*u))) + 1.2*exp(-16*u)*sin(2500*u)*sin(3100*u)",
    ]),
    ("808", [
        "k = floor(mod(x, 16)/4)",
        "w = piecewise(k < 2, 184.5, piecewise(k < 3, 195.5, 164.4))",
        "b = mod(x, 4)",
        TAU,
        "y = 3*tanh(4*sin(w*tau + w*(1 - exp(-12*tau))/12))*exp(-0.7*tau)",
    ]),
    ("nappe", [
        "k = floor(mod(x, 16)/4)",
        "r = piecewise(k < 2, 369, piecewise(k < 3, 391, 329))",
        "y = 1.1*(sin(r*x) + sin(1.189*r*x) + sin(1.498*r*x))*(0.65 + 0.35*sin(pi*x/2))",
    ]),
    ("cowbell rapide", [
        "n = floor(4*mod(x, 2))",
        f"s = {table('n', BELL16)}",
        "w = 738*2**(s/12)",
        "y = 2.2*tanh(3*sin(w*x) + 2*sin(1.48*w*x))*exp(-14*mod(x, 0.25))",
    ]),
    ("le groove", [
        "y = f2 + f4",
    ]),
    ("piano sombre", [
        "n = floor(2*mod(x, 2))",
        f"s = {table('n', [0, 7, 3, 8])}",
        "w = 369*2**(s/12)",
        "y = 2.6*(sin(w*x) + 0.4*sin(2*w*x) + 0.2*sin(3*w*x))*exp(-2.5*mod(x, 1))",
    ]),
    ("cowbell + drums", [
        "y = f1 + f2 + f3",
    ]),
    ("tout ensemble", [
        "y = f1 + f2 + f3 + f4 + 0.4*f5 + 0.4*f8",
    ]),
]

SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def pretty(line):
    out = line.replace("**", "^").replace("*", " · ").replace("tau", "τ").replace(" w ", " ω ")
    out = out.replace("w = ", "ω = ").replace("(w ", "(ω ").replace("-", "−")
    out = re.sub(r"\bpi\b", "π", out).replace("asin", "arcsin")
    out = re.sub(r"f(\d)", lambda m: "f" + m.group(1).translate(SUB), out)
    return out


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    n = int(DUR * SR)
    x = X0 + np.arange(n) / SR / BEAT
    results, sections, audio = {}, [], []
    for i, (name, lines) in enumerate(FUNCS, 1):
        ns = dict(NS, x=x, **results)
        for ln in lines:
            var, expr = (s.strip() for s in ln.split("=", 1))
            ns[var] = np.broadcast_to(eval(expr, {"__builtins__": {}}, ns), x.shape).astype(float)
        y = ns["y"]
        results[f"f{i}"] = y
        # sound: normalize loudness per function, soft-limit, short fades
        a = y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * 0.2
        a = np.tanh(a * 1.3) / 1.3
        f = int(.005 * SR)
        a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
        audio.append(a)
        # picture: per-column min / max / first / last of the exact same samples
        cols = np.array_split(y, COLS)
        env = [[round(float(c.min()), 3), round(float(c.max()), 3), round(float(c[0]), 3), round(float(c[-1]), 3)] for c in cols]
        sections.append({"name": name, "formula": [pretty(l) for l in lines], "env": env})
    mix = np.concatenate(audio)
    mix /= np.max(np.abs(mix)) / .9
    wavfile.write(os.path.join(out_dir, "audio.wav"), SR, (np.stack([mix, mix], 1) * 32767).astype(np.int16))
    with open(os.path.join(out_dir, "data.json"), "w", encoding="utf-8") as fh:
        json.dump({"dur": DUR, "x0": X0, "x1": X1, "sections": sections}, fh, ensure_ascii=False)
    with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as fh:  # loadable from file://
        fh.write("window.DATA = " + json.dumps({"dur": DUR, "sections": sections}, ensure_ascii=False) + ";")
    print(f"{len(sections)} functions, {len(mix) / SR:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build")
