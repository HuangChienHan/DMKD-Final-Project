"""ARGUS score C. Four movements, one sample-aligned master."""
import json,re,subprocess,wave
import numpy as np
from generate_sound_effects import ROOT,cfg,R,out,clock,hz,pan,fade,adsr,band,air,room,write,generate

def load(path):
    return json.loads((ROOT/path).read_text())

timeline=load('src/config/timeline.json')
edl=load('src/config/demo-edl.json')
words=load('source/aligned.json')
fps=edl['fps']
beat=60/cfg['bpm']

def section(name,first,at,lufs,chords,energy,end):
    global rows,start,dur,N,rng,harmony
    rows=[r for r in timeline if at*fps<=r['start']<end*fps]
    start=rows[0]['start']
    assert start==at*fps and rows[0]['id']==first and rows[-1]['start']+rows[-1]['duration']==end*fps
    dur=end-at
    N=round(dur*R)
    rng=np.random.default_rng(cfg['seed']+start)
    harmony=[(i*5,n,[m+cfg['tonicMidi']-38 for m in cfg['chords'][n]],e/100)
             for i,(n,e) in enumerate(zip(chords.split(),energy,strict=True))]
    assert len(harmony)*5==dur

def empty():
    return np.zeros((N,2),np.float32)

def add(x,offset,y):
    j=round(R*offset)
    a=max(-j,0)
    b=min(len(y),N-j)
    if b>a:x[j+a:j+b]+=y[a:b]

def level(x):
    log=subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(R),'-ac','2','-i','-','-af','ebur128=peak=true:framelog=verbose','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode()
    return dict(LUFS=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1]),truePeak=float(re.findall(r'Peak:\s+([-\d.]+) dBFS',log)[-1]))

def phrase_time(src,anchor):
    if src.startswith('S'):
        shot=next(s for s in edl['shots'] if s['id']==src)
        j=shot['portal'][anchor] if isinstance(anchor,str) else anchor
        assert 0<=j<shot['frames']
        return (edl['masterIn']+shot['start']+j-start)/fps
    r=next(r for r in rows if r['id']==src)
    return (r['start']-start)/fps+next(w['start'] for w in words[src] if w['word']==anchor)

def narration():
    voice=empty()
    # 10 ms sidechain detector, constrained to aligned spoken spans.
    active=np.zeros(round(dur*100))
    for r in rows:
        off=(r['start']-start)/fps
        with wave.open(str(ROOT/'public'/r['audio'])) as w:
            assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(R,1,2)
            add(voice,off,np.frombuffer(w.readframes(w.getnframes()),'<i2')[:,None]/32768)
        for w in words[r['id']]:
            active[int((off+w['start'])*100):round((off+w['end'])*100)+1]=1
    rms=np.sqrt(np.mean(voice[:,0].reshape(len(active),-1)**2,axis=1))
    d=cfg['duck']
    target=np.clip((rms-.004)/.026,0,1)*active
    look=round(d['lookahead']*100)
    target=np.lib.stride_tricks.sliding_window_view(np.pad(target,(0,look)),look+1).max(axis=1)
    target[-1]=0
    state=0
    for i,v in enumerate(target):
        tau=d['attack'] if v>state else d['release']
        state+=(v-state)*(1-np.exp(-.01/tau))
        active[i]=state
    return voice,10**(-d['depthDB']/20*np.interp(np.arange(N)*100/R,np.arange(len(active)),active))

def mallet(t,n):
    p=2*np.pi*hz(n)*t
    return (np.sin(p+.55*np.exp(-15*t)*np.sin(2.001*p))+.13*np.sin(3.012*p)*np.exp(-9*t))*fade(t/.012)*np.exp(-4.8*t)*fade((t[-1]-t)/.18)

