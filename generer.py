#!/usr/bin/env python3
"""Vidéo de paroles « glitch noir et blanc » 1080x1920 à partir d'un son et d'un fichier .lrc.
  python3 generer.py --audio son.mp3 --paroles paroles.lrc --sortie videos/ma_video.mp4"""
import argparse, os, re, subprocess, tempfile
from multiprocessing import Pool
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
CY = 900                       # centre du texte, hors des boutons TikTok
ICI = os.path.dirname(os.path.abspath(__file__))
cv2.setNumThreads(1)

def lire_lrc(chemin, debut, duree):
    """Lignes [mm:ss.xx], calage au mot <mm:ss.xx> facultatif, *MOT* = rouge, [debris:a-b] = particules."""
    sec = lambda m, s: int(m)*60 + float(s) - debut
    brut, debris = [], []
    for l in open(chemin, encoding="utf-8"):
        d = re.match(r"\[debris:([\d.]+)-([\d.]+)\]", l)
        if d: debris.append((float(d[1])-debut, float(d[2])-debut)); continue
        m = re.match(r"\[(\d+):([\d.]+)\](.*)", l.strip())
        if m: brut.append((sec(m[1], m[2]), m[3].strip()))
    brut.sort(key=lambda x: x[0])
    lignes = []
    for i, (t, txt) in enumerate(brut):
        mots = [(sec(a, b), c.strip()) for a, b, c in re.findall(r"<(\d+):([\d.]+)>([^<]*)", txt) if c.strip()]
        if not mots and txt:   # calage à la ligne : répartir selon la longueur des mots
            fin = min(brut[i+1][0] if i+1 < len(brut) else t+3, t+4)
            ms = txt.split(); p = np.cumsum([0]+[len(x)+2 for x in ms]); p = p/p[-1]*(fin-t)*.85
            mots = [(t+a, x) for a, x in zip(p, ms)]
        mots = [(a, x.strip("*").upper(), x.startswith("*")) for a, x in mots]
        if mots and -.01 <= mots[0][0] < duree: lignes.append(mots)
    if not lignes: raise SystemExit("Aucune parole dans l'intervalle demandé.")
    return lignes, debris

def etats(lignes, duree):
    """Un état d'affichage par mot : (début, fin, mots visibles, rouge, fond blanc, n° de ligne)."""
    E, blanc, dernier = [], False, -9
    for i, l in enumerate(lignes):
        suite = lignes[i+1][0][0] if i+1 < len(lignes) else duree
        for j, (t, mot, rouge) in enumerate(l):
            fin = l[j+1][0] if j+1 < len(l) else suite
            # bascule du fond espacée d'au moins 0,45 s : reste sous 3 flashs par seconde
            if t-dernier >= .45: blanc, dernier = not blanc, t
            E.append([t, fin, [x[1] for x in l[:j+1]], mot if rouge else None, blanc, i])
    return E

def police(taille):
    f = ImageFont.truetype(f"{ICI}/polices/BodoniModa.ttf", taille); f.set_variation_by_axes([13, 620]); return f
P200 = police(200)

def masque_texte(rangs, larg=930, hmax=330, etire=1.3):
    """Masque 0..1 plein cadre, une ou plusieurs rangées centrées."""
    im = []
    for r in rangs:
        xs = [P200.getlength(r[:i+1])-P200.getlength(r[i])+11*i for i in range(len(r))]   # crénage + interlettrage
        b = P200.getbbox(r); g = Image.new("L", (int(b[2]+11*len(r))+30, b[3]-b[1]+8)); d = ImageDraw.Draw(g)
        for x, c in zip(xs, r): d.text((x+15, 4-b[1]), c, 255, P200)
        g = np.array(g); c = np.where(g.any(0))[0]; im.append(cv2.dilate(g[:, c[0]:c[-1]+1], np.ones((6, 3), np.uint8)))   # épaissit les traits fins
    k = min(larg/max(g.shape[1] for g in im), hmax/(150*etire))
    im = [cv2.resize(g, None, fx=k, fy=k*etire, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC) for g in im]
    gap = int(34+20*k); tot = sum(g.shape[0] for g in im)+gap*(len(im)-1); M = np.zeros((H, W), np.uint8); y = CY-tot//2
    for g in im:
        x = (W-g.shape[1])//2; M[y:y+g.shape[0], x:x+g.shape[1]] = g; y += g.shape[0]+gap
    return M.astype(np.float32)/255

