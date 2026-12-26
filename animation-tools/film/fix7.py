s=open('comp.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("{k:(.80,.82,1.12) for k in 'ADEFG'},'B':(.92,.86,1.02),'C':(.9,.82,1.05)","{k:(.93,.90,1.03) for k in 'ADEFG'},'B':(.98,.93,1.0),'C':(.93,.88,1.0)")
r("if y<.09: continue","if y<.13: continue                                                                               # at rest: the painted rubble takes over")
r("def put(im,c,px,at,scale,gain=1.,over=False):","def put(im,c,px,at,scale,gain=1.,over=False,edge=cv2.BORDER_CONSTANT):")
r("l=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_LINEAR)","l=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=edge)")
r("(.655,.715),p,1.95,.6)","(.655,.715),p,1.95,.6,edge=cv2.BORDER_REPLICATE)"); r("(.655,.715),p,1.95)","(.655,.715),p,1.95,edge=cv2.BORDER_REPLICATE)")
a=s.index("BN=cv2.resize("); b=s.index("def band(t)")
s=s[:a]+"""BN=np.random.default_rng(8).random((H,W)).astype(np.float32); BN=np.tile(BN,(1,3)); BN=cv2.GaussianBlur(cv2.GaussianBlur(BN,(0,0),sigmaX=150,sigmaY=1.6),(0,0),sigmaX=1,sigmaY=1.2)[:,W:2*W]; BN=np.clip((BN-BN.mean())/BN.std()*.22+.5,0,1)   # wraps round, so there is no seam
"""+s[b:]
r("im=im*(.42+.75*b[...,None])","im=im*(.62+.6*b[...,None])")
open('comp.py','w').write(s)
