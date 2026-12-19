"""Bake the original Foundry call and response. Python + numpy; no runtime DSP or samples."""
from pathlib import Path
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RATE = 44100
NOTES = (247.5, 330., 371.25, 412.5, 495., 660.)
CUES = (.075, .315, .735)
TAU = 2*np.pi


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def bell(t, hz):
    # Slightly inharmonic bronze rim over a warm, pitch-stable air column.
    u = np.maximum(0, t)
    a = TAU*hz*u
    return smooth(u/.009)*np.exp(-3.9*u)*(
        np.sin(a) + .31*np.sin(2.007*a)*np.exp(-2*u) +
        .16*np.sin(3.93*a)*np.exp(-8*u) + .13*np.sin(1.012*a))


def crossing(depart):
    length = 1.45 if depart else 1.22
    t = np.arange(round(length*RATE))/RATE
    x = t/length
    rng = np.random.default_rng(2401+int(depart))
    hiss = np.convolve(rng.normal(size=t.size), np.ones(17)/17, mode="same")
    pulse = np.zeros_like(x)
    if depart:
        for i, at in enumerate(CUES):
            pulse += (.29,.31,.36)[i]*bell(t-at, NOTES[2*i])
        # Integrated frequency: a bend, not a staircase. Let the last 90ms breathe.
        phase = TAU*(82.5*t + 145*t**3/3)
        tide = (.14*np.sin(phase)+.055*np.sin(2*phase)+.17*hiss)*smooth(x/.76)
        pulse += tide + .10*np.sin(TAU*123.75*t)*np.sin(np.pi*x)**2
        pulse *= 1-smooth((t-1.16)/.20)
    else:
        phase = TAU*(61.875*t + 9*(1-np.exp(-15*t)))
        pulse = (.37*np.sin(phase)+.17*np.sin(2*phase)+.20*hiss)*np.exp(-4*t)
        for i,hz in enumerate((495.,371.25,247.5)):
            pulse += .16*bell(t-.048-i*.083,hz)
        pulse += .115*np.sin(TAU*123.75*t)*np.exp(-2.5*t)
    return np.tanh(1.28*pulse)*smooth(t/.018)*smooth((length-t)/.14)


def save(path, pcm):
    assert np.isfinite(pcm).all() and abs(pcm).max()<.98 and abs(pcm[-1])<.0001
    with wave.open(str(path),"wb") as out:
        out.setparams((1,2,RATE,0,"NONE","not compressed"))
        out.writeframes(np.rint(pcm*32767).astype("<i2").tobytes())
    print(path.name, "peak %.3f rms %.3f"%(abs(pcm).max(),np.mean(pcm*pcm)**.5))


def cistern():
    # 36-second loop. Periodic low partials leave space for positional drips and puzzle bells.
    t=np.arange(36*RATE)/RATE
    pad=np.sin(TAU*82.5*t)*(.075+.033*np.cos(TAU*t/12))
    pad+=.054*np.sin(TAU*123.75*t)*np.sin(np.pi*t/18)**2
    pad+=.034*np.sin(TAU*165*t+.24*np.sin(TAU*t/9))
    for at,k in ((1.1,0),(4.3,3),(8.8,1),(15.2,5),(17.8,2),(24.2,0),(27.9,2),(30.1,4)):
        for lag,level in ((0,.155),(.41,.047),(.93,.022)):
            age=(t-at-lag)%36
            pad+=level*bell(age*.5,NOTES[k])
    return pad*smooth(t/.12)*smooth((36-t)/.12)


if __name__ == "__main__":
    dst=ROOT/"Ziptide/Assets/Ziptide/Resources/UndertowAudio"
    dst.mkdir(exist_ok=True)
    start, finish=crossing(True),crossing(False)
    save(dst/"Call.wav",start)
    save(dst/"Answer.wav",finish)
    t=np.arange(RATE)/RATE
    for index,hz in enumerate(NOTES):
        save(dst/("Pipe%d.wav"%(index+1)),.43*bell(t,hz)*smooth((1-t)/.15))
    (ROOT/"Builds").mkdir(exist_ok=True)
    save(ROOT/"Builds/UndertowPreview.wav", np.concatenate((start,np.zeros(RATE//3),finish)))
    save(ROOT/"Ziptide/Assets/Ziptide/Content/Audio/Clips/Understone.wav",cistern())
