#!/usr/bin/env python3
"""Downbeat by majority of 3 measures (beat-change votes, bar-level novelty, first sound) + vocal level classes.
Run after fix_grid.py (which fixed the onset bias and wrote key/camelot/ID3)."""
import json, os, numpy as np, soundfile as sf
from collections import Counter
H=os.path.expanduser('~'); S=f'{H}/workspace/hamayuki-stems'; OUT=f'{H}/workspace/pacifica-dance/hamayuki/stems'; P=['drums','bass','other','vocals']; SR=44100
D=json.load(open(f'{OUT}/tracks.json'))
for t in D['tracks']:
    X={p:sf.read(f'{S}/{t["slug"]}/{p}.wav',dtype='float32',always_2d=True)[0].mean(1) for p in P}
    beat=60/t['bpm']; fb0=t.get('fb_onset', t['first_bar']-t['downbeat_shift_beats']*beat); t['fb_onset']=round(fb0,4)
    dur=len(X['drums'])/SR; sc=[]
    for ph in range(4):
        st=fb0+ph*beat
        while st-4*beat>0: st-=4*beat
        while st<0: st+=4*beat
        nb=int((dur-st)/(4*beat))
        F=np.array([[max(-60,20*np.log10(np.sqrt(np.mean(X[p][int((st+b*4*beat)*SR):int((st+(b+1)*4*beat)*SR)]**2))+1e-9)) for p in P] for b in range(nb)])
        sc.append(np.sort(np.abs(np.diff(F,axis=0)).sum(1))[-10:].mean())
    bn=int(np.argmax(sc))
    m=sum(X.values()); fr=int(.01*SR); e=np.array([np.sqrt(np.mean(m[i:i+fr]**2)) for i in range(0,SR*20,fr)])
    i0=int(np.argmax(20*np.log10(e+1e-9)>-30))*0.01; q=(i0-fb0)/beat
    fo=int(round(q))%4 if abs(q-round(q))*beat<0.03 else None          # only if the first sound sits on the grid
    vt=t['downbeat_shift_beats']; c=Counter([x for x in (bn,vt,fo) if x is not None]); ph,n=c.most_common(1)[0]
    if n==1: ph = vt if t['downbeat_margin']>=0.1 else bn
    fb=fb0+ph*beat
    while fb-4*beat>-0.001: fb-=4*beat
    while fb<-0.001: fb+=4*beat
    vmax=max(20*np.log10(np.sqrt(np.mean(X['vocals'][i:i+SR]**2))+1e-9) for i in range(0,len(X['vocals'])-SR,SR//2))
    t.update(first_bar=round(fb,4), bars=int((dur-fb)/(4*beat)), downbeat_methods={'votes':vt,'bar_novelty':bn,'first_sound':fo},
             downbeat_conf='high' if n>=2 else 'low', vocals_max_db=round(float(vmax),1),
             has={'drums':True,'bass':True,'other':True,'vocals':bool(vmax>-50)}, quiet={'vocals':bool(-50<vmax<=-35)})
    print(f"{t['slug']:22s} votes {vt} barnov {bn} first {fo} -> {ph} ({'high' if n>=2 else 'LOW'})  bar1 {fb:6.3f}  vox max {vmax:6.1f} {'on' if vmax>-50 else 'off'}{' quiet' if -50<vmax<=-35 else ''}")
json.dump(D, open(f'{OUT}/tracks.json','w'), separators=(',',':'), ensure_ascii=False)
