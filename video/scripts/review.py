"""Sample each camera cue and both sides of the demo edit."""
import json, subprocess,io
from PIL import Image,ImageDraw
rows=json.load(open('src/config/timeline.json'))
frames={0,5849,5850,8549,8550,8999}
for r in rows:
 for k in r['keys']:
  frames.add(r['start']+min(k['frame']+40,r['duration']-1))
frames=sorted(frames)
sheet=Image.new('RGB',(1440,227*((len(frames)+3)//4)))
draw=ImageDraw.Draw(sheet)
for i,f in enumerate(frames):
 data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(f/30),'-i','output/ARGUS_5min.mp4','-frames:v','1','-vf','scale=360:202','-f','image2pipe','-vcodec','png','-'])
 x,y=i%4*360,i//4*227
 sheet.paste(Image.open(io.BytesIO(data)),(x,y))
 draw.text((x+6,y+204),str(f))
sheet.save('output/review.jpg',quality=94)
