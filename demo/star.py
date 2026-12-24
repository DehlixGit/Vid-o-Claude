"""« I'm a star » : morceau et paroles originaux (démo du style rose). Produit star.wav et star.lrc."""
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import fftconvolve
import musique as m
E=.22; BAR=8*E; BARS=35; N=m.N=int(BARS*BAR*m.SR); SR=m.SR; T=m.T; add=m.add; filt=m.filt; hz=m.hz
V=[]   # (temps, mot, notes, durée, nouvelle ligne)
def L(b,*w):
    for i,(p,mot,n,d) in enumerate(w): V.append((b*BAR+p*E,mot,n,d*E,i==0))
L(0,(0,"LIGHTS",[69],1),(1,"ON",[72],1),(2,"*ME*",[76],3))
L(1,(0,"CITY",[72,72],1.5),(1.5,"WIDE",[71],1.5),(3,"*AWAKE*",[69,67],3))
L(2,(0,"EVERY",[69,69],1),(1,"ROOM",[72],1),(2,"I",[72],1),(3,"*WALK*",[74],1),(4,"*IN*",[76],2.5))
L(3,(0,"MAKE",[74],1),(1,"THE",[72],.5),(1.5,"MIRROR",[71,71],1.5),(3,"*BREAK*",[67],3))
L(4,(0,"SILVER",[69,69],1.5),(1.5,"ON",[72],.5),(2,"MY",[72],1),(3,"*SHADOW*",[76,74],3))
L(5,(0,"DIAMOND",[72,72],1.5),(1.5,"IN",[71],.5),(2,"THE",[71],1),(3,"*DARK*",[69],3))
L(6,(0,"YOU",[69],.7),(.7,"DON'T",[69],.8),(1.5,"NEED",[72],1),(2.5,"A",[72],.5),(3,"*TELESCOPE*",[76,74,72],3))
L(7,(0,"TO",[74],.7),(.7,"KNOW",[74],1.3),(2,"I'M",[71],.6),(2.6,"A",[71],.4),(3,"*STAR*",[67],2.6))
def refrain(b):
    for i,(x,mot,n) in enumerate(((("BURNING",[72,72]),("UP",[74]),("THE",[74]),),"*NIGHT*",[71]) if j==0 else
            ((("NEVER",[72,72]),("LOSE",[74]),("THE",[74])),"*LIGHT*",[76]) if j==1 else
            ((("FALLING",[72,72]),("JUST",[74]),("FOR",[74])),"*FUN*",[71]) if j==2 else
            ((("BRIGHTER",[72,72]),("THAN",[74]),("THE",[74])),"*SUN*",[69]) for j in range(4)):
        L(b+2*i,(0,"I'M",[69],1),(1,"A",[72],1),(2,"*STAR*",[76],4.5))
        L(b+2*i+1,(0,x[0][0],x[0][1],1.5),(1.5,x[1][0],x[1][1],1),(2.5,x[2][0],x[2][1],.5),(3,mot,n,3.5))
refrain(8)
for i,(c,n) in enumerate(zip("STAR",(57,60,64,69))): L(16+i,(0,f"*{c}*",[n],3.5))
L(20,(0,"CAMERA",[69,69,69],1.3),(1.3,"LOVES",[72],.9),(2.2,"THE",[72],.8),(3,"*DANGER*",[76,74],3))
L(21,(0,"HEELS",[72],1),(1,"ON",[71],1),(2,"THE",[71],1),(3,"*MOON*",[69],3))
L(22,(0,"WISH",[69],.8),(.8,"UPON",[72,72],1.4),(2.2,"A",[72],.8),(3,"*STRANGER*",[76,74],3))
L(23,(0,"MIDNIGHT",[74,74],1.2),(1.2,"CAME",[72],.9),(2.1,"TOO",[71],.9),(3,"*SOON*",[67],2.6))
refrain(24)
L(32,(0,"I'M",[69],1),(1,"A",[72],1),(2,"*STAR*",[76],4.5)); L(33,(0,"I'M",[69],1),(1,"A",[72],1),(2,"*STAR*",[81],9))

