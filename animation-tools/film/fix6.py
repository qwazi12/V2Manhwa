s=open('comp.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("    for st in(4,-4,8,-8,12,-12,16,-16):","    for st in((4,-4,8,-8,12,-12,16,-16) if n in 'AB' else ()):")
r("M,s=place(n,i,G,t); m,a=cell(n,i);","M,s=place(n,i,G,t); m,a=cell(n,i)\n        if sid in 'CGHPRSTW': z=1.06; M=M*z; M[0,2]+=W*.38*(1-z); M[1,2]+=H*.42*(1-z)                                    # figures cut by the frame run past its edge, so no cut line can show\n       ")
r("[...,None]*.9\n        im=im*(1-a)","[...,None]*.42\n        im=im*(1-a)")
r("im=streaks(im,t,(1,1,1),46,2,gain=.55,dark=True,th=3); im=streaks(im,t+.04,(235,205,255),46,2,gain=.75)","b=band(t); im=im*(.42+.75*b[...,None]); im=streaks(im,t,(1,1,1),90,2,gain=.7,dark=True,th=4); im=streaks(im,t+.04,(235,195,255),70,2,gain=.8,th=3); im=cv2.GaussianBlur(im.astype(np.float32),(9,1),0)")
r("(np.float32([92,52,30])*(1-k)+np.float32([255,205,150])*k)","(np.float32([105,58,34])*(1-k)+np.float32([235,160,96])*k)")
r("def dust(im,F","""BN=cv2.resize(np.random.default_rng(8).random((150,26)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); BN=np.clip(cv2.GaussianBlur(BN,(0,0),2.2)*1.5-.25,0,1)
def band(t): return np.roll(BN,(int(t*24)//2*173)%W,1)                                                                     # long speed bands, as in panel 006_001
def dust(im,F""")
r("22,{'A':-14,'D':-3}","16,{'A':-14,'D':-3}"); r("(70,70,255),14 if","(70,70,255),7 if")
open('comp.py','w').write(s)
