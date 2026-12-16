"""Review every rubric header in the rendered master, including both M02 titles."""
import json
from pathlib import Path
import subprocess as sp
from PIL import Image

rows=json.loads(Path('src/config/timeline.json').read_text())
edl=json.loads(Path('src/config/demo-edl.json').read_text())
frames=[]
for r in rows:
    if r['demo']:continue
    if r['id']=='M02':
        frames.extend([r['start']+30,r['start']+r['keys'][1]['frame']+30])
    else:
        frames.append(r['start']+r['duration']//2)
frames.extend(edl['masterIn']+s['start']+s['frames']//2 for s in edl['shots'])
frames.sort()
expr='+'.join(f'eq(n\\,{i})' for i in frames)
cmd=['ffmpeg','-v','error','-i','output/ARGUS_5min.mp4','-an','-vf',f'select={expr},crop=1920:86:0:0','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
sheet=Image.new('RGB',(1440,68*len(frames)),'#07121c')
with sp.Popen(cmd,stdout=sp.PIPE) as proc:
    for i,f in enumerate(frames):
        img=Image.frombytes('RGB',(1920,86),proc.stdout.read(1920*86*3))
        demo=edl['masterIn']<=f<edl['masterIn']+2700
        y=20 if demo else 33
        # Label text should fit within the header and never spill into the right margin.
        assert img.crop((1570,y,1846,y+44)).getchannel('R').getextrema()[1]>200,f
        assert img.crop((1852,y,1920,y+44)).getchannel('R').getextrema()[1]<155,f
        sheet.paste(img.resize((1440,64),Image.Resampling.LANCZOS),(0,i*68))
    assert proc.wait()==0
sheet.save('output/rubric-review.jpg',quality=95,subsampling=0)
print(len(frames),'rubric headers sampled')
