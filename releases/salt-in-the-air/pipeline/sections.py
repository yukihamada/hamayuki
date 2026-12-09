import sys, json, numpy as np, librosa
from panns_inference import AudioTagging, labels
at = AudioTagging(checkpoint_path=None, device='cpu'); L={l:i for i,l in enumerate(labels)}
res={}
for p in sys.argv[1:]:
    k=p.split('/')[-1][:-4]
    y,sr=librosa.load(p,sr=22050,mono=True)
    tempo,beats=librosa.beat.beat_track(y=y,sr=sr,start_bpm=123,units='time',tightness=400)
    bt=np.array(beats); per=float(np.median(np.diff(bt)))
    # downbeat phase: low-band energy at beat positions, pick phase of 4 with max
    S=np.abs(librosa.stft(y,n_fft=2048,hop_length=256)); fr=librosa.fft_frequencies(sr=sr,n_fft=2048)
    low=S[fr<150].sum(0); t=librosa.frames_to_time(np.arange(S.shape[1]),sr=sr,hop_length=256)
    lv=np.interp(bt,t,low); ph=int(np.argmax([lv[i::4].mean() for i in range(4)]))
    bars=bt[ph::4]
    y32,_=librosa.load(p,sr=32000,mono=True)
    blocks=[]
    for i in range(0,len(bars)-8,8):
        a,b=bars[i],bars[i+8]
        seg=y[int(a*sr):int(b*sr)]; rms=20*np.log10(np.sqrt((seg**2).mean())+1e-9)
        lo=float(low[(t>=a)&(t<b)].mean()/low.mean())
        w=y32[int(a*32000):int(b*32000)]
        pr,_=at.inference(w[None,:])
        uk=max(pr[0][L['Ukulele']],pr[0][L['Plucked string instrument']],pr[0][L['Steel guitar, slide guitar']],pr[0][L['Acoustic guitar']])
        dr=max(pr[0][L['Drum']],pr[0][L['Percussion']],pr[0][L['Wood block']])
        blocks.append(dict(bar=i,t=round(float(a),2),rms=round(float(rms),1),low=round(lo,2),uke=round(float(uk),2),drum=round(float(dr),2)))
    res[k]=dict(period=per,phase=ph,first_bar=float(bars[0]),blocks=blocks)
    print(k,'beat',round(60/per,2),'firstbar',round(float(bars[0]),2))
    for b in blocks: print('  ',b)
json.dump(res,open('struct.json','w'),indent=1)
