s=open('comp.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("red=sid in 'ABCDEFGH'\n","""red=sid in 'ABCDEFGH'
    if sid=='H' and t>20.25: q=B['frames'][S.fi(20.25)]; F=dict(F,eye=q['eye'],look=q['look'],fov=q['fov'],roll=q['roll'])                 # the push-in ends before the light arrives
""")
r("    if sid=='J':\n","""    if sid=='J':
        p,k=pj(F,(9,0,5)); u=(t-20.9)*24; pool=np.exp(-(((XX-p[0])/(2.6*k))**2+((YY-p[1]-.12*k)/(.55*k))**2)*1.6)[...,None]; im=screen(im,pool*np.float32([20,14,190])*(.9 if u<4 else .4)); g=np.clip((u-3)/8,0,1); fl_=np.exp(-(((XX-p[0])/(3+9*g)/k)**2+((YY-p[1])/(1+2.6*g)/k)**2))[...,None]*(YY>p[1]-.1*k)[...,None]; im=im*(1+1.6*fl_*(u>3)) + fl_*np.float32([210,165,110])*(.75 if u>3 else 0)      # the beam lights the stone it hits
""")
r("im=put(im,c,(.55,.6),(p[0],p[1]-20),sc)","im=put(im,c,(.55,.6),(p[0],p[1]-20),sc); im=tiles(im,F,t)")
r("def dust(im,F","""TL=[(9+a*1.2,1.2+b*3.2,12+c*6,-3.5-9*d,5+8*e_,-2-6*f_,g) for a,b,c,d,e_,f_,g in np.random.default_rng(21).random((46,7))-[.5,0,0,0,0,0,0]]
def tiles(im,F,t):
    u=t-21.75
    if u<0: return im
    im=np.clip(im,0,255).astype(np.float32).copy()
    for n,(x,y,z,vx,vy,vz,g) in enumerate(TL):                                                                           # roof tiles and beams, free fall
        P=(x+vx*u,y+vy*u-4.9*u*u,z+vz*u*.5)
        if P[1]<.05: continue
        p,k=pj(F,P)
        if k<=0: continue
        L,b=((.42,.16) if n%4 else (1.7,.13)); a=g*6+u*(4+7*g); f=abs(math.cos(a*1.3))*.7+.3; q=cv2.boxPoints(((float(p[0]),float(p[1])),(max(2.,L*k),max(1.5,b*k*f)),math.degrees(a))).astype(np.int32); cv2.fillPoly(im,[q],(58,40,44) if n%4 else (44,40,96),16); cv2.line(im,tuple(int(v) for v in q[0]),tuple(int(v) for v in q[1]),(225,170,255),1,16)
    return im
def dust(im,F""")
open('comp.py','w').write(s)
j=open('jobs.py').read(); i=j.index("C_hero"); print(j[i:i+900])
