"""Proof frames from the rendered master, including both sides of the agent comparison."""
from PIL import Image
import io, subprocess
frames=[4780,4865,4970,6240,6340,7205,7250,7300,7350]
sheet=Image.new('RGB',(2880,1620))
for i,frame in enumerate(frames):
    buf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(frame/30),'-i','output/ARGUS_5min.mp4','-frames:v','1','-vf','scale=960:540','-f','image2pipe','-vcodec','png','-'])
    sheet.paste(Image.open(io.BytesIO(buf)),(960*(i%3),540*(i//3)))
sheet.save('output/answer-review.jpg',quality=96)
