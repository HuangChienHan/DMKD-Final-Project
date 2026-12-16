"""Contact sheet sampled from the actual master, including portal frames."""
from pathlib import Path
from PIL import Image, ImageDraw
import json,subprocess as sp,io
edl=json.load(open('src/config/demo-edl.json'))
marks=[]
for shot in edl['shots']:
    loc=[shot['frames']//2]
    if shot.get('portal'):
        p=shot['portal']
        loc=[p['overlayAt'],p['at']+p['frames']//2,p['at']+p['frames']-1]
    if shot['id'] in ['S03','S04','S08','S12','S17','S23']:
        loc=[shot['frames']//3,shot['frames']-13]
    for f in loc:marks.append((shot['id'],shot['start']+f))
sheet=Image.new('RGB',(1440,296*((len(marks)+2)//3)),'#08131f')
draw=ImageDraw.Draw(sheet)
for i,(sid,f) in enumerate(marks):
    buf=sp.check_output(['ffmpeg','-v','error','-ss',str((edl['masterIn']+f)/30),'-i','output/ARGUS_5min.mp4','-frames:v','1','-vf','scale=480:270','-f','image2pipe','-vcodec','png','-'])
    x,y=i%3*480,i//3*296
    sheet.paste(Image.open(io.BytesIO(buf)),(x,y))
    draw.text((x+12,y+275),f'{sid}    {f/30:.2f}s    frame {f}')
sheet.save('output/demo-review.jpg',quality=94)
sheet.thumbnail((792,2300))
sheet.save('output/demo-review-small.jpg',quality=93)
