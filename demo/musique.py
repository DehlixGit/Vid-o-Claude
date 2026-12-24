"""Jingle Bells (1857) + Carol of the Bells (1916), domaine public, version techno sombre.
Produit demo/jingle.wav et demo/jingle.lrc (paroles calées au mot)."""
import os, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf, pyworld as pw
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly

SR = 44100; E = .25; BAR = 2.0; BARS = 31; N = int(BARS * BAR * SR)
ICI = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# (mesure, temps en croches, "mot", [notes], durée en croches) ; "|" = nouvelle ligne à l'écran, * = rouge
V = []
def ligne(bar, *mots):
    for i, (pos, mot, notes, dur) in enumerate(mots):
        V.append((bar * BAR + pos * E, mot, notes, dur * E, i == 0))
ligne(0, (0,"DASHING",[64,72],2),(2,"THROUGH",[71],1),(3,"THE",[69],1),(4,"*SNOW*",[64],2.6))
ligne(1, (-1,"IN",[64],.5),(-.5,"A",[64],.5),(0,"ONE",[64],1),(1,"HORSE",[72],1),(2,"OPEN",[71,69],2),(4,"SLEIGH",[65],2.8))
ligne(2, (0,"O'ER",[65],1),(1,"THE",[74],1),(2,"FIELDS",[72],1),(3,"WE",[71],1),(4,"GO",[68],3))
ligne(3, (0,"LAUGHING",[76,76],2),(2,"ALL",[74],1),(3,"THE",[71],1),(4,"*WAY*",[72],3))
ligne(4, (0,"BELLS",[64],1),(1,"ON",[72],1),(2,"BOBTAIL",[71,69],2),(4,"*RING*",[64],3))
ligne(5, (0,"MAKING",[64,72],2),(2,"SPIRITS",[71,69],2),(4,"BRIGHT",[65],2.6))
ligne(6, (-1,"WHAT",[65],1),(0,"FUN",[65],1),(1,"IT",[74],1),(2,"IS",[72],1),(3,"TO",[71],1))
ligne(6, (4,"RIDE",[76],1),(5,"AND",[76],1),(6,"SING",[76],1))
ligne(7, (-1,"A",[76],1),(0,"SLEIGHING",[77,76],2),(2,"SONG",[74],1),(3,"TONIGHT",[71,69],2.6))
def refrain(b):
    ligne(b, (0,"JINGLE",[72,72],2),(2,"*BELLS*",[72],1.9)); ligne(b, (4,"JINGLE",[72,72],2),(6,"*BELLS*",[72],1.9))
    ligne(b+1, (0,"JINGLE",[72,76],2),(2,"ALL",[69],1.5),(3.5,"THE",[71],.5),(4,"*WAY*",[72],3.6))
    ligne(b+2, (0,"OH",[74],1),(1,"WHAT",[74],1),(2,"FUN",[74],1.4),(3.5,"IT",[74],.5),(4,"IS",[74],1),(5,"TO",[72],1),(6,"RIDE",[72],1))
    ligne(b+3, (-1,"IN",[72],.5),(-.5,"A",[72],.5),(0,"ONE",[72],1),(1,"HORSE",[71],1),(2,"OPEN",[71,72],2),(4,"SLEIGH",[71],2)); ligne(b+3, (6,"*HEY*",[76],1.8))
    ligne(b+4, (0,"JINGLE",[72,72],2),(2,"*BELLS*",[72],1.9)); ligne(b+4, (4,"JINGLE",[72,72],2),(6,"*BELLS*",[72],1.9))
    ligne(b+5, (0,"JINGLE",[72,76],2),(2,"ALL",[69],1.5),(3.5,"THE",[71],.5),(4,"*WAY*",[72],3.6))
    ligne(b+6, (0,"OH",[74],1),(1,"WHAT",[74],1),(2,"FUN",[74],1.4),(3.5,"IT",[74],.5),(4,"IS",[74],1),(5,"TO",[72],1),(6,"RIDE",[72],1))
    ligne(b+7, (-1,"IN",[72],.5),(-.5,"A",[72],.5),(0,"ONE",[76],1),(1,"HORSE",[76],1),(2,"OPEN",[74,71],2),(4,"SLEIGH",[69],3))
refrain(8)
for b in (16, 17):
    ligne(b, (0,"JINGLE",[60,60],3)); ligne(b, (4,"*BELLS*",[57],3.6))
