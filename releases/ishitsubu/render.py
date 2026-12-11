from pathlib import Path
import json
import sys
import wave

import numpy as np


RATE, BPM = 48000, 134
BEAT = 60 / BPM
RNG = np.random.default_rng(42)
# Scene: name, drum pattern, bass, stone engine, synth, tension
SCENES = [
    ('接地', 'four', 0, 'tap', 'none', .12),
    ('転がり', 'four', 1, 'skip', 'none', .23),
    ('反射', 'four', 1, 'tap', 'glass', .29),
    ('断層', 'four', 2, 'rub', 'chord', .39),
    ('散弾', 'four', 2, 'scatter', 'arp', .48),
    ('空洞', 'broken', 1, 'skip', 'glass', .38),
    ('浮遊', 'air', 0, 'rub', 'chord', .26),
    ('再突入', 'four', 3, 'scatter', 'acid', .69),
    ('摩擦熱', 'four', 3, 'rub', 'acid', .79),
    ('跳石', 'four', 2, 'skip', 'arp', .88),
    ('石嵐', 'four', 3, 'scatter', 'chord', 1.),
    ('破片', 'broken', 2, 'tap', 'acid', .74),
    ('残光', 'four', 1, 'tap', 'glass', .42),
    ('静止', 'four', 0, 'skip', 'none', .18),
]
CLUB = __name__ == '__main__' and '--club' in sys.argv
PAD = 16 if CLUB else 0
BARS = 8 * len(SCENES) + 2 * PAD
MIX = np.zeros((round((BARS * 4 * BEAT + 1.5) * RATE), 2), dtype=np.float32)


