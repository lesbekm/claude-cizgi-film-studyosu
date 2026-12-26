"""soundlab: бесплатный синтез музыки и эффектов (numpy). Всё создаётся кодом, чужих записей нет. Импортировать из editing/<slug>/sound.py."""
import numpy as np, wave
SR = 48000; rng = np.random.default_rng(7)
def T(s): return np.arange(int(s*SR))/SR
def env(n, a=.005, r=.1):
    e = np.ones(n); i, j = min(n, int(a*SR)), min(n, int(r*SR)); e[:i] = np.linspace(0,1,i); e[n-j:] *= np.linspace(1,0,j); return e
def hz(note): return 440*2**((note-69)/12)
def lp(x, f):
    X = np.fft.rfft(x); q = np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(X/(1+(q/f)**4), len(x))
def bell(note, s=1.6, v=.3): t = T(s); f = hz(note); return v*sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*d) for m,a,d in ((1,1,2.6),(2.0,.35,4),(3.01,.18,7),(5.4,.07,12)))*env(len(t),.002,.2)
def pad(notes, s, v=.05): t = T(s); return lp(v*sum(np.sin(2*np.pi*hz(n)*t*d) for n in notes for d in (1,1.003)),900)*env(len(t),.5,.8)
def pluck(note, s=.5, v=.25): t = T(s); f = hz(note); return v*(np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t))*np.exp(-t*8)*env(len(t),.003,.05)
def voice(f0, forms, s, breath=.1):
    """Гласный звук: f0(t) в Гц, форманты [(Гц, сила)]"""
    t = T(s); ph = 2*np.pi*np.cumsum(f0(t))/SR; x = sum(np.sin(k*ph)/k for k in range(1,26)) + breath*rng.normal(size=len(t))*6
    X = np.fft.rfft(x); q = np.fft.rfftfreq(len(x),1/SR); H = sum(g*np.exp(-((q-f)/(90+f*.09))**2) for f,g in forms)+.02; y = np.fft.irfft(X*H, len(x)); return y/np.abs(y).max()
def hiccup(pitch=180, v=.6): y = voice(lambda t: pitch*(1+1.1*np.clip(t/.13,0,1)**1.5), [(420,1),(1500,.6),(2500,.3)], .19, .03); return v*y*env(len(y),.004,.035)
def yawn(pitch=300, s=1.6, v=.4): y = voice(lambda t: pitch*(1+.45*np.sin(np.pi*np.clip(t/s,0,1)*.9))*(1-.35*t/s), [(750,1),(1200,.6),(2600,.2)], s, .25); return v*y*env(len(y),.35,.6)
def whoosh(s=.6, v=.25): t = T(s); return v*lp(rng.normal(size=len(t)),1800)*np.sin(np.pi*t/s)**2*2
def pop(v=.4, f=500): t = T(.12); return v*np.sin(2*np.pi*f*(1+2*t/.12)*t)*np.exp(-t*30)
def boing(v=.3): t = T(.55); return v*np.sin(2*np.pi*(150*t+14*np.sin(2*np.pi*9*t)/9*2))*np.exp(-t*6)
def tick(v=.2): t = T(.05); return v*np.sin(2*np.pi*1500*t)*np.exp(-t*110)
def sea(s, v=.03): t = T(s); return v*lp(rng.normal(size=len(t)),500)*(1+.6*np.sin(2*np.pi*t/7))*3
class Mix:
    def __init__(m, s): m.x = np.zeros((int(s*SR)+SR, 2)); m.s = s
    def add(m, at, y, g=1.0, pan=0.0):
        i = int(at*SR); y = y[:max(0,len(m.x)-i)]; m.x[i:i+len(y),0] += y*g*(1-max(0,pan)); m.x[i:i+len(y),1] += y*g*(1+min(0,pan))
    def reverb(m, amt=.18):
        d = m.x.copy()
        for ms,g in ((37,.5),(61,.38),(97,.27),(151,.18),(233,.1)): k = int(ms*SR/1000); m.x[k:] += d[:-k][:, ::-1]*g*amt
    def save(m, p):
        x = m.x[:int(m.s*SR)]; x = x/max(1,np.abs(x).max()/.97)
        with wave.open(str(p),"wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype("<i2").tobytes())
def load(p):
    with wave.open(str(p)) as w: return np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
