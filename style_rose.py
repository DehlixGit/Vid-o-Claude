"""Style « rose » : lettres aérées qui apparaissent une à une, échos géants, reflets, fonds noir / blanc / rose.
Dans le .lrc, *MOT* = mot fort : il s'affiche seul, en grand, sur fond blanc ou rose (en alternance).
~SUITE = syllabe collée au mot précédent, ex. <00:02.8>*STA* <00:03.9>*~R*"""
import cv2, numpy as np
from PIL import Image, ImageDraw
import generer as g
W, H, CY = g.W, g.H, g.CY
ROSE, BLANC, NOIR = (168, 31, 255), (250, 250, 250), (0, 0, 0)     # BGR

def ecrans(lignes, duree):
    """[début, fin, [(t, mot)], fort?, couleur de fond]"""
    E, n = [], 0
    for l in lignes:
        prec = None
        for t, mot, fort in l:
            if fort != prec:
                E.append([t, 0, [], fort, (BLANC, ROSE)[n % 2] if fort else NOIR]); n += fort; prec = fort
            E[-1][2].append((t, mot))
    for a, b in zip(E, E[1:]+[[duree]]): a[1] = b[0]
    return E

class Rendu:
    def __init__(s, lignes, debris, basses, duree, signature):
        s.E, s.basses, s.duree, s.cache = ecrans(lignes, duree), basses, duree, {}
        s.x = np.arange(W, dtype=np.float32)[None]; s.y = np.arange(H, dtype=np.float32)[:, None]
        s.sig = None
        if signature == "★":
            a = np.arange(10)*np.pi/5-np.pi/2; d = np.where(np.arange(10) % 2, 13, 31); im = np.zeros((H, W), np.uint8)
            cv2.fillPoly(im, [np.int32(np.stack([W/2+d*np.cos(a), 1440+d*np.sin(a)], 1)*16)], 255, cv2.LINE_AA, 4); s.sig = im.astype(np.float32)/255
        elif signature:
            im = Image.new("L", (W, H)); ImageDraw.Draw(im).text((W//2, 1440), " ".join(signature), 255, g.police(34), anchor="mm"); s.sig = np.array(im, np.float32)/255

    def trace(s, k):
        """Encre de chaque lettre + instant où elle apparaît (carte de temps)."""
        if k in s.cache: return s.cache[k]
        s.cache.clear(); t0, fin, mots, fort, _ = s.E[k]; r = np.random.default_rng(k+11)
        rangs = [[]]
        for n, m in enumerate(mots):
            colle, bloc = m[1][0] == "~", n+2 < len(mots) and mots[n+1][1][0] == mots[n+2][1][0] == "~"
            long = sum(len(x[1].lstrip("~"))+(x[1][0] != "~") for x in rangs[-1])+len(m[1].lstrip("~"))
            # une suite de syllabes répétées (STA-A-A-AR) prend ses propres rangées
            if rangs[-1] and (long > 9 if colle else bloc or long > (8 if fort else 11)): rangs.append([])
            rangs[-1].append(m)
        F, esp = g.P200, 34; larg = lambda R: sum(sum(F.getlength(c)+esp for c in m.lstrip("~"))+80*(m[0] != "~") for _, m in R)-80-esp
        q = min((900 if fort else 780)/max(map(larg, rangs)), 1.7 if fort else .9); ky = q*1.18; pas = 205*ky
        M = np.zeros((H, W), np.float32); T = np.full((H, W), 1e3, np.float32)
        for i, R in enumerate(rangs):
            x = W/2-larg(R)*q/2; yb = CY+(i-(len(rangs)-1)/2)*pas
            for n, (t, m) in enumerate(R):
                x += 80*q*(n > 0 and m[0] != "~"); m = m.lstrip("~")
                for j, c in enumerate(m):
                    w = F.getlength(c); im = Image.new("L", (int(w)+80, 300)); D = ImageDraw.Draw(im)
                    if c in "-–—": D.rectangle((44, 150, 36+int(w), 163), 255)   # tiret vide dans la police à cette graisse
                    else: D.text((40, 220), c, 255, F, anchor="ls")
                    c_ = cv2.dilate(np.array(im), np.ones((4, 3), np.uint8)); a = np.radians(r.uniform(-2.2, 2.2)); dy = r.uniform(-9, 9)
                    A = np.float32([[q*np.cos(a), -q*np.sin(a), x-40*q], [ky*np.sin(a), ky*np.cos(a), yb-(148-dy)*ky]])
                    L = cv2.warpAffine(c_, A, (W, H), flags=cv2.INTER_AREA).astype(np.float32)/255
                    y0, x0 = max(0, int(yb-190*ky)), max(0, int(x-40*q)); z = np.s_[y0:int(yb+150*ky), x0:max(0, int(x+(w+40)*q))]
                    v = L[z] > M[z]; T[z][v] = t+j*min(.045, .3/len(m)); np.maximum(M[z], L[z], out=M[z]); x += (w+esp)*q
        s.cache[k] = M, T; return M, T

    def reflet(s, im, a, c1, c2, ph, y0=0):
        """Pose l'encre avec une bande de lumière c2 qui traverse c1."""
        l = np.flatnonzero(a.max(1) > .004)
        if not len(l): return
        z = slice(l[0], l[-1]+1); a = a[z]; u = (s.x+.45*(s.y[z]-CY)-ph)/150
        b = cv2.exp(-(u*u)); v = im[z]
        for c in range(3): v[..., c] += a*(c1[c]+(c2[c]-c1[c])*b-v[..., c])

    def image(s, i):
        t = i/g.FPS; k = next((j for j in range(len(s.E)-1, -1, -1) if s.E[j][0]-.04 <= t), None); kick = float(s.basses[min(i, len(s.basses)-1)])
        im = np.empty((H, W, 3), np.float32)
        if k is None: im[:] = 0; return im.astype(np.uint8)
        t0, fin, mots, fort, fond = s.E[k]
        if t-mots[-1][0] > 1.8: fond = NOIR
        im[:] = fond
        if t-mots[-1][0] <= 1.8:
            M, T = s.trace(k); A = M*np.clip((t-T+.04)/.16, 0, 1); d = t-t0; n = k % 3
            if fond == NOIR: c1, c2, ce = BLANC, ROSE, (92, 92, 92)
            elif fond == BLANC: c1, c2, ce = ((NOIR, ROSE)[n % 2], (ROSE, NOIR)[n % 2], ((190, 190, 190), (244, 218, 255))[n % 2])
            else: c1, c2, ce = ((BLANC, NOIR)[n % 2], (NOIR, BLANC)[n % 2], ((205, 105, 255), (125, 18, 190))[n % 2])
            ph = -250+(d*1050) % 1900; z = 1+.035*min(d, 3)+.012*kick
            B = np.float32
            e = g.zoom(A, (1.75 if fort else 2.5)*(1+.06*d), 60*np.sin(k*2.1)-40*d*(-1)**k, 0, (2.0 if fort else 2.6)*(1+.06*d))
            s.reflet(im, e*B(.85), ce, c2 if fond != NOIR else (110, 20, 165), ph-220)
            s.reflet(im, g.zoom(A, z), c1, c2, ph)
        if s.sig is not None: g.poser(im, s.sig, (90, 90, 90) if fond == NOIR else (60, 40, 60), .6)
        f = min(1, max(0, (s.duree-t)/.4))
        if f < 1: im *= np.float32(f)
        return np.clip(im, 0, 255).astype(np.uint8)
