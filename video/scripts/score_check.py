"""Verify score slices and build the PCM reference from Remotion's source tracks."""
import json, wave, subprocess as sp
from pathlib import Path
import numpy as np

out=Path('output/music')
R=48000
def read(path):
    with wave.open(str(path)) as w:
        assert w.getframerate()==R and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())

def write(path,x):
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,R,0,'NONE','NONE'))
        w.writeframes(x.astype('<i2').tobytes())

cfg=json.loads(Path('music-config.json').read_text())
mix=json.loads(Path('src/config/mix.json').read_text())
rows=json.loads(Path('src/config/timeline.json').read_text())
master=read(out/'argus-master-bgm.wav')
assert master.shape==(300*R,2)
for name,a,b in [('research',0,105),('analysis',105,195),('demo',195,285),('conclusion',285,300)]:
    part=read(out/f'argus-{name}-bgm.wav')
    assert np.array_equal(master[a*R:b*R],part)
    assert not part[[0,-1]].any()
    print(name,b-a,'seconds, sample-identical')
for name in [*cfg['layers'],*cfg['sounds']]:
    x=read(out/(name+'.wav'))
    assert x.shape[1]==2 and np.max(np.abs(x.astype(np.int32)))<32767 and x.any()
    if name in cfg['layers']: assert x.shape==master.shape
    assert not x[[0,-1]].any(),name

pcm=np.zeros_like(master)
fx=np.zeros_like(master)
for r in rows:
    start=r['start']*R//30
    size=r['duration']*R//30
    buffer=np.zeros((size,2))
    for key,group in [('audio','voice'),('sfx','effects'),('music','music')]:
        x=read(Path('public')/r[key])
        if key!='audio': assert x.shape==buffer.shape
        if key=='sfx':fx[start:start+size]=x
        buffer[:len(x)]+=x*mix[group]
    buffer*=mix['trim']
    assert abs(buffer).max()<32767
    pcm[start:start+size]=np.rint(buffer)
assert not fx[-1].any()
for e in json.loads((out/'music-cues.json').read_text())['events']:
    a=round(e['seconds']*R)
    assert fx[a:a+R//30].any(),e
    assert abs(a-e['frame']*1600)<=801
write(out/'argus-master-mix.wav',pcm)
write(out/'argus-demo-mix.wav',pcm[195*R:285*R])
write(out/'argus-master-effects.wav',fx)
for file in sorted(out.glob('*.wav')):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams'][0]
    assert (data['codec_name'],data['sample_rate'],data['channels'])==('pcm_s16le','48000',2)
print('Stereo 48 kHz PCM16 verified. All cue onsets and fades OK.')
