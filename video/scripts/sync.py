"""Map word onsets to shot changes and sentence-aligned captions."""
import json,re
from caption_words import verbatim
from pathlib import Path
def load(p):return json.loads(Path(p).read_text())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2))
path='src/config/timeline.json'
rows=load(path)
aligned=load('source/aligned.json')
# Each index refers to a corrected word in source/aligned.json
anchors={'M02':[0,6],'M03':[0,9],'M04':[0,5,7,10],'M05':[0,21,27],
'M06':[0,6,10,13,18,23],'M07':[0,17,22,29,32,36],'M08':[0,11,18,21],
'M09':[0,4,7,10,21],'M10':[0,14,21,31],'M12':[0,13,19,23]}
for r in rows:
    sid=r['id'];w=aligned[sid];keys=r['keys']
    def frame(i):return round(w[i]['start']*30)
    def detail(label,box=None,z=1):
        return dict(asset=r['source'],label=label,zoom=z,region=box,camera=[box[0]+box[2]/2,box[1]+box[3]/2] if box else [250,117])
    if sid=='M04':keys[:]=[keys[0],keys[1],next(k for k in keys if k['label']=='Graph ML'),detail('Investigation workflow')]
    if sid=='M06':
        keys[:]=[keys[0],next(k for k in keys if k['label']=='Jurisdiction'),next(k for k in keys if k['label']=='ShellCompany'),next(k for k in keys if k['label']=='registeredIn'),detail('HighRiskShellEntity',[18,164,201,36],2),detail('Synthetic assumptions',[9,205,482,21])]
    if sid=='M08':
        keys[:]=keys[:3]+[detail('Transaction paths')]
        keys[1]['trace']=['M512.61 105.44 H535.94','M691.63 189.15 H568.97','M499.73 214.44 V240.91','M636.39 268.43 H568.97']
        keys[3]['trace']=['M219.66 162.54 H257.28','M434.39 189.15 H382.49']
    if sid=='M12':
        keys[:]=keys[:2]+[detail('190 communities   /   Q = 0.7555',[174,9,317,40],1.48),detail('Latvia   /   3 of 5',[9,189,482,38])]
    for k,n in zip(keys,anchors.get(sid,[0]),strict=True):
        k['frame']=max(0,frame(n)-9)
        k['wordIndex']=n
    r['subtitles']=list(verbatim(r,w))
    r['speechFrames']=round(w[-1]['end']*30)
    r['graphCue']=frame({'M01':3,'D03':3,'D05':8,'D07':7,'D09':3,'D12':3}.get(sid,0))
save(path,rows)
for demo in [False,True]:
    data=dict(fps=30,units='seconds',method='Whisper base DTW on edited scene WAVs',words=[],sentences=[],captions=[])
    for r in rows:
        if demo and not r['demo']:continue
        offset=r['start']-(5850 if demo else 0)
        sid=r['id'];sentence=[]
        for w in aligned[sid]:
            item=dict(scene=sid,text=w['word'],start=round(offset/30+w['start'],4),end=round(offset/30+w['end'],4))
            assert item['end']>item['start'],item
            data['words'].append(item);sentence.append(item)
            if re.search(r'[.?!]$',w['word']):
                data['sentences'].append(dict(scene=sid,text=' '.join(t['text'] for t in sentence),start=sentence[0]['start'],end=item['end']))
                sentence=[]
        assert not sentence
        for c in r['subtitles']:
            data['captions'].append(dict(scene=sid,text=c['text'],start=round((offset+c['from'])/30,4),end=round((offset+c['to'])/30,4)))
    save('output/ARGUS_'+('90sec' if demo else '5min')+'.en.json',data)
