import json,subprocess,sys,hashlib,math,re
from pathlib import Path
from caption_words import verbatim
aligned=json.load(open("source/aligned.json"))
rows=json.load(open('src/config/timeline.json'))
def probe(path):
 return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
from check_edl import check
check()
rubric=json.load(open('src/config/rubric.json'))
shots=json.load(open('src/config/demo-edl.json'))['shots']
assert sorted(s for group in rubric['demo'] for s in group['shots'])==sorted(s['id'] for s in shots)
assert set(rubric['slides'])=={r['id'] for r in rows if not r['demo']}
for label in [*rubric['slides'].values(),rubric['team'],*(g['label'] for g in rubric['demo'])]:
 assert label and not re.search(r'%|pts?\b|points?\b|分數|佔比',label,re.I),label
pos=0
media={}
report=['# ARGUS 素材與補錄表','S01 已擷取 P1–14。P4–12 採用 docs/presentation_assets 修訂原圖。S02 使用 ontology/protege_evidence 的 02、03、08。GitHub QR 來源 fig12a。','S03 使用 Test D 錄影第 7、12 秒的定格。S04–08 已使用兩段實錄與五張文件，差異及補錄項目見 DEMO.md。','D03、D07 均使用實錄中的同一個 Scene Quick Query。','S09 每段配音放 public/voiceover/ID.wav，配樂 public/music/ID.wav，選用音效 public/audio/ID.wav。以下路徑均相對 public。']
for r in rows:
 i=r['id'];n=r['duration']
 assert r['start']==pos and n>0 and r['demo']==(5850<=pos<8550),i
 assert r['keys'][0]['frame']==0 and r['keys'][0]['asset']==r['source'],i
 last=-1
 for k in r['keys']:
  assert last<k['frame']<n
  last=k['frame']
  if k['region']:
   x,y,w,h=k['region'];assert 0<=x<x+w<=500 and 0<=y<y+h<=234
  a=k['asset'];file=Path('public',a)
  if a=='edl:demo':
   assert r['demo']
   media[a]=2700
  elif a in ('text:outline','text:team'):
   assert k.get('outline' if a=='text:outline' else 'members')
   media[a]=n
  elif file.exists():
   media[a]=n
   if a.endswith('.mp4'):
    v=next(t for t in probe(file) if t['codec_type']=='video')
    assert float(v['duration'])*30>=n-last-.1,a
  else: assert r['demo'],a
 for a in [r['audio'],r['sfx'],r['music']]:
  file=Path('public',a)
  if file.exists():
   frames=math.ceil(float(probe(file)[0]['duration'])*30)
   assert 0<frames<=n,a
   media[a]=frames
 last=0
 assert r["subtitles"]==list(verbatim(r,aligned[i])), f"{i}: regenerate captions with python3 scripts/sync.py"
 for cue in r['subtitles']:
  assert last<=cue['from']<cue['to']<=n
  for lang in ('text','zh'):
   assert cue[lang].strip() and not re.search(r'。|(?<![0-9])\.|\.(?![0-9])|[\r\n]',cue[lang]),cue
  last=cue['to']
 assert len(r['subtitles'])==len(re.findall(r'[.!?](?= |$)',r['narration']))+sum('splitAtWord' in c for c in r['subtitles']),i
 report+=['## %s · %02d:%04.1f · %gs'%(i,pos//1800,pos/30%60,n/30),r['shot'],'',' / '.join(('已備 ' if a in media else '缺少 ')+a for a in (r['source'],r['audio'],r['sfx'],r['music']))]
 pos+=n
assert len(set(r['id'] for r in rows))==len(rows)
assert pos==9000 and sum(r['duration'] for r in rows if r['demo'])==2700
assert [r['start'] for r in rows if r['id'] in ['M05','M06','M08','M10','M12','D01','M13']]==[1200,1950,3150,4050,5100,5850,8550]
Path('src/config/media.json').write_text(json.dumps(media,indent=2))
Path('ASSETS.md').write_text('\n\n'.join(report))
print('Timeline OK. Demo audio scenes using EDL:',sum(r['source'] in media for r in rows if r['demo']),'/14')
if '--files' in sys.argv:
 for name,count in [('5min',9000),('90sec',2700)]:
  file='output/ARGUS_'+name+'.mp4'
  v=next(t for t in probe(file) if t['codec_type']=='video')
  assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),float(v['duration']))==('h264',1920,1080,'30/1',count,count/30)
  log=subprocess.run(['ffmpeg','-i',file,'-vf','scale=320:-2,blackframe=amount=99:threshold=20','-an','-f','null','-'],capture_output=True,check=True)
  assert b'pblack:' not in log.stderr
  print(file,count,'frames OK')
 def checksum(path,offset):
  cmd=['ffmpeg','-v','error','-ss',str(offset),'-i',path,'-frames:v','2700','-map','0:v:0','-pix_fmt','yuv420p','-f','rawvideo','-']
  with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
   digest=hashlib.file_digest(proc.stdout,'sha256')
   assert proc.wait()==0
   return digest.hexdigest()
 assert checksum('output/ARGUS_5min.mp4',195)==checksum('output/ARGUS_90sec.mp4',0)
 print('Identical decoded video, frames 5850–8549')