def compose(cues,name):
    tracks={k:empty() for k in cfg['layers']}
    cross=cfg['crossfadeSeconds']
    for i,(a,label,notes,drive) in enumerate(harmony):
        b=harmony[i+1][0] if i+1<len(harmony) else dur
        t=clock(b-a+cross)
        for j,n in enumerate(notes[1:]):
            ph=2*np.pi*hz(n)*t
            for k in (-1,1):
                p=ph*2**(k*(3.4+j*.76)/1200)+.22*np.sin((.65+.19*j)*t)+rng.uniform(0,6.28)
                osc=np.sin(p)+.24*np.sin(p*2)+.09*np.sin(p*3)
                env=adsr(t,cross,1.24,.78,cross)*(.86+.14*np.cos(1.3*t+j))
                add(tracks['pad'],a-cross/2,pan(band(osc,82,840+drive*390)*env*.21,k*.57))
        for ch in (-1,1):
            hiss=air(rng,t,710,2300+drive*870)
            add(tracks['texture'],a-cross/2,pan(hiss*adsr(t,cross,2,.52,cross)*(.34+.22*np.sin(t*2.1+ch)),ch*.93))
        # Two bars in 4/4 at 96 BPM. Displace the pickup by one sixteenth.
        quiet=drive<.46
        strong=drive>=.72
        pattern=[2,4,3,1,2,3,4,1] if i%3 else [3,2,4,3,1,4,2,3]
        arpsteps=[0,6,12,18,24,28] if not strong else [0,3,6,10,12,15,18,22,24,27,30]
        if quiet:arpsteps=[0,12,24]
        if name=='demo' and i==2:arpsteps=[0]
        if i==len(harmony)-1 and name in ('demo','conclusion'):arpsteps=[0,6]
        for step in range(round(4*(b-a)/beat)):
            pos=a+step*beat/4
            if step in ([0,16] if quiet else ([0,6,11,16,22,27,30] if strong else [0,6,16,26])):
                u=clock(.56)
                p=2*np.pi*hz(notes[0]+(12 if step in (11,27) else 0))*u+.34*np.sin(15*u)
                bass=(np.sin(p)+.3*np.sin(2*p)+.11*np.sin(3*p))*adsr(u,.014,.18,.14,.26)
                add(tracks['bass'],pos,pan(bass*(.34+drive*.64)*(1 if step%16==0 else .61),0))
            if step in arpsteps:
                idx=arpsteps.index(step)
                n=notes[pattern[idx%8]]+(12 if idx%4==1 else 0)
                tone=mallet(clock(1.2),n)*drive*rng.uniform(.68,1)
                add(tracks['arp'],pos+rng.uniform(.003,.014),pan(tone,.55*(-1)**idx))
            if not quiet:
                u=clock(.31)
                if step in ([0,10,16,22,28] if strong else [0,16]):
                    hit=np.sin(2*np.pi*(53*u+2.12*(1-np.exp(-39*u))))*np.exp(-17*u)
                elif step in [8,24]:
                    hit=(.3*air(rng,u,470,1900)+.32*np.sin(2*np.pi*192*u))*np.exp(-34*u)
                elif step%4==2 or (strong and step in [7,15,29]):
                    hit=.29*air(rng,u,1700,4500)*np.exp(-57*u)
                else:continue
                add(tracks['percussion'],pos+.004,pan(hit*fade(u/.002)*fade((u[-1]-u)/.05)*drive,.24*np.sin(step)))
    for key in cfg['rises']:
        if key not in cues:continue
        u=clock(2.4)
        sweep=air(rng,u,365,1780)*.32+np.sin(2*np.pi*220*u+.18*np.sin(u*4))*.47
        add(tracks['rise'],cues[key]-2.18,pan(sweep*adsr(u,2.16,.12,.62,.22),.21))
    for key in cfg['resolutions']:
      if key not in cues:continue
      for j,n in enumerate([57,64,69,74]):
        add(tracks['resolution'],cues[key]+.14+j*beat/2,pan(mallet(clock(2.6)*.5,n+12)*.51,(j-1.5)*.32))
    for k in ['arp','resolution']:
        x=tracks[k]
        for j in (1,2):
            add(x,j*.75*beat,x[:,::-1].copy()*.22**j)
    t=clock(dur)
    edge=(fade(t/cfg['fadeIn'])*fade((t[-1]-t)/cfg['fadeSeconds']))[:,None]
    for k,x in tracks.items():
        if k in ['arp','pad','resolution','rise']:x=room(x,rng,.22 if k!='pad' else .125)
        tracks[k]=x*cfg['layers'][k]*edge
    return tracks