def ranger(mots):
    R = [""]
    for m in mots:
        if R[-1] and len(R[-1])+1+len(m) > 9: R.append("")
        R[-1] = (R[-1]+" "+m).strip()
    return R

def zoom(img, k, dx=0, dy=0, ky=None):
    ky = ky or k
    return cv2.warpAffine(img, np.float32([[k, 0, W/2*(1-k)+dx], [0, ky, CY*(1-ky)+dy]]), (W, H))

def poser(im, a, encre, gain=1.):
    """im += a*gain*(encre-im), limité aux lignes où le masque est non nul."""
    l = np.flatnonzero(a.max(1) > 0)
    if len(l):
        v = im[l[0]:l[-1]+1]; q = cv2.merge([a[l[0]:l[-1]+1].astype(np.float32)*np.float32(gain)]*3)
        d = cv2.subtract(np.full_like(v, np.float32(encre)), v); cv2.accumulateProduct(q, d, v)

class Rendu:
    def __init__(s, E, debris, basses, duree, signature):
        s.E, s.debris, s.basses, s.duree, s.sig = E, debris, basses, duree, signature
        r = np.random.default_rng(3); b = lambda sg: cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), sg)
        n1, n2, n3 = b(2.2), b(7), b(60); n = n1/n1.std()+.8*n2/n2.std()+.7*n3/n3.std()
        s.usure = np.clip((2.75-n)*3, 0, 1)             # trous dans l'encre
        s.taches = np.clip((n-3.1)*3, 0, 1)             # éclaboussures
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot((xx-W/2)/(W*.80), (yy-CY)/(H*.62)); s.vig = np.clip(1.06-.62*d**1.9, .16, 1)*(1+.008*n3/n3.std())
        s.poussiere = np.clip((b(1.6)/.17-3.4)*2, 0, 1); s.cache = {}
        p = np.random.default_rng(5); s.P = np.stack([p.random(170), p.random(170), p.uniform(-.05, .05, 170), p.uniform(.05, .30, 170), p.uniform(1.5, 11, 170)**1.0, p.uniform(0, 6.3, 170), p.uniform(-5, 5, 170)], 1)
        s.msig = None
        if signature:
            g = Image.new("L", (W, H)); ImageDraw.Draw(g).text((W//2, 1330), signature, 255, police(40), anchor="mm"); s.msig = np.array(g, np.float32)/255

    def masque(s, mots):
        k = tuple(mots)
        if k not in s.cache:
            if len(s.cache) > 24: s.cache.clear()
            s.cache[k] = masque_texte(ranger(mots))
        return s.cache[k]

    def image(s, i):
        t = i/FPS; r = np.random.default_rng(1000+i); lent = np.random.default_rng(i//4)
        kick = s.basses[min(i, len(s.basses)-1)]
        e = next((e for e in reversed(s.E) if e[0] <= t+1e-6), None)
        blanc = e[4] if e else False; rouge = e[3] if e else None
        if rouge: blanc = False
        age = t-e[0] if e else 9
        visible = e is not None and (t < e[1]) and age < 1.7
        # fond
        if blanc: bg = 250*s.vig*(1-.05*(1-kick))
        else: bg = np.full((H, W), 3+5*kick, np.float32)
        enc = 6. if blanc else 244.                      # couleur de l'encre
        if blanc: 
            q = np.roll(s.poussiere, (int(lent.integers(H)), int(lent.integers(W))), (0, 1)); bg = bg*(1-.35*q)
        for _ in range(lent.integers(0, 3)):             # blocs parasites
            x, y = int(lent.integers(W)), int(lent.integers(H)); w, h = int(lent.integers(40, 190)), int(lent.integers(12, 100))
            bg[y:y+h, x:x+w] += (-45 if blanc else 16)
        if blanc and lent.random() < .5:                 # rayure de pellicule
            x = float(lent.integers(80, W-80)); pts = np.int32([[x+12*np.sin(k*.7+x), 1920/12*k] for k in range(13)]); L = np.zeros((H, W), np.uint8); cv2.polylines(L, [pts], False, 255, 2, cv2.LINE_AA); bg -= L*.13
        im = cv2.merge([bg.astype(np.float32)]*3)              # BGR
        if visible:
            M = s.masque(e[2]); g = np.random.default_rng(int(e[0]*1000)); dl = t-s.E[[x[5] for x in s.E].index(e[5])][0]
            k = 1+.03*min(dl, 3)+.09*np.exp(-age*18)+.012*kick
            sh = 9*kick*np.exp(-age*5); dx, dy = r.uniform(-sh, sh, 2)
            # écho géant
            a = .055 if blanc else .10
            poser(im, zoom(M, 1.75*k+.12*age, dx*2, dy*2), enc, a)
            if rouge:
                R = s.masque([rouge]); m = zoom(R, 1.12*k+.05*age, -dx, -dy, 2.1*k+.12*age); m2 = zoom(R, 1.5*k+.1*age, 0, 0, 3.6*k+.2*age)
                m *= np.roll(s.usure, int(g.integers(H)), 0)
                poser(im, m2, (2, 2, 52)); poser(im, m, (4, 12, 228), .95)
            # glitch par blocs, franges cyan / rouge
            fort = (e[5] % 3 != 1) and not rouge
            if fort or age < .13:
                G = zoom(M, 1.28*k, dx, dy); S = np.zeros((H, W), np.float32); gr = np.random.default_rng(int(e[0]*1000)+int(t*FPS)//5)
                haut = np.where(M.any(1))[0]; y0, y1 = haut[0]-90, haut[-1]+90
                for _ in range(15 if fort else 8):
                    w, h = int(gr.integers(60, 330)), int(gr.integers(14, 130)); x, y = int(gr.integers(0, W-w)), int(gr.integers(max(0, y0), max(1, y1-h)))
                    ox = int(gr.integers(-90, 90)); xs = np.clip(x+ox, 0, W-w); S[y:y+h, x:x+w] = G[y:y+h, xs:xs+w]*gr.choice(np.float32([.35, .6, .9]))
                for c, o in ((0, -13), (1, -6), (2, 13)):
                    z = slice(max(0, y0), y1+1); a = np.roll(S[z], o, 1)*np.float32(.62); im[z, :, c] += a*(np.float32(enc)-im[z, :, c])
            # texte principal : usure, tranches décalées
            m = zoom(M, k, dx, dy)
            oy, ox = int(g.integers(H)), int(g.integers(W)); u = np.roll(s.usure, (oy+37*(i//5 % 3), ox), (0, 1)); m = m*u
            if age < .14 or r.random() < .05 or (s.E.index(e) % 5 == 2 and age < .3):
                for _ in range(int(r.integers(2, 6))):
                    y = int(r.integers(CY-260, CY+240)); h = int(r.integers(8, 46)); m[y:y+h] = np.roll(m[y:y+h], int(r.integers(-70, 70)), 1)
            halo = cv2.resize(cv2.GaussianBlur(cv2.resize(M, (W//8, H//8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H))
            m = np.clip(m+np.roll(s.taches, (oy, ox), (0, 1))*np.clip(halo*2.4, 0, 1), 0, 1)
            poser(im, m, enc)
        if any(a <= t < b for a, b in s.debris):         # débris projetés
            t0 = next(a for a, b in s.debris if a <= t < b); u = t-t0; D = np.zeros((H, W), np.uint8)
            for x, y, vx, vy, z, ph, om in s.P:
                px = ((x+vx*u) % 1.1-.05)*W; py = ((y+vy*u*(.4+z/9)) % 1.1-.05)*H
                cv2.ellipse(D, ((px, py), (z*1.1+1, z*(1.5+1.2*abs(np.sin(ph+om*u)))+1), float(np.degrees(ph+om*u*.6)) % 360), 255, -1, cv2.LINE_AA)
            poser(im, D, 20 if blanc else 225, .9*min(1, u*4)/255)
        if s.msig is not None: poser(im, s.msig, enc, .28)
        if t < 3: 
            if not hasattr(s, "avert"):
                g = Image.new("L", (W, H)); ImageDraw.Draw(g).text((W//2, 300), "Flashs !", 255, police(58), anchor="mm"); s.avert = np.array(g, np.float32)/255*s.usure
            poser(im, s.avert, enc, min(1, 3-t))
        f = np.float32(min(1, max(0, (s.duree-t)/.4)))
        if f < 1: im *= f
        return np.clip(im, 0, 255).astype(np.uint8)

def moteur(style):
    if style == "rose":
        import style_rose; return style_rose.Rendu
    return Rendu

def segment(a):
    style, params, i0, i1, sortie = a; R = moteur(style)(*params)
    p = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-threads","1",sortie], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(R.image(i).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg a échoué")
    return sortie

def energie_basse(audio, debut, duree):
    """Enveloppe des graves (0..1) par image : fait pulser et trembler l'image."""
    x = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-ss",str(debut),"-t",str(duree),"-i",audio,"-af","lowpass=f=120","-ac","1","-ar","6000","-f","f32le","-"], check=True, capture_output=True).stdout, np.float32)
    n = 6000//FPS; x = x[:len(x)//n*n].reshape(-1, n); v = np.sqrt((x**2).mean(1))
    return np.clip(v/(np.percentile(v, 97)+1e-6), 0, 1)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--audio", required=True); p.add_argument("--paroles", required=True); p.add_argument("--sortie", required=True)
    p.add_argument("--debut", type=float, default=0, help="seconde de départ dans la chanson"); p.add_argument("--duree", type=float, default=62)
    p.add_argument("--signature", default="", help="ton @pseudo, discret sous le texte"); p.add_argument("--muet", action="store_true", help="sans son : à associer au son officiel dans TikTok")
    p.add_argument("--style", choices=["glitch", "rose"], default="glitch")
    p.add_argument("--apercu", type=float, nargs="*", help="instants à exporter en planche PNG au lieu de la vidéo")
    a = p.parse_args()
    b = energie_basse(a.audio, a.debut, a.duree); duree = min(a.duree, len(b)/FPS); n = int(duree*FPS)
    lignes, debris = lire_lrc(a.paroles, a.debut, duree); params = (lignes if a.style == "rose" else etats(lignes, duree), debris, b, duree, a.signature)
    if a.apercu:
        R = moteur(a.style)(*params); F = [cv2.resize(R.image(int(t*FPS)), (270, 480), interpolation=cv2.INTER_AREA) for t in a.apercu]
        while len(F) % 7: F.append(F[0]*0)
        cv2.imwrite(a.sortie, np.vstack([np.hstack(F[i:i+7]) for i in range(0, len(F), 7)])); return
    nb = os.cpu_count() or 2; c = np.linspace(0, n, nb+1).astype(int)
    with tempfile.TemporaryDirectory() as d:
        with Pool(nb) as pool: S = pool.map(segment, [(a.style, params, c[i], c[i+1], f"{d}/{i}.mp4") for i in range(nb)], chunksize=1)
        open(f"{d}/l.txt", "w").writelines(f"file '{x}'\n" for x in S)
        son = ["-an"] if a.muet else ["-ss",str(a.debut),"-t",str(n/FPS),"-i",a.audio,"-map","0:v","-map","1:a","-c:a","aac","-b:a","192k"]
        subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{d}/l.txt",*son,"-c:v","copy","-movflags","+faststart",a.sortie], check=True)
    print(f"{a.sortie} : {n/FPS:.1f} s")
if __name__ == "__main__": main()
