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

# Each entry: (sound name, [assignments..., "y = ..."]). Formulas are shown on screen verbatim.
FUNCS = [
    ("kick", [
        "y = 2.8*exp(-4*mod(x, 1))*sin(125*mod(x, 1) + 40*(1 - exp(-15*mod(x, 1))))",
    ]),
    ("clap", [
        "u = mod(x + 1, 2)",
        "y = 1.1*exp(-14*u)*(sin(4000*u) + sin(5711*u) + sin(7919*u))",
    ]),
    ("kick jersey", [
        "b = mod(x, 4)",
        "tau = piecewise(b < 0.75, b, piecewise(b < 1.5, b - 0.75, piecewise(b < 2.5, b - 1.5, piecewise(b < 3, b - 2.5, b - 3))))",
        "y = 3*exp(-5*tau)*sin(125*tau + 40*(1 - exp(-15*tau)))",
    ]),
    ("percussion", [
        "y = 2*exp(-25*mod(x, 0.25))*sin(1300*mod(x, 0.25))*piecewise(mod(x, 1) < 0.5, 1, 0.45)",
    ]),
    ("laser", [
        "u = mod(x, 2)",
        "y = 2.5*exp(-4*u)*sin(12/(u + 0.1))",
    ]),
    ("accords", [
        "k = floor(mod(x, 16)/4)",
        "r = piecewise(k < 1, 738, piecewise(k < 2, 585.8, piecewise(k < 3, 657.4, 552.9)))",
        "q = piecewise(k < 1, 1.189, 1.26)",
        "y = 0.9*(sin(r*x) + sin(q*r*x) + sin(1.498*r*x))*exp(-4*mod(x, 0.75))",
    ]),
    ("mélodie", [
        "n = floor(2*mod(x, 4))",
        "w = 877.6*2**(floor(12*mod(0.4*n, 1))/12)",
        "y = 2.6*(2/pi)*asin(sin(w*x))*exp(-7*mod(x, 0.5))",
    ]),
    ("wobble", [
        "y = 2.4*sin(140*x + 3*sin(280*x)*(0.5 + 0.5*cos(3*pi*x)))*(1 - 0.95*mod(1.5*x, 1))",
    ]),
    ("808", [
        "k = floor(mod(x, 16)/4)",
        "w = piecewise(k < 1, 184.5, piecewise(k < 2, 146.5, piecewise(k < 3, 164.4, 138.2)))",
        "b = mod(x, 4)",
        "tau = piecewise(b < 1.5, b, piecewise(b < 2.5, b - 1.5, b - 2.5))",
        "y = 2.6*tanh(1.8*sin(w*tau))*exp(-0.9*tau)",
    ]),
    ("tout ensemble", [
        "y = f3 + 0.8*f2 + f9 + 0.35*f6 + 0.35*f7 + 0.3*f5 + 0.4*f4",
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