ligne(18, (0,"JINGLE",[60,64],2),(2,"ALL",[57],2),(4,"THE",[59],2),(6,"*WAY*",[60],3.5))
ligne(19, (6,"*HEY*",[69],1.6))
refrain(20)
ligne(28, (0,"JINGLE",[72,76],2),(2,"ALL",[69],1.5),(3.5,"THE",[71],.5),(4,"*WAY*",[72],3))
ligne(29, (0,"ALL",[69],2),(2,"THE",[71],2),(4,"*WAY*",[69],3.6))
ligne(30, (0,"*HEY*",[69],2.5))

def chanter(a):
    """Voix de synthèse accordée sur la mélodie (vocodeur WORLD)."""
    mot, notes, dur, voix, trans = a
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["espeak-ng","-v",voix,"-s","150","-w",f.name,mot.strip("*").lower()],check=True,stderr=subprocess.DEVNULL)
        x, sr = sf.read(f.name)
    on = np.where(np.abs(x) > .02)[0]; x = x[max(0,on[0]-60):on[-1]+300].astype(float)
    f0, t = pw.harvest(x, sr); sp = pw.cheaptrick(x, f0, t, sr); ap = pw.d4c(x, f0, t, sr)
    n, m = len(f0), max(8, int(dur / .005))
    if m > n:   # tenir la voyelle : attaque et fin gardent leur vitesse
        idx = np.interp(np.arange(m), [0, .4*n, m-.3*n, m-1], [0, .4*n, .7*n, n-1])
    else: idx = np.linspace(0, n-1, m)
    i = np.round(idx).astype(int)
    note = np.repeat(notes, int(np.ceil(m/len(notes))))[:m].astype(float)
    k = np.ones(9)/9; note = np.convolve(np.pad(note, 4, "edge"), k, "valid")
    vib = .18*np.sin(2*np.pi*5.5*np.arange(m)*.005)*np.clip((np.arange(m)-50)/40,0,1)
    g = np.where(f0[i] > 0, hz(note + vib + trans), 0)
    y = pw.synthesize(g, sp[i].copy(order="C"), ap[i].copy(order="C"), sr)
    y = resample_poly(y, SR, sr); y /= np.abs(y).max() + 1e-9
    r = min(200, len(y)//4); y[-r:] *= np.linspace(1,0,r); return y

def filt(x, f, typ, o=2): return sosfilt(butter(o, f, typ, fs=SR, output="sos"), x)
def add(buf, t, x, g=1.):
    i = int(round(t*SR))
    if 0 <= i < N: x = x[:N-i]; buf[i:i+len(x)] += g*x
def T(d): return np.arange(int(d*SR))/SR
def scie(f, d): 
    t = T(d); return sum(2*((f*k*t + p) % 1)-1 for k,p in ((.994,.1),(1,.5),(1.006,.8)))/3

def main():
    kick = (lambda t: np.tanh(3*np.sin(2*np.pi*(46*t+7.5*(1-np.exp(-t*32))))*np.exp(-t*8)))(T(.42))
    t = T(.22); clap = filt(rng.standard_normal(len(t)),[900,6500],"band")*(np.exp(-t*24)+.6*np.exp(-((t-.012)*400)**2))
    t = T(.06); hat = filt(rng.standard_normal(len(t)),8000,"high")*np.exp(-t*70)
    t = T(.2); grelot = sum(np.sin(2*np.pi*f*t+p) for p,f in enumerate((5210,6130,7420,8870,10340)))*np.exp(-t*26)/5
    def cloche(m,d=1.1):
        t=T(d); f=hz(m); return np.sin(2*np.pi*f*t+2.2*np.exp(-t*7)*np.sin(2*np.pi*f*3.5*t))*np.exp(-t*4.5)
    dr, bs, mu, vx = (np.zeros(N) for _ in range(4))
    A,D,Mi = 45,50,52
    ver = [A,A,A,D,D,Mi,Mi,A,A,A,A,D,D,Mi,Mi,A]; ref=[A,A,A,A,D,A,Mi,Mi,A,A,A,A,D,A,Mi,A]
    racines = ver+ref+[A,A,D,D,A,A,Mi,Mi]+ref+[A,A,A,A,A,A]
    motif = {A:(72,71,72,69), D:(74,72,74,69), Mi:(71,69,71,68)}
    for b in range(BARS):
        drop = 8<=b<16 or 20<=b<28; pause = 16<=b<20; fin = b>=30
        for q in range(4):
            tq = b*BAR+q*.5
            if fin:
                if q==0: add(dr,tq,kick,1.); add(dr,tq,clap,.6)
                continue
            muet = (b==7 and q>=2) or (b==19 and q>=1)
            if not muet and not (pause and q in(1,3)) and not (b<2 and q in (1,3)): add(dr,tq,kick,.95)
            if q%2 and not muet and b>=2 and not pause: add(dr,tq,clap,.5)
            if not muet and b>=2: add(dr,tq+.25,hat,.45 if drop else .25)
            if drop: add(dr,tq+.125,hat,.16); add(dr,tq+.375,hat,.2)
            for e in (0,.25): add(mu,tq+e,grelot,.13 if (e==0) else .07)
        if b in(7,19):
            for i in range(8): add(dr,b*BAR+1+i*.125,clap,.12+.05*i)
        for h in range(2):
            r = racines[2*b+h]; th = b*BAR+h
            if not fin:
                for s in range(8):   # basse en doubles croches, creusée sous le kick
                    if s%4==0 or (b==7 and h==1) or (b==19): continue
                    x = scie(hz(r-12), .115); x = np.tanh(2.2*filt(x, 900 if drop else 420,"low"))*np.linspace(1,.3,len(x))
                    add(bs, th+s*.125, x, .5 if drop else .36)
            if pause: add(bs, th, np.tanh(3*filt(scie(hz(r-12),.95),350,"low"))*np.linspace(1,.1,int(.95*SR)), .5)
            if b>=4 and not fin or b<1:
                for p,m in zip((0,.25,.375,.5), motif[r]):
                    add(mu, th+p, cloche(m+(0 if drop else 12)), .26 if drop or pause else .15)
                    if drop: 
                        x=filt(scie(hz(m),.2),2600,"low")*np.exp(-T(.2)*9); add(mu, th+p, x, .3)
    for tt,d in ((14*1.,2.),(37.,3.)):   # montées
        t=T(d); add(mu,tt,filt(rng.standard_normal(len(t)),[1500,9000],"band")*(t/d)**2.5,.35)
    t=T(2.2); boom=np.tanh(2*np.sin(2*np.pi*(34*t+14*(1-np.exp(-t*5))))*np.exp(-t*2)); crash=filt(rng.standard_normal(len(t)),4000,"high")*np.exp(-t*2.8)
    for b in (0,8,16,20,30): add(dr,b*BAR,boom,.5); add(mu,b*BAR,crash,.16)
    jobs=[]; meta=[]
    for (tt,mot,notes,dur,_) in V:
        bas = 32<=tt<40
        for voix,tr,g in ((("mb-us2",0,.8),("mb-us2",-12,.6),("mb-us1",12,.25)) if bas else
                          (("mb-us1",0,.75),("mb-us2",-12,.55)) if tt<16 else (("mb-us1",0,.75),("mb-us2",-12,.55),("mb-us1",-5,.18),("mb-us1",12,.14))):
            jobs.append((mot,notes,dur,voix,tr)); meta.append((tt,g))
    with ProcessPoolExecutor() as p:
        for (tt,g),y in zip(meta,p.map(chanter,jobs,chunksize=8)): add(vx,tt,y,g)
    vx = np.tanh(1.7*filt(vx,140,"high")); vx += .35*filt(vx,2500,"high")
    # compression latérale par le kick
    env=np.ones(N); d=T(.24)
    for i in np.where(np.diff((np.abs(dr)>.5).astype(int))>0)[0]:
        s=env[i:i+len(d)]; np.minimum(s,.3+.7*(d[:len(s)]/.24),out=s)
    n=int(1.5*SR); irs=[rng.standard_normal(n)*np.exp(-T(1.5)[:n]*4) for _ in range(2)]
    out=[]
    for ir in irs:
        ir=filt(ir,300,"high"); ir/=np.sqrt((ir**2).sum())
        wet=fftconvolve(vx*.22+mu*.4,ir)[:N]
        out.append(np.tanh(.72*(dr*.74+(bs*.6+mu*.8+wet)*env+vx*.5)))
    bp=lambda x:np.sqrt((filt(x,[300,4000],"band")[:56*SR]**2).mean())
    print("voix / reste (300-4000 Hz) : %.1f dB"%(20*np.log10(bp(vx*.5)/bp(dr*.74+(bs*.6+mu*.8)*env))))
    s=np.stack(out,1); s*=.8/np.abs(s).max(); r=int(.8*SR); s[-r:]*=np.linspace(1,0,r)[:,None]
    sf.write(f"{ICI}/jingle.wav",s,SR)
    ts=lambda t:f"{int(t//60):02d}:{t%60:06.3f}"
    L=["[ti:Jingle Bells (dark)]","[debris:32-62]"]
    for (tt,mot,_,_,neuf) in V:
        if neuf: L.append(f"[{ts(tt)}]")
        L[-1]+=f" <{ts(tt)}>{mot}"
    open(f"{ICI}/jingle.lrc","w").write("\n".join(L)+"\n")
if __name__=="__main__": main()
