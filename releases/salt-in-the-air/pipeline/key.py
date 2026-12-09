import sys, numpy as np, librosa
MAJ=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); MIN=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
N=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
for p in sys.argv[1:]:
    y,sr=librosa.load(p,sr=22050); yh=librosa.effects.harmonic(y)
    c=librosa.feature.chroma_cqt(y=yh,sr=sr).mean(axis=1)
    sc=[(np.corrcoef(np.roll(MAJ,i),c)[0,1],N[i]+' maj') for i in range(12)]+[(np.corrcoef(np.roll(MIN,i),c)[0,1],N[i]+' min') for i in range(12)]
    sc.sort(reverse=True); print(p.split('/')[-1], sc[0][1], round(sc[0][0],2), '|', sc[1][1], round(sc[1][0],2))
