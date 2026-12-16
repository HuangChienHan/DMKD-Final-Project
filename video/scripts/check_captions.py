"""Check sentence integrity, shared cues and both rendered text rows."""
import json, re, subprocess, sys
from pathlib import Path
from caption_words import normalize_transcript, verbatim

def cues(name):
    return json.loads(Path('output/ARGUS_'+name+'.bilingual.json').read_text())['cues']

master=cues('5min')
demo=cues('90sec')
assert demo==[
    {**c,'from':c['from']-5850,'to':c['to']-5850}
    for c in master if 5850<=c['from']<8550]
sentences=json.loads(Path('output/ARGUS_5min.en.json').read_text())['sentences']
rows=json.loads(Path('src/config/timeline.json').read_text())
aligned=json.loads(Path('source/aligned.json').read_text())
assert len(master)==len(sentences)+sum('splitAtWord' in cue for r in rows for cue in r['subtitles'])
segments=json.loads(Path('source/Text to Speech.json').read_text())['segments']
raw=''.join(w['word'] for s in segments for w in s['words']).strip()
assert normalize_transcript(raw).split()==' '.join(r['narration'] for r in rows).split(), 'Recording transcript differs'
for name,track in [('5min',master),('90sec',demo)]:
    for lang in ['en','zh-TW','bilingual']:
        blocks=Path(f'output/ARGUS_{name}.{lang}.srt').read_text().strip().split('\n\n')
        for block,c in zip(blocks,track,strict=True):
            lines=block.splitlines()
            assert lines[2:]==({'en':[c['en']],'zh-TW':[c['zh']],'bilingual':[c['en'],c['zh']]})[lang]
    en=json.loads(Path(f'output/ARGUS_{name}.en.json').read_text())['captions']
    for e,c in zip(en,track,strict=True):
        assert e['text']==c['en'] and round(30*e['start'])==c['from'] and round(30*e['end'])==c['to']
for row in rows:
    assert row['subtitles']==list(verbatim(row,aligned[row['id']]))
    actual=' '.join(c['en'] for c in master if c['scene']==row['id'])
    assert actual==re.sub(r'\.(?= |$)','',row['narration']),row['id']
for s in sentences:
    assert any(c['scene']==s['scene'] and abs(c['from']/30-s['start'])<=1/30 for c in master)
for c in master:
    r=next(row for row in rows if row['id']==c['scene'])
    origin=next(t for t in r['subtitles'] if t['from']==c['from']-r['start'])
    if 'splitAtWord' in origin:
        assert origin['from']==round(30*aligned[r['id']][origin['splitAtWord']]['start'])
    assert c['en']==origin['text'] and c['zh']==origin['zh']
    for lang in ('en','zh'):
        assert c[lang] and not re.search(r'。|(?<!\d)\.|\.(?!\d)|[\r\n]',c[lang])
print(len(master),'master cues and',len(demo),'demo cues verified')
if '--files' not in sys.argv: sys.exit()
from PIL import Image
frames=[(c['from']+c['to'])//2 for c in master]
expr='+'.join('eq(n\\,'+str(i)+')' for i in frames)
cmd=['ffmpeg','-v','error','-i','output/ARGUS_5min.mp4','-an','-vf',f'select={expr},crop=1920:164:0:916','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
sheet=Image.new('RGB',(960,82*len(demo)))
margin=1920
with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
    j=0
    for c in master:
        img=Image.frombytes('RGB',(1920,164),proc.stdout.read(1920*164*3))
        mask=img.convert('L').point(lambda p:255 if p>150 else 0)
        for y in (0,72):
            box=mask.crop((0,y,1920,y+72)).getbbox()
            assert box and box[1]>0 and box[3]<72 and box[0]>=72 and box[2]<=1848,(c,box)
            margin=min(margin,box[0],1920-box[2])
        if c['scene'].startswith('D'):
            sheet.paste(img.resize((960,82)),(0,82*j))
            j+=1
    assert proc.wait()==0
print('All sampled English and Chinese rows inside safe area. Minimum horizontal margin:',margin)
sheet.save('output/demo-subtitles.jpg',quality=95)