def render():
    bank=generate()
    mix=cfg['mix']
    info={'sections':{},'events':[],'mix':mix}
    peaks=[]
    bounds=list(cfg['sections'].values())
    parts={}
    for idx,(name,args) in enumerate(cfg['sections'].items()):
        section(name,*args,bounds[idx+1][1] if idx+1<len(bounds) else 300)
        voice,duck=narration()
        fx=empty()
        cues={}
        for key,sound,src,anchor,gain in cfg['cues']:
            if src.startswith('S') and name!='demo':continue
            if not src.startswith('S') and src not in [r['id'] for r in rows]:continue
            t=phrase_time(src,anchor)
            cues[key]=t
            assert 0<=t<dur
            add(fx,t,bank[sound]*gain)
            info['events'].append(dict(id=key,sound=sound,source=src,anchor=anchor,seconds=round(t+start/fps,6),frame=start+round(t*fps)))
        # Shorten only an effect tail that would extend past the cut.
        tail=clock(cfg['effectTailFade'])
        fx[-len(tail):]*=fade(1-tail[:,None]/tail[-1])
        tracks=compose(cues,name)
        score=sum(tracks.values())
        target=args[2]
        gain=10**((target-level(score)['LUFS'])/20)
        score=.93*np.tanh(gain*score/.93)
        score*=min(.94/abs(score).max(),10**((target-level(score)['LUFS'])/20))
        write(out/f'argus-{name}-bgm.wav',score)
        for k,x in tracks.items():
            # Keep one full-length PCM file per instrument, in timeline order.
            path=out/(k+'.pcm')
            with path.open('wb' if idx==0 else 'ab') as f:
                assert np.max(abs(x))<1
                f.write(np.rint(x*32767).astype('<i2').tobytes())
        del tracks,x
        bed=score*duck[:,None]
        for r in rows:
            a=(r['start']-start)*R//fps
            b=a+r['duration']*R//fps
            write(ROOT/'public'/r['music'],bed[a:b])
            write(ROOT/'public'/r['sfx'],fx[a:b])
        combined=voice*mix['voice']+bed*mix['music']+fx*mix['effects']
        report={k:level(v) for k,v in [('score',score),('voice',voice),('duckedBed',bed*mix['music']),('mix',combined)]}
        print(name,report,flush=True)
        peaks.append(report['mix']['truePeak'])
        info['sections'][name]=dict(at=start/fps,duration=dur,levelsBeforeTrim=report)
        parts[name]=out/f'argus-{name}-bgm.wav'
        del voice,duck,bed,combined,score,fx
    assert len(info['events'])==len(cfg['cues'])
    for k in [*cfg['layers'],'argus-master-bgm']:
        with wave.open(str(out/(k+'.wav')),'wb') as w:
            w.setparams((2,2,R,0,'NONE','NONE'))
            if k=='argus-master-bgm':
                for part in parts.values():
                    with wave.open(str(part)) as v:w.writeframes(v.readframes(v.getnframes()))
            else:
                raw=out/(k+'.pcm')
                w.writeframes(raw.read_bytes())
                raw.unlink()
            assert w.getnframes()==300*R
    trim=min(1,10**((-1.8-max(peaks))/20))
    info['trim']=trim
    (ROOT/'src/config/mix.json').write_text(json.dumps(dict(**mix,trim=trim),indent=2))
    (out/'music-cues.json').write_text(json.dumps(info,indent=2))

if __name__=='__main__':
    render()
