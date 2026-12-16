"""Check scene-level alignment and the extracted AAC against the master mix."""
import json,subprocess as sp,wave
from pathlib import Path
import numpy as np
R=12000
def decode(name,seconds):
    path='output/ARGUS_'+name+'.mp4'
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    stream=next(s for s in data['streams'] if s['codec_type']=='audio')
    print(name,stream['codec_name'],stream['duration'])
    assert abs(float(stream['duration'])-seconds)<.034
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',path,'-vn','-ac','1','-ar',str(R),'-f','f32le','-']),dtype='<f4')[:R*seconds]
def check(a,b):
    n=1<<(2*len(a)-1).bit_length()
    corr=np.fft.irfft(np.fft.rfft(a,n)*np.fft.rfft(b,n).conj(),n)
    k=int(np.argmax(corr))
    return round((k if k<n/2 else k-n)*1000/R,3),round(float(corr[k]/np.sqrt((a@a)*(b@b))),5)
master=decode('5min',300)
demo=decode('90sec',90)
report={}
for r in json.load(open('src/config/timeline.json')):
    start=r['start']*R//30
    with wave.open('public/'+r['audio']) as f:
        a=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')[::4].astype('float32')/32768
    report[r['id']]=check(master[start:start+len(a)],a)
for j in range(0,90,10):
    report['demo'+str(j)]=check(demo[j*R:(j+10)*R],master[(195+j)*R:(205+j)*R])
print(report)
Path('output/audio-audit.json').write_text(json.dumps({'fields':['lagMs','normalizedCorrelation'],'values':report},indent=2))
assert all(abs(lag)<34 and c>.90 for lag,c in report.values())
