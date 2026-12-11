import numpy as np

import render as r


SCENES = ['砂利道', '跳ねる足音', 'コードが開く', 'ポケット', '反射光', '足元',
          '礫のブレイク', 'グルーヴ再開', '夜の色', '石と鍵盤', '余韻', 'DJアウトロ']
r.BPM, r.BARS = 126, 8 * len(SCENES)
r.BEAT = 60 / r.BPM
r.MIX = np.zeros((round((r.BARS * 4 * r.BEAT + 1.5) * r.RATE), 2), dtype=np.float32)
r.RNG = np.random.default_rng(126)
K = r.kick()[:round(.28*r.RATE)].copy()
K[-1200:] *= np.linspace(1,0,1200)


def keys(note):
    t = r.time(.55)
    f = r.hz(note)
    phase = f*t
    tine = np.sin(2*np.pi*phase + .75*np.exp(-t/.095)*r.sin(2.03*phase))
    body = .26*r.sin(1.0028*phase) + .14*r.sin(2*phase)
    return (tine+body)*r.attack(t,.009)*np.exp(-t/.156)*np.minimum(1,(.55-t)/.065)


CHORDS = [([53,56,60,63,67],29), ([53,55,58,60,63],34),
          ([49,53,55,56,60],25), ([48,51,55,58,62],27)]
for b in range(r.BARS):
    si, local = divmod(b,8)
    q = b*4
    notes, root = CHORDS[(local//2)%4]
    if si in (8,9) and local>=4:
        # Open up the voicing in the late peak without changing the bass anchor.
        notes = [49,56,60,65,67] if local<6 else [48,55,58,62,65]
    mid = 2 <= si <= 9
    air, dry = si == 6, si in (0,11)
    energy = (.65,.72,.83,.90,.96,.75,.62,.96,1.,.98,.78,.64)[si]
    for x in (() if air else (0,1,2,3)):
        r.place(q+x,K,.73+.14*energy)
    if not air and (not dry or local>=4 and si==0):
        for x in (.5,1.5,2.5,3.5):
            r.place(q+x,r.hats(open_hat=(x in (1.5,3.5) and mid)),.15+.065*energy,.34*(-1)**int(x))
        for x in (.80,1.30,2.80,3.30):
            if si not in (1,5) or x>=2:
                r.place(q+x,r.hats(),.065+.034*energy,-.45)
        for x in (1,3):
            r.place(q+x+.019,r.clap(),.19+.079*energy,.12*(-1)**int(x))
    if si in (1,2,3,4,5,7,8,9,10):
        pattern = [(0.50,0),(.80,12),(1.53,0),(2.30,0),(2.80,7),(3.55,0)]
        if local%2:
            pattern = [(.50,0),(1.30,0),(1.80,7),(2.50,0),(3.30,12),(3.8,0)]
        for j,(x,degree) in enumerate(pattern):
            if (si==7 and local==0 and x<1) or (si==10 and local>=4 and j%2):
                continue
            tone = root+degree+(12 if root<29 and degree==0 else 0)
            r.place(q+x,r.bass(tone,1,.115 if j in (1,4,5) else .19),(.32 if degree==0 else .22)*energy)
    grit_kind = ('tap','skip','tap','rub','scatter','skip','rub','skip','scatter','tap','rub','tap')[si]
    grit_pos = [(.80,-.78),(2.30,.69)] if dry else [(.30,-.78),(1.30,.73),(2.80,-.64),(3.55,.68)]
    for j,(x,pan) in enumerate(grit_pos):
        if air and local==7 and x>=2.8:
            continue
        shade = ((si+j)%5-2)*.20
        r.place(q+x,r.stone(grit_kind,shade),(.29 if j%2 else .37)*(1.2 if air else 1),pan)
        if grit_kind in ('skip','scatter') and j%2==0:
            r.place(q+x+.10,r.stone('tap',shade+.32),.17,-pan)
    if mid or si==10 and local<4:
        timing = [(0.5,.15),(1.80,.10),(2.50,.10)] if local%2==0 else [(.80,.12),(2.30,.14),(3.30,.09)]
        if si in (5,6):
            timing = [(0,.15),(2.30,.11)] if local<7 else [(0,.10)]
        if si==7 and local==0:
            timing = [(x,g) for x,g in timing if x>=1]
        for x,g in timing:
            for j,note in enumerate(notes):
                snd = keys(note+(12 if si in (8,9) and j==4 else 0))
                pan = (-.7,-.34,0,.34,.7)[j]
                r.place(q+x,snd,g*(.64 if j==0 else .81),pan)
                if si in (3,4,6,8,9):
                    r.place(q+x+.75,snd,g*.20,-pan)
        if si in (4,8,9) and local%2==0:
            for j,(x,note) in enumerate([(1.55,notes[3]+12),(2.80,notes[4]+12),(3.30,notes[2]+12)]):
                r.echo(q+x,keys(note),.077,.60*(-1)**j)
    if si==6 and local==7:
        for j,x in enumerate((3.22,3.52,3.79)):
            r.place(q+x,r.stone('tap',-.20+.24*j),.43+.04*j,(-1)**j*.72)

r.save_mix('ISHITSUBU_House', [dict(bar=8*i+1,seconds=round(i*32*r.BEAT,3),title=s)
                               for i,s in enumerate(SCENES)], 1.03)
