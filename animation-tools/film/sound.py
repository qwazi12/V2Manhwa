"""Sound made from the same rig as the picture: footfalls come from the feet, the blast from the world's blast time. Narration is the recap's own voice, only the lines that fit."""
# Historical production entry is retired; use signed current studio routes.
raise SystemExit('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
import os
import json,numpy as np,subprocess,wave; from pathlib import Path
O=Path(__file__).parent; F=json.load(open(O/'../grey3d/bake.json'))['frames']; SR=44100; T0=10.2; D=len(F)/24; N=int(D*SR); R=np.random.default_rng(3); x=np.zeros((N,2)); t=np.arange(N)/SR+T0
A=Path(os.environ['MANHWA_PROJECT'])/'audio'
def band(n,lo,hi):
    f=np.fft.rfft(R.standard_normal(n)); q=np.fft.rfftfreq(n,1/SR); f*=np.exp(-(q/hi)**2)*(1-np.exp(-(q/max(lo,1))**2)); y=np.fft.irfft(f,n); return y/np.abs(y).max()
def add(y,at,g=1.,pan=0.):
    i=int((at-T0)*SR)
    if i<0 or i>=N: return
    y=y[:N-i]; x[i:i+len(y),0]+=y*g*np.cos((pan+1)*np.pi/4)*1.2; x[i:i+len(y),1]+=y*g*np.sin((pan+1)*np.pi/4)*1.2
def env(pts): return np.interp(t,*zip(*pts))
roar=band(N,40,420)*(.75+.25*np.sin(2*np.pi*1.7*t))+.5*band(N,300,1800)*(.6+.4*np.sin(2*np.pi*.9*t+1))
s=roar*env([(10.2,.30),(13,.42),(15.4,.50),(17.3,.50),(18.1,.42),(20.8,.55),(20.95,.25),(21.6,.35),(21.8,0),(40,0)]); x[:,0]+=s*.75; x[:,1]+=s
w=band(N,120,700)*env([(10.2,0),(23.5,0),(25.5,.10),(39.7,.10)])*(.7+.3*np.sin(2*np.pi*.23*t)); x+=w[:,None]
def step(g): n=int(.13*SR); e=np.exp(-np.arange(n)/SR*42); return (band(n,60,900)*.8+np.sin(2*np.pi*85*np.arange(n)/SR)*.6)*e*g
steps=0
for i in F[0]['J']:
    for k in('Lankle','Rankle'):
        P=np.array([f['J'][i][k] if i in f['J'] else [0,9,0] for f in F]); dn=False
        for n in range(1,len(F)):
            c=P[n,1]<.14; tt=F[n]['t']
            if c and not dn and P[max(0,n-3):n,1].max()>.17 and (tt<13.8 or 25<tt): add(step(.16 if i in('hero','younghoon') else .09),tt,1,np.clip((P[n,0]-F[n]['look'][0])/6,-.8,.8)); steps+=1
            dn=c
for tt,g in((13.5,.22),(13.7,.2),(23.72,.35),(23.8,.3)): n=int(.5*SR); add(band(n,500,4200)*np.exp(-np.arange(n)/SR*6)*g,tt)            # shoes and bodies scraping on stone
for tt,g in((14.0,.35),(15.0,.25),(17.45,.3),(23.75,.6),(23.9,.5),(36.8,.45)): n=int(.3*SR); q=np.arange(n)/SR; add((np.sin(2*np.pi*(70-40*q)*q)+.4*band(n,60,500))*np.exp(-q*16)*g,tt)
n=int(.75*SR); q=np.arange(n)/SR; add((np.sin(2*np.pi*(900+1500*q)*q)*.25+np.sin(2*np.pi*(1360+2100*q)*q)*.15+band(n,1500,9000)*.55)*np.minimum(1,q*60)*np.exp(-q*1.6)*.55,20.95,1,-.3)       # the beam
n=int(4.2*SR); q=np.arange(n)/SR; add((np.sin(2*np.pi*(38*q+22*(1-np.exp(-q*5))/5*3))*np.exp(-q*1.5)*1.0+band(n,20,240)*np.exp(-q*1.1)*1.1+band(n,300,6000)*np.exp(-q*5)*.6),21.62,1.0,.1)       # the blast
for _ in range(26): n=int(.08*SR); add(band(n,400,5000)*np.exp(-np.arange(n)/SR*60)*.10*R.random(),22.6+R.random()**.7*2.6,1,R.random()*1.6-.8)          # stones coming down
v=np.zeros(N)
for b,at in((15,10.5),(17,20.95),(21,27.5),(23,34.0)):
    y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(A/f'beat_{b:03d}.mp3'),'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32); i=int((at-T0)*SR); y=y[:N-i]; v[i:i+len(y)]+=y; print('voice',b,at,round(at+len(y)/SR,2))
e=np.convolve(np.abs(v),np.ones(4410)/4410,'same'); duck=1-.55*np.clip(e/.05,0,1); x=x*duck[:,None]*.8+v[:,None]*1.0; x*=np.minimum(1,(39.7-t)/.5).clip(0,1)[:,None]; x=np.tanh(x*1.05); x=x/np.abs(x).max()*.89
w=wave.open(str(O/'sound.wav'),'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes()); w.close(); print(steps,'footfalls',round(D,2),'s')