def main():
    rng=np.random.default_rng(4); dr,bs,mu,vx=(np.zeros(N) for _ in range(4)); st=E/2
    t=T(.36); kick=np.tanh(2.6*np.sin(2*np.pi*(48*t+6*(1-np.exp(-t*38))))*np.exp(-t*9))
    t=T(.2); clap=filt(rng.standard_normal(len(t)),[1000,7000],"band")*np.exp(-t*26)
    t=T(.05); hat=filt(rng.standard_normal(len(t)),8500,"high")*np.exp(-t*80)
    def b808(p,d):
        t=T(d); return np.tanh(2.4*np.sin(2*np.pi*(hz(p)*t+1.2*(1-np.exp(-t*30)))))*np.exp(-t*1.6)*np.minimum(1,(d-t)/.03)
    def pluck(p,d=.42):
        t=T(d); f=hz(p); return (np.sin(2*np.pi*f*t+1.6*np.exp(-t*9)*np.sin(4*np.pi*f*t))+.35*filt(m.scie(f,d),3500,"low"))*np.exp(-t*8)
    rac=(45,41,48,43); arp=((69,76,72,76,81,76,72,76),(69,77,72,77,81,77,72,77),(67,76,72,76,79,76,72,76),(67,74,71,74,79,74,71,74))
    for b in range(BARS):
        t0=b*BAR; r=rac[b%4]; drop=8<=b<16 or 24<=b<33; pause=16<=b<20; fin=b>=33
        if fin:
            if b==33: add(dr,t0,kick,1.); add(bs,t0,b808(33,3.),.6)
        else:
            vide=b in(7,23)
            for s16 in (0,4,8,11,14) if (drop or 2<=b) and not pause else (0,):     # kick jersey
                if not(vide and s16>=6): add(dr,t0+s16*st,kick,.95)
            if b>=2 and not pause and not vide:
                for s16 in (4,12): add(dr,t0+s16*st,clap,.5)
            for s16 in range(0,16,2 if not drop else 1):
                if b>=1 and not vide: add(dr,t0+s16*st,hat,.34 if s16%4==2 else .14)
            for s16,d in ((0,6),(6,5),(11,5)):
                if not(vide and s16): add(bs,t0+s16*st,b808(r-12,d*st),.62 if drop else .42)
            if vide:
                for q in range(10): add(dr,t0+(6+q)*st,clap,.1+.04*q)
            for ch in (0,7,12,15 if r in(45,) else 16): add(mu,t0,filt(m.scie(hz(r+12+ch),BAR),900 if drop else 500,"low"),.09)
        for q,p in enumerate(arp[b%4]):
            if not fin: add(mu,t0+q*E,pluck(p),.3 if drop else .2)
    t=T(2); crash=filt(rng.standard_normal(len(t)),4500,"high")*np.exp(-t*3)
    for b in (0,8,16,24,33): add(mu,b*BAR,crash,.18)
    for b in (7,22.5): t=T(1*BAR); add(mu,b*BAR,filt(rng.standard_normal(len(t)),[1500,9000],"band")*(t/BAR)**2,.3)
    jobs,meta=[],[]
    for tt,mot,n,d,_ in V:
        for v,tr,gn in (("mb-us1",0,.85),("mb-us1",12,.22),("mb-us2",-12,.35)): jobs.append((mot,n,d,v,tr)); meta.append((tt,gn))
    with ProcessPoolExecutor() as p:
        for (tt,gn),y in zip(meta,p.map(m.chanter,jobs,chunksize=8)): add(vx,tt,y,gn)
    vx=np.tanh(1.5*filt(vx,160,"high")); d=int(1.5*E*SR); echo=vx.copy()
    for k in (1,2,3): echo[k*d:]+=vx[:-k*d]*.3**k
    vx=echo; env=np.ones(N); du=T(.16)
    for i in np.where(np.diff((np.abs(dr)>.55).astype(int))>0)[0]: z=env[i:i+len(du)]; np.minimum(z,.35+.65*du[:len(z)]/.16,out=z)
    out=[]
    for _ in range(2):
        ir=filt(rng.standard_normal(int(1.3*SR))*np.exp(-T(1.3)*4.5),300,"high"); ir/=np.sqrt((ir**2).sum())
        out.append(np.tanh(.8*(dr*.72+(bs*.62+mu+fftconvolve(vx*.2+mu*.35,ir)[:N])*env+vx*.5)))
    bp=lambda x:np.sqrt((filt(x,[300,4000],"band")[:56*SR]**2).mean())
    print("voix / reste : %.1f dB"%(20*np.log10(bp(vx*.5)/bp(dr*.72+(bs*.62+mu)*env))))
    s=np.stack(out,1); s*=.8/np.abs(s).max(); k=int(.8*SR); s[-k:]*=np.linspace(1,0,k)[:,None]; sf.write(f"{m.ICI}/star.wav",s,SR)
    ts=lambda t:f"{int(t//60):02d}:{t%60:06.3f}"; R=["[ti:I'm a star (démo originale)]"]
    for tt,mot,_,_,neuf in V:
        if neuf: R.append(f"[{ts(tt)}]")
        R[-1]+=f" <{ts(tt)}>{mot}"
    open(f"{m.ICI}/star.lrc","w").write("\n".join(R)+"\n")
if __name__=="__main__": main()
