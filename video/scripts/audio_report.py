import json
from pathlib import Path
def read(p):return json.loads(Path(p).read_text())
rows=read('src/config/timeline.json')
data=read('source/audio-timeline.json')
data['mix']=read('src/config/mix.json')
data['fps']=30
data['demoFrames']=[5850,8550]
data['intervals']='half-open, seconds unless specified'
for r,s in zip(rows,data['scenes'],strict=True):
    assert r['id']==s['id']
    s.update(start=r['start']/30,end=(r['start']+r['duration'])/30,demo=r['demo'],text=r['narration'],keys=[dict(frame=k['frame']+r['start'],label=k['label'],word=k['wordIndex']) for k in r['keys']])
    if not Path('public',s['sfx']).exists():s['sfx']=None
Path('output/audio-timeline.json').write_text(json.dumps(data,indent=2,ensure_ascii=False))
