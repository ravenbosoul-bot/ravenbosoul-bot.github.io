# Renders every sound in sfx/. Run from the project folder: python3 tools/sfx.py (needs numpy and scipy)
import numpy as np
from scipy import signal as S
from scipy.io import wavfile
SR=44100; R=np.random.default_rng(5)
T=lambda d:np.arange(int(d*SR))/SR
def db(x):return 10**(x/20)
def mono2(x,pan=0.):  # equal-power pan, scalar or path
    a=(np.asarray(pan)+1)*np.pi/4;return np.stack([x*np.cos(a),x*np.sin(a)])*2**.5
def put(buf,x,t,g=1.):
    if x.ndim==1:x=mono2(x)
    x=x.copy();k=min(int(.025*SR),x.shape[1]//4);x[:,-k:]*=np.cos(np.linspace(0,np.pi/2,k))**2  # never end on an edge
    i=int(t*SR);n=min(x.shape[1],buf.shape[1]-i);buf[:,i:i+n]+=x[:,:n]*g
def hp(x,f,o=2):return S.sosfilt(S.butter(o,f,'hp',fs=SR,output='sos'),x)
def lp(x,f,o=2):return S.sosfilt(S.butter(o,f,'lp',fs=SR,output='sos'),x)
def bp(x,a,b,o=2):return S.sosfilt(S.butter(o,[a,b],'bp',fs=SR,output='sos'),x)
def sat(x,d):  # oversampled drive, so the grit stays clean up top
    y=S.resample_poly(x,4,1,axis=-1);return S.resample_poly(np.tanh(y*d)/np.tanh(d),1,4,axis=-1)[...,:x.shape[-1]]
def curve(t,pts):  # smooth breakpoints
    x,y=zip(*pts);from_=np.interp(t,x,y);k=int(.004*SR);return np.convolve(np.pad(from_,k,mode='edge'),np.hanning(2*k+1)/np.hanning(2*k+1).sum(),'valid')

def air(d,freq,amp,bw=.7,flutter=.25,width=.55,pan=0.):
    """Noise shaped by a band whose centre moves: something passing close by."""
    n=int(d*SR);t=T(d);out=[];common=R.standard_normal(n)
    for c in range(2):
        x=common*(1-width)+R.standard_normal(n)*width
        f,tt,Z=S.stft(x,SR,nperseg=1024,noverlap=896);fc=np.exp(np.interp(tt,t,np.log(curve(t,freq))));b=np.asarray(bw)
        M=np.exp(-.5*(np.log2(np.maximum(f,20)[:,None]/fc[None])/b)**2)
        _,y=S.istft(Z*M,SR,nperseg=1024,noverlap=896);y=np.pad(y,(0,max(0,n-len(y))))[:n]
        out.append(y/(np.sqrt(np.mean(y**2))+1e-9))
    x=np.stack(out);f=lp(R.standard_normal(n),42);f=1+flutter*f/np.abs(f).max();a=np.maximum(curve(t,amp),0)
    p=np.asarray(pan if np.isscalar(pan) else curve(t,pan));g=np.stack([np.cos((p+1)*np.pi/4),np.sin((p+1)*np.pi/4)])*2**.5 if not np.isscalar(pan) else mono2(np.ones(n),pan)
    return x*a*f*g*.25

def shing(d,lo=2300,hi=12500,n=46,ring=.42,glide=.012,scrape=.09,seed=1):
    """Drawn steel: a scrape, then dozens of inharmonic partials that beat against each other."""
    r=np.random.default_rng(seed);t=T(d);out=np.zeros((2,len(t)))
    for k in range(n):
        f=lo*(hi/lo)**r.random();a=(lo/f)**.45*r.uniform(.35,1);tau=ring*(lo/f)**.75*r.uniform(.55,1.25);det=r.uniform(1.2,7)
        ph=lambda q:2*np.pi*(q*t+glide*q*.05*(1-np.exp(-t/.05)))
        at=1-np.exp(-t/r.uniform(.002,.011));e=a*np.exp(-t/tau)*at;p=r.uniform(-.8,.8)
        out+=mono2(np.sin(ph(f)+r.uniform(0,6.28))*e,p)+mono2(np.sin(ph(f+det)+r.uniform(0,6.28))*e,-p)
    out/=np.abs(out).max()
    if scrape:
        s=air(d,[(0,3000),(scrape,8800),(d,9500)],[(0,0),(.006,.8),(scrape*.75,1),(scrape*1.5,.08),(d,0)],bw=.42,width=.4)
        grain=.55+.45*S.sawtooth(2*np.pi*np.cumsum(170+900*t/d)/SR,.2);out=out*.75+s*grain*2.2
    return hp(out,1500)

def impact(d=.7,top=190,bot=54,sub=.085,crack=1.,body=1.):
    t=T(d);f=bot+(top-bot)*np.exp(-t/.028);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/sub)*(1-np.exp(-t/.0012))
    for q,tau,a in((131,.075,.6),(196,.06,.62),(289,.045,.5),(431,.03,.36),(702,.018,.26)):x+=body*a*np.sin(2*np.pi*q*t+R.uniform(0,6))*np.exp(-t/tau)
    w=R.standard_normal(len(t));x+=body*.9*lp(w,1700)*np.exp(-t/.036)*.85;x+=crack*hp(R.standard_normal(len(t)),2400)*np.exp(-t/.0045)*.55;x+=crack*bp(R.standard_normal(len(t)),900,4200)*np.exp(-t/.018)*.4
    return sat(x,1.7)