def time(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def sin(cycles):
    return np.sin(2 * np.pi * cycles)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def attack(t, speed=.001):
    return -np.expm1(-t / speed)


def place(q, snd, gain=1., pan=0.):
    i = round(q * BEAT * RATE)
    n = min(len(snd), len(MIX) - i)
    if n > 0:
        MIX[i:i+n] += snd[:n, None] * (gain * np.sqrt(np.array([1-pan, 1+pan]) / 2))


def echo(q, snd, gain, pan):
    place(q, snd, gain, pan)
    for j in range(1, 4):
        place(q + .75 * j, snd, gain * .36 ** j, (-.78 if j % 2 else .78))


def kick():
    t = time(.39)
    p = 48*t + 90*.035*(-np.expm1(-t/.035)) + 116*.006*(-np.expm1(-t/.006))
    return attack(t, .0015) * (.92*sin(p)*np.exp(-t/.102) + .08*sin(2*p)*np.exp(-t/.029))


def hats(open_hat=False):
    t = time(.22 if open_hat else .075)
    n = RNG.standard_normal(len(t))
    treble = np.diff(n, prepend=0) / 3
    ring = sum(sin(f*t) for f in (6143, 7820, 9184, 11046, 12850)) / 5
    return (treble*.74 + ring*.26) * attack(t,.0009) * np.exp(-t/(.065 if open_hat else .015))


def clap():
    t = time(.22)
    n = RNG.standard_normal(len(t))
    smooth = np.convolve(n, np.ones(7)/7, 'same')
    gates = sum(np.exp(-np.maximum(t-o, 0)/(.055 if o == .026 else .004))*(t >= o)
                for o in (.0, .009, .018, .026))
    return (smooth-.13*n)*gates*.70 + .12*sin(186*t)*attack(t)*np.exp(-t/.024)


def stone(kind, shade=0.):
    t = time(.19 if kind != 'rub' else .29)
    n = RNG.standard_normal(len(t))
    band = np.convolve(n, np.ones(5)/5,'same') - np.convolve(n,np.ones(31)/31,'same')
    f = 670 * 2 ** shade * RNG.uniform(.89, 1.11)
    mineral = sum(a*sin(f*r*t) * np.exp(-t/d) for r, a, d in
                  ((1,.28,.026),(2.39,.23,.018),(3.62,.14,.011),(5.17,.09,.007)))
    if kind == 'rub':
        grain = np.zeros_like(t)
        for o in RNG.uniform(0,.16,22):
            delta = t-o
            grain += (delta >= 0)*np.exp(-np.maximum(delta,0)/RNG.uniform(.001,.009))
        return .75*band*grain*attack(t,.016)*np.exp(-t/.13) + .20*mineral*attack(t)
    return attack(t,.00035) * (mineral + band*.94*np.exp(-t/.010))


def bass(pitch, mode, dur):
    t = time(dur)
    f = hz(pitch)
    p = f*t + .18*(-np.expm1(-t/.023))
    harmonic = sum(sin(h*p)*np.exp(-t*h/(.12+.05*mode)) / h for h in range(2, 8))
    return (sin(p)*.74 + harmonic*(.21+.085*mode))*attack(t,.005)*np.exp(-t/.25)*np.minimum(1,(dur-t)/.028)


def synth(pitch, kind, level):
    dur = {'glass': .64, 'chord': .74, 'arp': .30, 'acid': .31}[kind]
    t = time(dur)
    f = hz(pitch)
    if kind == 'glass':
        s = np.sin(2*np.pi*f*t + 2.1*np.exp(-t/.10)*sin(2.01*f*t)) + .20*sin(3.002*f*t)*np.exp(-t/.17)
    elif kind == 'chord':
        s = sum((sin(h*f*t)+sin(h*f*1.003*t)) * np.exp(-t*h/.38) / h**1.25 for h in range(1,9))*.56
    elif kind == 'arp':
        s = sin(f*t + .13*sin(2.02*f*t)) + .35*sin(2*f*t)*np.exp(-t/.07)
    else:
        pos = f*t + .14*(-np.expm1(-t/.061))
        sweep = 1.1 + (5 + level*7)*np.exp(-t/.070)
        s = sum(sin(h*pos) * np.exp(-((h-sweep)/(1.8+sweep*.45))**2) / h**.65
                for h in range(1,20)) * .82
    return s * attack(t, .014 if kind == 'chord' else .003) * np.exp(-t/(.24 if dur > .5 else .085)) * np.minimum(1,(dur-t)/.04)


def shimmer(bar, up):
    t = time(BEAT*2)
    n = RNG.standard_normal(len(t))
    n = np.diff(n, prepend=0) / 3
    u = t/(BEAT*2)
    env = np.sin(np.pi*u)**1.6
    snd = (n*.44 + .26*sin(165*t + (115 if up else -70)*t*t))*env
    place(bar, snd, .077 if up else .045, .36)


K = kick()
for si, (title, drums, bm, grit, lead, level) in enumerate(SCENES if __name__ == '__main__' else []):
    for b in range(8):
        q = (PAD+8*si+b)*4
        ending = b == 7
        positions = {'four': [0,1,2,3], 'broken': [0,1.5,2.75,3.5], 'air': []}[drums]
        if si == 13 and b >= 6:
            positions = [0, 2] if b == 6 else [0]
        if ending and si in (3, 4, 6, 7, 9, 11):
            positions = [p for p in positions if p < 3]
        for x in positions:
            place(q+x,K,.72+.23*level)
        if drums == 'air':
            for x in (0, 2) if b < 7 else (0,):
                place(q+x,bass(29,0,.72),.25 if x==0 else .18)
            if b>=4:
                for x in (.5,1.5,2.5,3.5):
                    place(q+x,hats(),.09+.02*(b-4),.28*(-1)**int(x))
        if drums != 'air' and not (si == 13 and b >= 6):
            for x in (0.5,1.5,2.5,3.5):
                place(q+x,hats(si >= 2 and (x in (1.5,3.5) or level>.78)), .15+.095*level, .21*(-1 if x in (.5,2.5) else 1))
            if si not in (0,13):
                for x in (1,3):
                    if not (x==3 and ending):
                        place(q+x+.011,clap(),.15+.08*level,-.09 if x==1 else .09)
            if level > .38:
                for x in ((.78,1.78,2.78,3.78) if b%2 else (.27,1.78,3.27)):
                    place(q+x,hats(),.09+.06*level,-.36)
        if bm:
            pattern = {1: [(.5,0),(1.5,0),(2.5,0),(3.5,0)],
                       2: [(.26,0),(.73,0),(1.51,0),(2.26,0),(2.76,12),(3.5,0)],
                       3: [(.24,0),(.51,0),(.77,0),(1.51,0),(1.76,0),(2.28,0),(2.52,7),(3.26,0),(3.76,12)]}[bm]
            for x, degree in pattern:
                if min((abs(x-k) for k in positions),default=1) > .17 and not (ending and x>3.1):
                    octave = 12 if CLUB and degree == 0 and (x < 1 or 2 < x < 3) else 0
                    place(q+x,bass(29+degree+octave+(3 if b==6 and degree!=0 else 0),bm,.155 if bm==3 else .20),.28 if octave else .32 if not degree else .23)
        grit_pos = {'tap': [.742,2.26], 'skip': [.76,1.27,2.76,3.52],
                    'scatter': [.27,.76,1.51,1.77,2.26,2.76,3.26,3.78],
                    'rub': [.18,2.31]}[grit]
        if si == 13 and b >= 6:
            grit_pos = [1.0,1.40,1.62] if b==6 else [1.14,1.53,1.76,1.89]
        for j,x in enumerate(grit_pos):
            pan = (.83 if j%2 else -.86) * (-1 if b%2 else 1)
            shade = (j%4-1)*.19 + .21*(si%3)
            if si==10:
                shade += .44
            elif si==13:
                shade -= .40
            snd = stone(grit,shade)
            vol = .46 if si==6 else .43 if si in (0,13) else .33 + .095*level
            place(q+x,snd,vol if j%2==0 else vol*.76,pan)
            if grit in ('skip','scatter') and j%2==0:
                place(q+x+.083,stone('tap',shade+.22),vol*.50,-pan*.7)
                place(q+x+.14,stone('tap',shade+.41),vol*.25,pan*.55)
        if lead == 'glass':
            for x,degree in ([(.0,0),(2.75,10)] if b%2==0 else [(1.5,3),(3.25,7)]):
                echo(q+x,synth(65+degree,lead,level),.104,.36 if x>2 else -.29)
        elif lead == 'chord':
            chord = [0,3,7,14] if b<4 else [0,5,10,15]
            for x in (.75,2.5) if b%2==0 else (1.5,3.25):
                for j,degree in enumerate(chord):
                    echo(q+x,synth(53+degree,lead,level),.048,[-.67,-.25,.28,.67][j])
        elif lead in ('arp','acid'):
            steps = [(0,0),(.75,7),(1.5,10),(2.25,12),(3,3),(3.75,7)] if lead=='arp' else [(.25,0),(.75,12),(1.5,3),(2,0),(2.75,7),(3.25,10)]
            for j,(x,degree) in enumerate(steps):
                key = (65 if lead=='arp' else 53) + degree + (2 if b%4==3 and j%2 else 0)
                echo(q+x,synth(key,lead,level),(.083 if j%2 else .116)*(1+.35*level), .59*(-1)**j)
        if ending and si < len(SCENES)-1:
            shimmer(q+2, si in (1,3,6,8,9))
            if si not in (5,6):
                for j,x in enumerate((3.11,3.36,3.61,3.82)):
                    place(q+x,stone('tap',-.18+j*.26),.26+j*.026, -.73+j*.48)


def save_mix(stem, markers, saturate):
    length = round(BARS*4*BEAT*RATE)
    audio = MIX[:length].copy()
    fade = round(.075*RATE)
    audio[-fade:] *= np.linspace(1,0,fade)[:,None]
    audio = np.tanh(audio*saturate)
    audio *= .79 / np.max(np.abs(audio))
    dest = Path(__file__).parent
    # Preserve working precision before the 24-bit master export.
    with wave.open(str(dest/f'{stem}_Premaster.wav'),'wb') as f:
        f.setparams((2,4,RATE,0,'NONE','not compressed'))
        f.writeframes((audio * 2147483520).astype('<i4').tobytes())
    with (dest/f'{stem}_Cues.json').open('w') as f:
        json.dump({'bpm': BPM, 'bars': BARS, 'sections': markers}, f, ensure_ascii=False, indent=2)


if CLUB:
    for b in [*range(16), *range(BARS-16,BARS)]:
        q = b*4
        for x in range(4):
            place(q+x,K,.74)
            if 8 <= b < BARS-8:
                place(q+x+.5,hats(x%2==1),.14,.22*(-1)**x)
        if b < 8 or BARS-8 <= b:
            place(q+2.75,stone('tap',-.25),.23,.52*(-1)**b)
        else:
            place(q+.75,stone('tap'),.30,-.60)
            place(q+2.75,stone('skip',.24),.25,.62)
            if b % 2 == 1:
                place(q+2.91,stone('tap',.43),.19,-.69)
    drops = (7, 10, 12)
    for si in drops:
        q = (PAD+8*si)*4
        a, end = (round((q+d)*BEAT*RATE) for d in (-.75,1))
        fade = round(.018*RATE)
        MIX[a:a+fade] *= np.linspace(1,0,fade)[:,None]
        MIX[a+fade:end] = 0
        # End the stone fill before the downbeat; reserve beat one for the kick.
        for x, shade, pan, gain in [(-.66,-.29,-.75,.57),(-.41,.12,.69,.50),(-.19,.36,-.30,.47)]:
            snd = stone('tap',shade)[:round((-x*BEAT-.008)*RATE)]
            snd[-120:] *= np.linspace(1,0,120)
            place(q+x,snd,gain,pan)
        place(q,K,.99)
        # Avoid a boundary discontinuity as the underlying arrangement resumes.
        MIX[end:end+fade] *= np.linspace(0,1,fade)[:,None]
    starts = [(0,'DJイントロ A'),(8,'DJイントロ B')]
    starts += [(PAD+8*i, s[0]) for i,s in enumerate(SCENES)]
    starts += [(BARS-16,'DJアウトロ A'),(BARS-8,'DJアウトロ B')]
    save_mix('ISHITSUBU_Club_Techno', [dict(bar=b+1,seconds=round(b*4*BEAT,3),title=s,kick_only_drop=b in [PAD+8*i for i in drops]) for b,s in starts], .98)
elif __name__ == '__main__':
    length = round(BARS*4*BEAT*RATE)
    MIX = MIX[:length]
    fade = round(.72*RATE)
    MIX[-fade:] *= np.linspace(1,0,fade)[:,None]
    MIX = np.tanh(MIX*1.18)
    MIX *= .87 / np.max(np.abs(MIX))
    dest = Path(__file__).parent
    with wave.open(str(dest/'ISHITSUBU.wav'),'wb') as f:
        f.setparams((2,2,RATE,0,'NONE','not compressed'))
        f.writeframes((MIX * 32767).astype('<i2').tobytes())
    with (dest/'sections.json').open('w') as f:
        json.dump([{'bar': i*8+1, 'seconds': round(i*32*BEAT, 3), 'title': s[0],
                    'drums':s[1], 'bass':s[2], 'stone':s[3], 'lead':s[4]}
                   for i,s in enumerate(SCENES)],f,ensure_ascii=False,indent=2)
