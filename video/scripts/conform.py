"""Conform real source ranges to exact frame counts. Never write into src."""
import json,subprocess as sp,sys,hashlib
from pathlib import Path
edl=json.load(open('src/config/demo-edl.json'))
out=Path('public/demo')
out.mkdir(parents=True,exist_ok=True)
def run(*args):
    sp.run(['ffmpeg','-v','error','-y',*args],check=True)
def conform(name,cuts,source):
    inputs=[];filters=[];n=0
    for j,(a,b,length,*override) in enumerate(cuts):
        assert b>=a and length>0
        file=edl['sources'][override[0] if override else source]
        inputs+=['-ss',str(a),'-t',str(max(.12,b-a)),'-i',file]
        speed=(b-a)*30/length
        edit=f'setpts=(PTS-STARTPTS)/{speed}' if speed else 'trim=end_frame=1,setpts=PTS-STARTPTS'
        filters.append(f'[{j}:v]{edit},fps=30,tpad=stop_mode=clone:stop_duration=12,trim=end_frame={length},setpts=N/(30*TB)[p{j}]')
        n+=length
    filters.append(''.join(f'[p{j}]' for j in range(len(cuts)))+f'concat=n={len(cuts)}:v=1:a=0[v]')
    target=out/(name+'.mp4')
    run(*inputs,'-filter_complex',';'.join(filters),'-map','[v]','-an','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p','-g','30','-r','30',str(target))
    count=int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',target]))
    assert count==n,(target,count,n)
    print(name,n,flush=True)
for s in edl['shots']:
    name=s['id']
    if sys.argv[1:] and name not in sys.argv[1:]:continue
    if 'compare' in s:
        for j,c in enumerate(s['compare']):
            run('-ss',str(c['time']),'-i',edl['sources']['web'],'-frames:v','1',str(out/f'{name}-{j}.png'))
    elif s['cuts']:conform(name,s['cuts'],'vr' if s['mode']=='ImmersiveView' else 'web')
    if 'portal' in s:
        p=s['portal']
        conform(name+'-overlay',[[*p['source'],s['frames']-p['overlayAt'] if p['direction']=='in' else p['frames']]],'web')
