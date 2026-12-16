"""Deterministic stereo synthesis helpers and editorial accents."""
import json, wave
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/'music-config.json').read_text())
R=cfg['rate']
out=ROOT/'output/music'
out.mkdir(exist_ok=True,parents=True)

def clock(d):
    return np.arange(round(d*R))/R

def hz(note):
    return 440*2**((note-69)/12)

def pan(x,p):
    return x[:,None]*np.sqrt([1-p,1+p])

def fade(x):
    return np.sin(np.clip(x,0,1)*np.pi/2)**2

def adsr(t,a,d,s,r):
    return fade(t/a)*(1-(1-s)*fade((t-a)/d))*fade((t[-1]-t)/r)

def band(x,low,high):
    f=np.fft.rfftfreq(len(x),1/R)
    filt=(1+(low/np.maximum(f,.01))**6)**-.5*(1+(f/high)**8)**-.5
    return np.fft.irfft(np.fft.rfft(x)*filt,n=len(x))

def air(rng,t,low,high):
    x=band(rng.standard_normal(len(t)),low,high)
    return x/max(1e-8,x.std())

def write(path,x):
    path.parent.mkdir(exist_ok=True,parents=True)
    assert x.ndim==2 and x.shape[1]==2 and np.max(abs(x))<1,path
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,R,0,'NONE','NONE'))
        w.writeframes(np.rint(x*32767).astype('<i2').tobytes())

def room(x,rng,wet):
    # Decorrelated, exponentially damped early reflections and diffuse tail.
    y=x.copy()
    for ch in (0,1):
        mono=x[:,ch]*.7+x[:,1-ch]*.3
        ir=np.zeros(round(.86*R))
        n=rng.integers(round(.019*R),len(ir),2400)
        ir[n]=rng.normal(size=len(n))*np.exp(-n/(R*.166))
        ir=band(ir,155,4200)
        ir/=np.linalg.norm(ir)
        size=1 << (len(x)+len(ir)-1).bit_length()
        y[:,ch]+=wet*np.fft.irfft(np.fft.rfft(mono,size)*np.fft.rfft(ir,size),size)[:len(x)]
    return y

def generate():
    fx={}
    for i,(name,(dur,notes,step,decay,noise)) in enumerate(cfg['sounds'].items()):
        rng=np.random.default_rng(cfg['seed']+100+i)
        t=clock(dur)
        swell=name in ('portal-open','global-reveal')
        env=adsr(t,.24 if swell else .002,.15,.35,min(.32,dur*.42))
        x=pan(air(rng,t,300,2250)*noise*env*np.exp(-t/decay),0)
        for j,n in enumerate(notes):
            u=np.maximum(0,t-step*j)
            ph=2*np.pi*hz(n)*u+.43*np.sin(2*np.pi*hz(n)*2.01*u)*np.exp(-u*19)
            tone=np.sin(ph)+.16*np.sin(2.006*ph)*np.exp(-u*10)
            x+=pan(tone*fade(u/(.082 if swell else .006))*np.exp(-u/decay),-.29+.58*j/(len(notes)-1))
        x=room(x,rng,.16)*fade((t[-1]-t)/min(.32,.3*dur))[:,None]
        fx[name]=x*.67/np.max(abs(x))
        write(out/(name+'.wav'),fx[name])
    return fx

if __name__=='__main__':
    generate()
