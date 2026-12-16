"""Check opening frames and English subtitle contrast in the finished cut."""
import json,subprocess as sp
from PIL import Image
import io
from pathlib import Path
e=json.load(open('src/config/demo-edl.json'))
out=Image.new("RGB",(3*640,360*3))
n=0
for s in e['shots']:
    p=s.get('portal')
    if not p or p['direction']!='in':continue
    for j,i in enumerate([p['overlayAt'],p['at']+p['frames']//2,s['frames']-1]):
        frame=e['masterIn']+s['start']+i
        img=Image.open(io.BytesIO(sp.check_output(['ffmpeg','-v','error','-ss',str(frame/30),'-i','output/ARGUS_5min.mp4','-frames:v','1','-f','image2pipe','-vcodec','png','-'])))
        lum=img.convert('L')
        center=lum.crop((700,330,1220,650))
        assert sum(center.histogram()[220:])/(520*320)<.1,('white flash',frame)
        out.paste(img.resize((640,360)),(j*640,n*360))
        text=lum.crop((72,920,1848,1060)).getextrema()
        cues=json.load(open('output/ARGUS_90sec.en.json'))['captions']
        if any(c['start']<=(frame-e['masterIn'])/30<c['end'] for c in cues):
            assert text[1]>190,('subtitle contrast',frame)
        print(s['id'],frame,text)
    n+=1
assert n==3
out.save('output/portals.jpg',quality=93)
