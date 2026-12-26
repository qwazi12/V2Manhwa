s=open('sheets.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
i=s.index("def fi(t):"); j=s.index("def pts(F,who)")
s=s[:i]+'''from shots34 import SHOTS
def fi(t):
    """nearest frame to t inside the same shot, never across the cut"""
    n=CAM.shot(SHOTS,t)['id']; return min((k for k,f in enumerate(B['frames']) if f['n'].split()[0]==n),key=lambda k:abs(B['frames'][k]['t']-t))
def fr(j,t):
    F=dict(B['frames'][fi(t)]); d=np.array(j.get('shift',(0,0,0)))                 # shift: draw someone at the picture edge from straight in front, so nothing is cut off
    F['eye']=(np.array(F['eye'])+d).tolist(); F['look']=(np.array(F['look'])+d).tolist(); return F
'''+s[j:]
r("Fs=[B['frames'][fi(t)] for t in j['t']]","Fs=[fr(j,t) for t in j['t']]"); r("frame=B['frames'][fi(t)]","frame=fr(j,t)"); r("F=dict(B['frames'][fi(t)]); F.update","F=fr(j,t); F.update")
r("R=np.vstack(P)\n","R=np.clip(np.vstack(P),[-30,-30],[W+30,H+30])\n")
r("        def one(n):\n","        import time\n        def one(n):\n            for _ in range(240):\n                if all((O/'sheets'/f'{x}.png').exists() for x in JOBS[n].get('like',[])): break\n                time.sleep(10)\n")
open('sheets.py','w').write(s)
s=open('jobs.py').read()
r("t=span(12.42,13.05),follow=1","t=span(12.42,13.05)"); r("t=span(28.82,29.75),follow=1","t=span(28.82,29.75)"); r("t=span(31.62,32.35),follow=1","t=span(31.62,32.35)")
r("L_pair=dict(who=['hero','ponytail'],","L_pair=dict(follow=1,who=['hero','ponytail'],"); r("L_rest=dict(who=['spiky','fourth','fifth'],","L_rest=dict(follow=1,who=['spiky','fourth','fifth'],")
r("D_rest=dict(who=['spiky','fourth','fifth']","D_rest=dict(who=['spiky','fourth']"); r("Left to right DARK, BROWN, SPIKY. Running","BROWN at left, SPIKY at right. Running")
r("N_rest=dict(who=['ponytail','spiky','fourth','fifth']","N_rest=dict(who=['ponytail','spiky','fourth']"); r("Four disciples lie on the ground after a blast, left to right DARK, BROWN","Three disciples lie on the ground after a blast, left to right BROWN")
r("B_topknot=run('topknot',1.9)","B_topknot=dict(run('topknot',1.9),shift=(2.6,0,0))"); r("F_topknot=dict(who=['topknot'],","F_topknot=dict(shift=(3.4,0,0),who=['topknot'],")
open('jobs.py','w').write(s)
