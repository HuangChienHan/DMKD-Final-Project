import json, subprocess
from pathlib import Path

def check():
    e=json.load(open('src/config/demo-edl.json'))
    pos=0
    report=['# Demo 剪輯清單','時間以 Demo 開頭為零點。以下均為原錄影及原始文件。','## 警告',
      '- 兩次 Agent 查詢均為錄影中的 Scene Quick Query，文字較製作稿短。未補造輸入或回答。',
      '- 操作在 Command Center 以預填 Macro 執行。未拍到 Blank Mode 手動填寫，也沒有獨立網頁切至 Act 2 / 3 的動作。',
      '- 原始 VR 的後兩次網頁仍是初始狀態。S02、S05、S16、S22 在真實 VR 視窗合成相應進度的獨立網頁畫面，以 COMPOSITE 標識。這是剪輯，不能作為兩個系統即時同步的證明。',
      '- S10 Offshore Memo 特寫僅 4 秒，只適合比對三筆金額，全文請暫停。S15 分類階層僅 3 秒。S13 使用兩個原始 Agent 回覆截圖。',
      '- S07、S11 從關閉文件切回既有 ARGUS，沒有相應重開網頁的錄影。S17 保留 ACT 1 的真實推理操作，請勿當作已切換場景。',
      '- S04、S12、S13 的琥珀色與青綠色框為後製重點標記。']
    report.extend('- '+s['id']+' '+s['warning'] for s in e['shots'] if s.get('warning'))
    report+=['## 鏡頭','|ID|秒|模式|內容|','|---|---|---|---|']
    def clip(name,length):
        p=Path('public/demo',name+'.mp4')
        assert p.is_file(),f'Missing {p}. Run npm run conform.'
        v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_streams','-of','json',p]))['streams'][0]
        assert int(v['nb_frames'])==length and v['avg_frame_rate']=='30/1',name
    assert e['fps']==30 and e['masterIn']==5850
    for s in e['shots']:
        n=s['frames'];name=s['id']
        assert s['start']==pos and n>0,name
        report.append(f"|{name}|{pos/30:g}–{(pos+n)/30:g}|{s['mode']}|{s['title']}|")
        pos+=n
        if 'image' in s:
            assert Path('public',s['image']).is_file(),name
            for x,y,w,h in [s['box']]+s.get('strips',[]):assert 0<=x<x+w<=943 and 0<=y<y+h<=2000
        elif 'compare' in s:
            for j in range(2):assert Path(f'public/demo/{name}-{j}.png').is_file()
        else:
            assert sum(c[2] for c in s['cuts'])==n,name
            clip(name,n)
        last=-1
        for f,x,y,z in s['camera']:
            assert last<f<n and 0<=x<=2560 and 0<=y<=1500 and z>=1,name
            last=f
        for k in ('portal','paper','reopen'):
            if k not in s: continue
            p=s[k];assert 15<=p['frames']<=24 and 0<=p['at']<=n-p['frames'],name
            if k=='portal':clip(name+'-overlay',n-p['overlayAt'] if p['direction']=='in' else p['frames'])
    assert pos==2700 and len(e['shots'])==27
    Path('DEMO.md').write_text('\n'.join(report)+'\n')
    for warning in report:
        if warning.startswith('- '):print('WARNING',warning[2:])
    print('EDL OK: 27 shots / 2700 frames. See DEMO.md for capture and readability warnings.')
if __name__=='__main__':check()
