s=open('scene34.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r("(-24.0,4.8)","(-23.6,4.6)")
open('scene34.py','w').write(s)
s=open('figure.py').read()
r("'dig one':dict(hu=.26,hf=-.1,lean=66,hp=-20,LH=(.2,-.03,-.1),RH=(.21,.02,.14,1)","'dig one':dict(hu=.245,hf=-.1,lean=70,hp=-22,LH=(.2,-.03,-.1),RH=(.17,.02,.13,1)")
open('figure.py','w').write(s)