def keys(notes,d=.5,hold=.13,bright=1.):
    """Short electric-piano and clav stab."""
    t=T(d);out=np.zeros((2,len(t)))
    for i,m in enumerate(notes):
        f=440*2**((m-69)/12);v=1/(1+.12*i);e=np.exp(-t/.26)*np.where(t<hold,1,np.exp(-(t-hold)/.045))*(1-np.exp(-t/.0015))
        ep=np.sin(2*np.pi*f*t+1.5*bright*np.exp(-t/.12)*np.sin(2*np.pi*f*t)+.5*bright*np.exp(-t/.02)*np.sin(2*np.pi*f*14*t))
        sq=lp(S.square(2*np.pi*f*1.002*t,.28),min(9000,900+f*5))*np.exp(-t/.09)
        out+=mono2((ep*.8+sq*.28*bright)*e*v,(-1)**i*.45)
    return out/np.abs(out).max()

def slap(m,d=.45,tau=.16):
    """Plucked bass string with a popped front edge."""
    f=440*2**((m-69)/12);N=int(SR/f);n=int(d*SR);y=np.zeros(n);b=R.uniform(-1,1,N);b-=b.mean()
    for i in range(n):y[i]=b[i%N];b[i%N]=.5*(b[i%N]+b[(i+1)%N])*.998
    t=T(d);y=y/np.abs(y).max()*np.exp(-t/tau);return sat(y+.5*bp(R.standard_normal(n),1400,5200)*np.exp(-t/.004),1.6)

def flick(seed=0,tone=1.,d=.09):
    r=np.random.default_rng(100+seed);t=T(d);x=bp(r.standard_normal(len(t)),2300*tone,min(9500*tone,16000))*np.exp(-t/.0042);k=int(r.uniform(.009,.014)*SR)
    y=x.copy();y[k:]+=.75*bp(r.standard_normal(len(t)),1300*tone,5200*tone)[:-k]*np.exp(-t[:-k]/.0055);y+=.5*np.sin(2*np.pi*1150*tone*t)*np.exp(-t/.007)
    return y/np.abs(y).max()

def room(x,rt=.5,wet=-15,pre=.011,dark=5200,seed=3):
    r=np.random.default_rng(seed);n=int(rt*1.6*SR);t=np.arange(n)/SR;out=[]
    for c in range(2):
        w=r.standard_normal(n);lo=lp(w,900)*np.exp(-6.9*t/rt);mi=bp(w,900,dark)*np.exp(-6.9*t/(rt*.72));hi=hp(w,dark)*np.exp(-6.9*t/(rt*.34));ir=hp(lo*.8+mi+hi*.7,180)
        for _ in range(7):i=int(r.uniform(.004,.045)*SR);ir[i]+=r.choice([-1,1])*r.uniform(2,5)*np.exp(-i/SR/.03)
        ir=np.concatenate([np.zeros(int(pre*SR)),ir]);ir/=np.sqrt((ir**2).sum());out.append(S.fftconvolve(x[c],ir)[:x.shape[1]])
    return x+np.stack(out)*db(wet)

