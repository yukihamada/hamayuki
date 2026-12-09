"""Check: where does each kick start relative to the bar/beat grid in tracks.json?
Prints the median onset offset per track (0 ms = the grid sits exactly on the kick's start)."""
import json, os, numpy as np, soundfile as sf
S=os.path.expanduser('~/workspace/hamayuki-stems/')
tr=json.load(open(os.path.expanduser('~/workspace/pacifica-dance/hamayuki/stems/tracks.json')))['tracks']
allm=[]
for t in tr:
  y,sr=sf.read(S+t['slug']+'/drums.wav',dtype='float32',always_2d=True); y=np.abs(y.mean(1))
  beat=60/t['bpm']; offs=[]
  for k in range(int((len(y)/sr-t['first_bar'])/beat)):
    i=int(round((t['first_bar']+k*beat)*sr)); a,b=i-int(.045*sr),i+int(.035*sr)
    if a<0 or b>len(y): continue
    seg=y[a:b]; e=seg[:len(seg)//22*22].reshape(-1,22).max(1)  # 0.5ms
    base=np.median(e[:10]); top=e.max()
    if top<0.15 or top<6*max(base,1e-4): continue    # clear transient only
    j=np.argmax(e>base+0.25*(top-base)); offs.append((j*22+a-i)/sr*1000)
  offs=np.array(offs); allm.append(np.median(offs))
  print(f"{t['slug'][:20]:20s} n{len(offs):3d} kick onset rel. grid: median {np.median(offs):+5.1f} ms  p10 {np.percentile(offs,10):+5.1f} p90 {np.percentile(offs,90):+5.1f}")
print('all-track median of medians', np.median(allm), 'range', min(allm), max(allm))
