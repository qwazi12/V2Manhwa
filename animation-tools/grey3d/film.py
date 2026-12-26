"""film.py FRAMES OUT.mp4 SHEET.jpg : caption bar with the story sheet's frame name, encode, contact sheet, and a check that no frame is a frozen copy."""
import sys,json,cv2,glob,subprocess,numpy as np
B=json.load(open('bake.json')); f=sorted(glob.glob(sys.argv[1]+'/*.jpg')); assert len(f)==len(B['frames'])
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x760','-r','24','-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE); I=[]; prev=None; frozen=[]; Q=[q['n'] for q in B['frames']]
for n,(a,q) in enumerate(zip(f,B['frames'])):
    m=cv2.imread(a); d=99 if prev is None else np.abs(m.astype(int)-prev).max(); prev=m.astype(int); d<4 and frozen.append(round(q['t'],2)); o=np.full((760,1280,3),28,np.uint8); o[:720]=m; cv2.putText(o,f"{q['t']:05.2f}s   {q['n']}   {q['what']}",(14,747),0,.62,(235,235,235),1,16); p.stdin.write(o.tobytes())
    i0=Q.index(q['n']); L=Q.count(q['n']); (n-i0) in(L//6,L-1-L//6) and I.append(cv2.resize(o,(480,285),interpolation=3))
p.stdin.close(); p.wait()
while len(I)%6: I.append(I[0]*0)
cv2.imwrite(sys.argv[3],np.vstack([np.hstack(I[k:k+6]) for k in range(0,len(I),6)])); print(len(f),'frames,',len(f)/24,'s; frozen:',frozen[:12],len(frozen))