def kloud(x):  # loudest 80 ms, K-weighted, in LUFS terms
    y=S.sosfilt(S.butter(2,60,'hp',fs=SR,output='sos'),x);b=S.sosfilt(S.butter(1,1700,'hp',fs=SR,output='sos'),y)*.58+y
    w=int(.08*SR);p=np.convolve((b**2).sum(0),np.ones(w)/w,'same').max();return -.691+10*np.log10(p+1e-12)
def master(name,x,target,tail=.05,ceil=-1.5):
    x=hp(x,28);x=x*db(target-kloud(x));pk=db(ceil)
    e=np.abs(x).max(0);w=int(.004*SR);from scipy.ndimage import maximum_filter1d as mx,uniform_filter1d as uf
    g=uf(np.minimum(1,pk/np.maximum(mx(e,2*w+1),1e-9)),w);x=x*g            # look-ahead limiter
    n=x.shape[1];k=int(tail*SR);x[:,n-k:]*=np.cos(np.linspace(0,np.pi/2,k))**2;x[:,:22]*=np.linspace(0,1,22);x=np.clip(x,-pk,pk)
    wavfile.write(f'sfx/{name}.wav',SR,(x.T*32767+R.uniform(-.5,.5,x.T.shape)).round().astype(np.int16));print(f'{name:14s}{n/SR:5.2f}s  peak {20*np.log10(np.abs(x).max()):5.1f}  loud {kloud(x):6.1f}  limited {20*np.log10(g.min()):5.1f} dB')

EM9=[52,59,62,66,67]      # E B D F# G: the one chord everything is tuned to
HIT=.2                    # the panels land here
def passby(b,peak=HIT,g=1.,lo=260,hi=2600,p0=-.8,p1=.6):  # air in front of the hit
    put(b,air(peak+.16,[(0,lo),(peak,hi),(peak+.16,hi*.45)],[(0,0),(peak*.45,.25),(peak*.93,1),(peak+.03,.35),(peak+.16,0)],bw=.62,pan=[(0,p0),(peak+.16,p1)]),0,g)
    put(b,air(peak+.12,[(0,2600),(peak,8200),(peak+.12,6000)],[(0,0),(peak*.6,.18),(peak*.95,.7),(peak+.04,.12),(peak+.12,0)],bw=.5,pan=[(0,p0),(peak+.12,p1)]),0,g*.55)
def leave(b,t=.5,g=1.,up=True,p=.8):                       # the panels sliding off
    f=[(0,500),(.2,1900),(.42,3800)] if up else [(0,2200),(.2,1100),(.42,380)]
    put(b,air(.42,f,[(0,0),(.12,.25),(.24,1),(.42,0)],bw=.7,pan=[(0,-.1*p),(.42,p)]),t,g)
def slam(b,t=HIT,g=1.,chord=True,note=28):  # drum, bass pop and chord together
    put(b,impact(),t,.95*g);put(b,slap(note+12),t+.004,.5*g)
    if chord:put(b,keys(EM9),t+.006,.46*g)
canvas=lambda d:np.zeros((2,int(d*SR)))

# ---- menu: one short sound per row, stepping up a pentatonic ----
for i,m in enumerate((64,67,69,71)):
    b=canvas(.42);put(b,mono2(flick(i,1.05),-.2),0,1.);put(b,keys([m,m+12],.26,.03,1.2),.004,.36);t=T(.09);put(b,np.sin(2*np.pi*(150+170*np.exp(-t/.008))*t)*np.exp(-t/.022),.002,.55)
    master(f'move{i+1}',room(b,.24,-19),-25)
# ---- opening a skill: each one sounds like its move ----
b=canvas(1.7)                                              # Judgement Cut: sheath click, breath, one long draw
put(b,mono2(flick(9,.8),.2),0,.5);put(b,impact(.12,420,240,.02,.5,.5),.004,.3);passby(b,g=.55);put(b,shing(1.45,1700,12500,64,.44,seed=7),.05,.98);slam(b,g=.8);put(b,shing(1.2,2400,14000,48,.36,scrape=0,seed=8),HIT,.6);leave(b,.5,.4)
master('judgement-cut',room(b,.95,-12),-13.5)
b=canvas(1.5)                                              # Million Slashes: a flurry, left and right, into the hit
for i,t0 in enumerate((0,.046,.09,.13,.166)):
    p=(-1)**i*.75;f=1500+420*i;put(b,air(.06,[(0,f*2.8),(.06,f*.7)],[(0,0),(.007,1),(.022,.5),(.06,0)],bw=.55,pan=p),t0,.95+.08*i);put(b,mono2(shing(.2,2300+300*i,13000,22,.045,scrape=0,seed=20+i)[0],p),t0+.003,.42)
