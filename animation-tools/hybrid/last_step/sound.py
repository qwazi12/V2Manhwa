"""SOUND. sound.py OUT.wav. One soundtrack, made from noise and tones at the story's event times, used unchanged by every version."""
import numpy as np, sys, wave
from move import wind, FEET, CATCH, GRAB
R = 48000; n = R * 10; t = np.arange(n) / R; g = np.random.default_rng(11); L, Q = np.zeros(n), np.zeros(n)
def band(x, lo, hi): f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / R); f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4); y = np.fft.irfft(f, len(x)); return y / (np.abs(y).max() + 1e-9)
def put(at, x, vol, pan=0):
    i = int(at * R); x = x[:n - i] * vol; L[i:i + len(x)] += x * (1 - max(0, pan) * .7); Q[i:i + len(x)] += x * (1 + min(0, pan) * .7)
env = lambda d, a, k: (lambda u: np.minimum(1, u / a) * np.exp(-u * k))(np.arange(int(d * R)) / R); noise = lambda d: g.normal(size=int(d * R))
w = np.interp(t, np.arange(0, 10.01, .02), [wind(x) for x in np.arange(0, 10.01, .02)]) / 11
for ch, s in ((L, 0), (Q, 2)): lo, hi, wh = band(g.normal(size=n), 90, 420), band(g.normal(size=n), 350, 1500), band(g.normal(size=n), 700, 1100); ch += (.04 + .19 * w) * lo + .11 * w ** 1.6 * hi * (1 + .4 * np.sin(t * 5 + s)) + .06 * np.clip(w - .45, 0, 1) * wh * (1 + .6 * np.sin(t * 3.1 + s))
fl = (np.sin(2 * np.pi * np.cumsum(7 + 6 * w) / R) > .2).astype(float); fl = np.convolve(fl, np.hanning(900) / 450, 'same'); c = band(g.normal(size=n), 500, 2600) * fl * w ** 1.3 * .13; L += c; Q += np.roll(c, 700)   # robes
def step(at, vol, pan): put(at, band(noise(.16), 60, 260) * env(.16, .003, 32), vol, pan); put(at, band(noise(.12), 900, 3800) * env(.12, .002, 48), vol * .38, pan)
def scrape(at, d, vol, pan): put(at, band(noise(d), 500, 3000) * np.sin(np.linspace(0, np.pi, int(d * R))) ** .6, vol, pan)
for who, pan in (('P', -.35), ('H', .35)):
    for S in FEET[who].values():
        for a, b, x0, x1, y, p in S:
            if 0 < a < 10 and y > -.05: step(a, .34 if a < 3 else .24, pan)
            if 0 < a < 10 and abs(x1 - x0) > .1: scrape(a, min(.7, (b - a)), .20, pan)
put(2.05, band(noise(.5), 1200, 7000) * env(.5, .004, 11), .30, -.2); put(2.06, band(noise(.4), 200, 900) * env(.4, .004, 14), .22, -.2)                 # water
for k in range(9): f = g.uniform(700, 1900); d = np.arange(int(.05 * R)) / R; put(2.12 + k * .045 + g.uniform(0, .02), np.sin(2 * np.pi * (f + 5000 * d) * d) * np.exp(-d * 70), .05, g.uniform(-.6, .4))
for a, d, v in ((4.2, .34, .22), (7.35, .45, .16), (5.62, .28, .14)): put(a, band(noise(d), 300, 1700) * np.sin(np.linspace(0, np.pi, int(d * R))) ** 2, v)       # fast cloth
def clap(at, vol): put(at, band(noise(.12), 300, 2400) * env(.12, .001, 45), vol); put(at, band(noise(.25), 50, 170) * env(.25, .003, 18), vol * 1.1)
clap(CATCH, .5); clap(GRAB, .42)
for a in (4.9, 6.2, 6.7, 7.15): put(a, band(noise(.4), 180, 620) * np.sin(np.linspace(0, np.pi, int(.4 * R))) * (np.sin(np.arange(int(.4 * R)) / R * 2 * np.pi * 38) > 0), .05)                                                                                      # cloth under strain
def breath(at, d, vol, pan, hi): x = band(noise(d), 380, hi) + .5 * band(noise(d), 1100, 1500); put(at, x * np.sin(np.linspace(0, np.pi, int(d * R))) ** 1.4, vol, pan)
breath(2.12, .22, .12, -.3, 2600); breath(4.25, .25, .09, .3, 2200); breath(4.7, .3, .08, 0, 2000)
for a in (8.3, 8.95, 9.55): breath(a, .34, .075, -.3, 2300); breath(a + .2, .36, .065, .3, 1900)
for k in range(12): a = 4.05 + k * .09 + g.uniform(0, .05); put(a, band(noise(.05), 1500, 5000) * env(.05, .001, 90), g.uniform(.03, .08), -.5)              # pebbles off the edge
x = np.stack([L, Q], 1); x = np.tanh(x * 1.5); f = np.minimum(1, np.minimum(t / .08, (10 - t) / .35))[:, None]; x = x * f / np.abs(x * f).max() * .82
with wave.open(sys.argv[1], 'wb') as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(R); o.writeframes((x * 32767).astype('<i2').tobytes())
