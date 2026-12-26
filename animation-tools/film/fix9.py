import re
s=open('comp.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("; im=tiles(im,F,t)",""); r("im=screen(im*(1+.5*(i in(2,3,4))),gl);","im=screen(im*(1+.5*(i in(2,3,4))),gl); im=tiles(im,F,t);")
a=s.index("TL=[("); b=s.index("def tiles("); s=s[:a]+"TL=[(4-22*a,3.6+1.6*b,14+4*c,-2-7*d,3+6*e_,-1-4*f_,g) for a,b,c,d,e_,f_,g in np.random.default_rng(21).random((110,7))]\n"+s[b:]
r("    u=t-21.75\n    if u<0: return im\n","")
r("    for n,(x,y,z,vx,vy,vz,g) in enumerate(TL):","    for n,(x,y,z,vx,vy,vz,g) in enumerate(TL):\n        u=t-21.72-math.hypot(x-9,z-5)/38                                                                            # each piece lets go when the shock front reaches it\n        if u<0: continue\n       ")
r("((.42,.16) if n%4 else (1.7,.13))","((.34,.24) if n%11 else (1.3,.14))"); r("(58,40,44) if n%4 else (44,40,96)","(62,44,48) if n%11 else (44,40,96)")
r("z=1.06; M=M*z; M[0,2]+=W*.38*(1-z); M[1,2]+=H*.42*(1-z)","z=1.12 if sid=='C' else 1.06; M=M*z; M[0,2]+=W*.38*(1-z); M[1,2]+=H*(.2 if sid=='C' else .42)*(1-z)")
open('comp.py','w').write(s)