passby(b,g=.35,lo=400);slam(b,g=.95);put(b,shing(.95,2000,13000,50,.3,scrape=0,seed=31),HIT,.62);leave(b,.5,.45)
master('million-slashes',room(b,.8,-13),-13.5)
b=canvas(1.5)                                              # Rapid Slash: tears past you from far left to right
put(b,air(.42,[(0,320),(.15,1500),(.2,3400),(.27,900),(.42,300)],[(0,.05),(.12,.35),(.195,1.15),(.24,.55),(.42,0)],bw=.55,pan=[(0,-1),(.16,-.7),(.24,.8),(.42,1)]),0,1.05)
put(b,air(.36,[(0,3800),(.2,9500),(.27,4200),(.36,2600)],[(0,0),(.17,.5),(.2,1),(.25,.2),(.36,0)],bw=.45,pan=[(0,-1),(.17,-.7),(.24,.8),(.36,1)]),0,.6)
put(b,shing(.85,1900,12000,48,.26,glide=-.03,scrape=.05,seed=41),HIT-.02,.66);slam(b,g=.92);leave(b,.5,.45)
master('rapid-slash',room(b,.8,-13),-13.5)
b=canvas(1.4)                                              # All clips: a deck riffled out and slapped down
tt=0
for i in range(9):put(b,mono2(flick(30+i,.85+.045*i),-.7+.16*i),tt,.34+.03*i);tt+=.03-.0014*i
passby(b,g=.4,hi=2000);slam(b,g=.8);
for i in range(4):put(b,mono2(flick(50+i,1.2),(-1)**i*.5),HIT+.035+.028*i,.26-.05*i)
leave(b,.5,.4);master('clips',room(b,.55,-15),-15)
b=canvas(1.2)                                              # any other clip: tight cut
passby(b,g=.8);put(b,shing(.7,2100,12500,36,.19,scrape=.035,seed=61),HIT-.03,.5);slam(b,g=.72,chord=False);put(b,keys([59,66],.35,.07),HIT+.006,.2);leave(b,.5,.4)
master('clip',room(b,.55,-15),-15.5)
b=canvas(1.25)                                             # back: the same air, falling
put(b,air(.36,[(0,3600),(.2,900),(.36,280)],[(0,.1),(.07,.8),(.19,1),(.36,0)],bw=.65,pan=[(0,.8),(.36,-.6)]),0,.85);put(b,impact(.5,150,60,.07,.6,1.1),HIT,.72);put(b,keys([52,57,62],.35,.08,.7),HIT+.006,.22);leave(b,.5,.4,up=False,p=-.8)
master('back',room(b,.5,-15),-16.5)
# ---- the logo letters landing ----
for i in range(3):
    b=canvas(.3);put(b,impact(.2,210+26*i,92+9*i,.035,.5,.8),0,.8);put(b,flick(70+i,.7),0,.22);master(f'land{i+1}',room(b,.3,-16),-25)
# ---- controls ----
def click(name,m,up,l=-25.5):
    b=canvas(.3);put(b,flick(80+m,1.15),0,.85);t=T(.1);f=np.linspace(*((420,760) if up else (760,420)),len(t));put(b,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.02),.001,.34);put(b,keys([m],.2,.02,1.3),.002,.24);master(name,room(b,.2,-20),l)
click('tap',71,True);click('play',76,True);click('pause',64,False)
for i in range(3):
    b=canvas(.2);put(b,flick(90+i,1.25),0,.6);put(b,air(.09,[(0,5200),(.09,2600)],[(0,0),(.01,1),(.09,0)],bw=.5),0,.18);master(f'tile{i+1}',room(b,.18,-20),-29)
b=canvas(.9);put(b,keys([64,71,74],.5,.06),0,.5);put(b,keys([71,78,83],.6,.16),.085,.6);put(b,shing(.7,4200,13000,18,.25,scrape=0,seed=77),.085,.12);master('on',room(b,.6,-14),-20)
