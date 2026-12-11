"""ISHITSUBU — original sample-free Afro House and Melodic House edits."""

import sys

import numpy as np
import render as r


def drum(note, slap):
    t = r.time(.33)
    f = r.hz(note)
    pitch = f*t + .55*(-np.expm1(-t/.018))
    n = r.RNG.standard_normal(len(t))
    click = np.diff(n, prepend=0) * np.exp(-t/.006)
    return r.attack(t,.001)*(.68*r.sin(pitch)*np.exp(-t/.078) +
           .23*r.sin(pitch*1.59)*np.exp(-t/.045) + slap*.16*click)


def pluck(note):
    t = r.time(.66)
    p = r.hz(note)*t
    return r.attack(t,.003)*(.75*r.sin(p)*np.exp(-t/.16) +
           .22*r.sin(p*2.01)*np.exp(-t/.085) + .13*r.sin(p*4.18)*np.exp(-t/.041))


def pad(note, beats):
    t = r.time(beats*r.BEAT)
    p = r.hz(note)*t
    tones = sum((r.sin(p*h)+r.sin(p*h*1.0032)) / h**1.65 for h in range(1,7))*.44
    # Downbeat ducking follows the exact master tempo without modulating stereo balance.
    duck = .48+.52*(-np.expm1(-(t % r.BEAT)/.105))
    return tones*duck*r.attack(t,.27)*np.minimum(1,(t[-1]-t)/.31)


def build(style):
    afro = style == 'afro'
    r.BPM = 122 if afro else 124
    r.BEAT = 60/r.BPM
    r.BARS = 112
    r.RNG = np.random.default_rng(r.BPM)
    r.MIX = np.zeros((round((r.BARS*4*r.BEAT+1.5)*r.RATE),2), dtype=np.float32)
    kick = r.kick()[:round(.29*r.RATE)].copy()
    kick[-1500:] *= np.linspace(1,0,1500)
    titles = ['DJ intro A','DJ intro B','Hook','Layer','Movement','Suspense','Break',
              'Return','Peak A','Peak B','Release','Peel back','DJ outro A','DJ outro B']
    roots = [29,29,25,27] if afro else [33,29,24,31]
    chords = [[53,56,60,67],[53,56,63,70],[53,56,60,68],[51,55,58,65]] if afro else [
              [57,60,64,71],[53,57,60,67],[52,55,60,62],[55,59,62,69]]
    hook = [65,72,75,72] if afro else [69,76,72,79]
    for bar in range(r.BARS):
        i, local = divmod(bar, 8)
        q = bar*4
        mix_handle, air = i in (0,1,12,13), i==6
        rise = (.62,.70,.78,.85,.91,.83,.50,.98,1.,.98,.85,.73,.64,.57)[i]
        harmony = ((bar//2)%4)
        if not air:
            for x in range(4):
                if not (i in (5,9) and local==7 and x==3):
                    r.place(q+x,kick,.67+.20*rise)
        if not air and i not in (0,13):
            for j,x in enumerate((.26,.50,.78,1.28,1.5,1.78,2.28,2.5,2.79,3.28,3.5,3.80)):
                if not afro and j%3==0:
                    continue
                r.place(q+x+r.RNG.uniform(-.009,.009),r.hats(open_hat=(j%3==1 and i in (4,7,8,9))),
                        (.14 if j%3==1 else .067)*rise,(-1)**j*.42)
            if not afro and i not in (1,12):
                for x in (1,3):
                    r.place(q+x+.018,r.clap(),.21*rise,.12*(-1)**x)
        if i not in (0,13) and (afro or i in (1,3,5,7,9,12)):
            hits = [(0.275,57,.38),(1.24,48,-.34),(1.76,61,.65),(2.56,53,-.56),(3.29,62,.42)]
            if local%2:
                hits = [(x+.034*(j%2),note+(-2 if j%2 else 1),pan) for j,(x,note,pan) in enumerate(hits)]
            for j,(x,note,pan) in enumerate(hits):
                r.place(q+x+r.RNG.uniform(-.013,.013),drum(note,j%2==0),(.31 if afro else .19)*rise,pan)
        grit_hits = (0.77,2.30) if mix_handle else (.30,1.78,2.80,3.56)
        if i==6 and local==7:
            grit_hits = (3.14,3.41,3.67,3.83)
        for j,x in enumerate(grit_hits):
            kind = 'rub' if i==6 and j==0 else 'tap'
            pan = (-1)**(j+local)*.78
            r.place(q+x,r.stone(kind,(j-1)*.22+(.18 if afro else -.05)),.35 if not mix_handle else .28,pan)
            if i in (3,7,8,9) and j%2==0:
                r.place(q+x+.09,r.stone('tap',.43),.14,-pan)
        if not mix_handle and not air and i!=11:
            pattern = [(0.53,0,.19),(1.31,0,.16),(2.04,7,.14),(2.54,0,.19),(3.31,12,.12)] if afro else [
                       (.52,0,.23),(1.52,0,.22),(2.52,0,.20),(3.52,7,.19)]
            for x,step,dur in pattern:
                if x<1 and local==0 and i==7:
                    continue
                if x==2.04: x=2.29
                root = roots[harmony]
                note = root+step+(12 if root<28 and step==0 else 0)
                r.place(q+x,r.bass(note,1,dur),(.33 if step==0 else .22)*rise)
        if 2<=i<=10 and not (i==6 and local==7):
            if not afro and local%2==0 or afro and i in (4,6,8) and local%2==0:
                for j,note in enumerate(chords[harmony]):
                    r.place(q,pad(note,7.5),(.048 if not afro else .029)*rise,(-.55,-.23,.23,.55)[j])
            if local%2==0 or i in (4,7,8,9):
                xs = (.50,1.31,2.54,3.31) if afro else (.52,1.52,2.27,3.02)
                for j,x in enumerate(xs):
                    if i in (5,6) and j%2==1:
                        continue
                    note = hook[j] + (12 if i==9 and j==3 else 0)
                    if local%4==3 and j>=2:
                        note = chords[harmony][-1]+(12 if j==3 else 0)
                    if i==7 and local==0 and x<1:
                        continue
                    r.echo(q+x,pluck(note) if afro else r.synth(note,'glass' if i in (6,10) else 'arp',rise),
                           (.12 if j%2==0 else .086)*rise,(-1)**j*.40)
    stem = 'ISHITSUBU_Afro_House' if afro else 'ISHITSUBU_Melodic_House'
    r.save_mix(stem,[dict(bar=8*i+1,seconds=round(i*32*r.BEAT,3),title=s)
                     for i,s in enumerate(titles)], .96)


if __name__ == '__main__':
    if sys.argv[1:] not in (['afro'], ['melodic']):
        raise SystemExit('Usage: python3 render_new.py afro|melodic')
    build(sys.argv[1])
