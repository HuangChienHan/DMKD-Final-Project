"""Build edited scene WAVs from one ElevenLabs take. Never trim spoken samples."""
import json,re,subprocess as sp
from pathlib import Path
import numpy as np
src='src/Dubbing.mp3'
def probe(file):
    return float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(file)]))
def save(path,data):
    Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False))
timeline='src/config/timeline.json'
rows=json.load(open(timeline))
asr=[w for s in json.load(open('source/Text to Speech.json'))['segments'] for w in s['words']]
starts=[0,21,33,57,76,121,159,200,228,264,305,331,381,391,399,412,425,441,449,473,479,490,499,507,519,524,529,len(asr)]
seconds=[10.5,7,11.5,11,25,18.5,21.5,13.5,16.5,22,13,25,6.5,5,7.5,7,9,5,12,4,7.5,4.5,4.5,10,4,3.5,15]
from caption_words import normalize_transcript
rate=48000
raw=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',src,'-ar',str(rate),'-ac','1','-f','f32le','-']),dtype='<f4')
log=sp.run(['ffmpeg','-i',src,'-af','silencedetect=n=-42dB:d=0.24','-f','null','-'],capture_output=True,text=True,check=True).stderr
gaps=list(zip(*[list(map(float,re.findall('silence_'+t+r': ([.0-9]+)',log))) for t in ('start','end')]))
bounds=[1,2,3,5,9,11,15,17,20,24,26,32,34,35,36,37,39,40,43,44,45,46,47,48,49,50]
assert len(gaps)==54 and all(abs(asr[i]['start']-gaps[b][1])<1 for i,b in zip(starts[1:],bounds))
meta=dict(source=src,sourceSeconds=probe(src),sampleRate=rate,scenes=[])
pos=0
Path('public/voiceover').mkdir(exist_ok=True,parents=True)
for j,(r,dur) in enumerate(zip(rows,seconds,strict=True)):
    text=''.join(w['word'] for w in asr[starts[j]:starts[j+1]]).strip()
    text=normalize_transcript(text)
    lo,hi=([-1]+bounds)[j],(bounds+[len(gaps)])[j]
    start=max(0,gaps[lo][1]-.11) if lo>=0 else 0
    end=gaps[hi][0]+.14 if hi<len(gaps) else len(raw)/rate
    cuts=[]
    if end-start>dur-.08:
        for a,b in gaps[lo+1:hi]:
            if b-a>.32:
                cuts.append((a+.15,b-.13))
    clip=np.concatenate([raw[round(a*rate):round(b*rate)] for a,b in zip([start]+[y for x,y in cuts],[x for x,y in cuts]+[end])]).copy()
    clip[:240]*=np.linspace(0,1,240)
    clip[-240:]*=np.linspace(1,0,240)
    speed=max(1,len(clip)/rate/(dur-.08))
    out='public/'+r['audio']
    for attempt in range(5):
        filt='atempo=%.8f'%speed if speed>1 else 'anull'
        sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','1','-i','-','-af',filt,'-c:a','pcm_s16le',out],input=clip.tobytes(),check=True)
        length=probe(out)
        if length<=dur-.025: break
        speed*=1.006
    assert length<=dur and speed<1.3
    r.update(start=pos,duration=round(dur*30),narration=text,music='music/'+r['id']+'.wav')
    meta['scenes'].append(dict(id=r['id'],sourceIn=start,sourceOut=end,removedPauses=cuts,tempo=speed,seconds=length,startFrame=pos,slotFrames=r['duration'],voice=r['audio'],music=r['music'],sfx=r['sfx']))
    pos+=r['duration']
    print(r['id'],round(speed,3),round(length,3),text)
assert pos==9000
save(timeline,rows)
save('source/audio-timeline.json',meta)
