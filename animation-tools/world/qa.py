"""World gate, fails closed. qa.py WORLD.json   exit 0 = the world holds together. Every fault names time, thing, defect and fix."""
import sys,json,numpy as np
from pathlib import Path
from engine import *
NEED=dict(places=('id','kind','foot','h','material','source'),entities=('id','kind','size','material','source'),forces=('id','kind','strength','cause'),lights=('id','kind','strength','source'),events=('t','cause','effects'),shots=('id','t0','t1','eye','look','fov'))
TALL=dict(adult=(1.45,2.15),teen=(1.35,2.0),child=(.7,1.55))
def check(d):
    B=[]; bad=lambda t,who,kind,why,fix:B.append(dict(time=round(float(t),2),thing=who,check=kind,defect=why,fix=fix))
    for sec,ks in NEED.items():
        for q in d.get(sec,[]):
            for k in ks:
                if q.get(k) in(None,''): bad(q.get('t',0),q.get('id',sec),'missing fact',f"{sec}: no '{k}'",'fill it in, or mark it as our own choice')
    ids=[q['id'] for q in d['places']+d['entities'] if q.get('id')]
    for i in set(ids):
        if ids.count(i)>1: bad(0,i,'identity','two things share this name','give each its own')
    if B: return B,None
    # World.apply resolves only entities, not place IDs. Validate the whole
    # authored target roster before simulation: camera/end-time truncation
    # must never hide an unknown target in an otherwise persistent world.
    entity_ids={q['id'] for q in d['entities']}
    for ev in d['events']:
        effects=ev['effects']
        if not isinstance(effects,list):
            bad(ev['t'],'event','identity','event effects are not a target roster','supply the exact entity targets');continue
        for x in effects:
            i=x.get('id') if isinstance(x,dict) else None
            if not isinstance(i,str) or i not in entity_ids:
                bad(ev['t'],str(i),'identity','an event touches something that does not exist as an entity','add it or correct the name')
    if B: return B,None
    try: W=World(d)
    except KeyError as e: bad(0,str(e),'identity','an event touches something that does not exist','add it or correct the name'); return B,None
    T=np.arange(0,W.end,1/24); ex={x['id']:x for x in d['laws'].get('exceptions',[])}
    for x in ex.values():
        if len(x.get('source',''))<4 or len(x.get('rule',''))<8: bad(0,x['id'],'world law','breaks real physics without a written rule and source','write the rule and where the story establishes it')
    for f in d['forces']:
        if f.get('supernatural') and f['id'] not in ex: bad(0,f['id'],'world law','supernatural force with no law','add it to laws.exceptions with its rule and source')
    sol=W.solids(); door=W.openings()
    for i,e in W.ent.items():
        P=np.array([q[:3] for q in W.track[i]]); h=e['size'][1]; person=e['kind'] in('character','crowd')
        if person:
            lo,hi=TALL[e.get('age','adult')]
            if e.get('species','human')=='human' and not lo<=h<=hi: bad(0,i,'scale',f'{h:.2f} m tall, a {e.get("age","adult")} is {lo} to {hi} m','correct the height')
        for b in sol:
            f=b['foot']; m=min(e['size'][0],e['size'][2])*.35; k=(P[:,0]>f[0]-m)&(P[:,0]<f[2]+m)&(P[:,2]>f[1]-m)&(P[:,2]<f[3]+m)&(P[:,1]<b.get('base',0)+b['h']-.05)&(P[:,1]+h>b.get('base',0)+.05)
            for o in door: 
                if o.get('in')==b['id']:
                    g=o['foot']; inn=(P[:,0]>g[0])&(P[:,0]<g[2])&(P[:,2]>g[1]-.6)&(P[:,2]<g[3]+.6)
                    if (k&inn).any() and h>o['h']: bad(np.where(k&inn)[0][0]/24,i,'scale',f"{h:.2f} m tall, goes through a {o['h']:.2f} m door",'change the door or the height')
                    k&=~inn
            if k.any(): bad(np.where(k)[0][0]/24,i,'collision',f"is inside {b['id']}",'move the path or the building')
        if 'path' in e:
            v=np.linalg.norm(np.diff(P[:,[0,2]],axis=0),axis=1)*24; top=e.get('top_speed',9.5 if person else 40)
            if v.size and v.max()>top and i not in ex: bad(v.argmax()/24,i,'speed',f'{v.max():.1f} m/s, limit {top}','give it more time, or establish the power as a law')
            for a,b in zip(e['path'],e['path'][1:]):
                sp=((a[1]-b[1])**2+(a[2]-b[2])**2)**.5/max(b[0]-a[0],1e-6); why=(' '+str(b[3]).lower()) if len(b)>3 else ''
                if person and any(z in why for z in(' run',' sprint',' races',' dash')) and sp<2.2: bad(a[0],i,'speed',f"'{b[3]}' at only {sp:.1f} m/s, a run starts near 2.2",'cover more ground, take less time, or call it something else')
                if (abs(a[1]-b[1])+abs(a[2]-b[2])>.05) and (len(b)<4 or len(str(b[3]))<4): bad(a[0],i,'cause','moves for no stated reason','say why it moves')
        else:
            for n,q in enumerate(W.track[i]):
                if not q[4] and not e.get('held_by') and i not in d['laws'].get('weightless',[]):
                    b=q[1]-h/2; fl=W.floor(V(q[0],q[1],q[2])); sup=abs(b-fl)<.06 or any(abs(b-(x.get('base',0)+x['h']))<.06 and x['foot'][0]<=q[0]<=x['foot'][2] and x['foot'][1]<=q[2]<=x['foot'][3] for x in W.places.values()) or b<fl
                    if not sup: bad(n/24,i,'support',f'hangs still {b-fl:.2f} m above the ground with nothing holding it','set it down, let it fall, or name what holds it'); break
            if e.get('held_by') and e['held_by'] not in W.ent and e['held_by'] not in W.places: bad(0,i,'support',f"held by '{e['held_by']}', which does not exist",'correct the name')
    for f in d['forces']+d['events']:
        if len(str(f['cause']))<4: bad(f.get('t',0),f.get('id','event'),'cause','no believable cause','name what causes it')
    for ev in d['events']:                                               # people near something violent must react
        if ev.get('loud'):
            at=V(*ev['at'])
            for i,e in W.ent.items():
                if e['kind'] in('character','crowd','animal') and W.at(i,ev['t']-.05)['state'].get('present')!='no' and np.linalg.norm(W.at(i,ev['t'])['p']-at)<ev['loud']:
                    seen=any(l['id']==i and 0<=l['t']-ev['t']<=1.2 for l in W.log) or any(0<=p[0]-ev['t']<=1.5 and len(p)>3 and str(p[3]).strip() for p in e.get('path',[]))
                    if not seen: bad(ev['t'],i,'reaction',f"ignores '{ev['cause']}' {np.linalg.norm(W.at(i,ev['t'])['p']-at):.0f} m away",'add a reaction within about a second')
    prev=None
    for q in d['shots']:
        c0=Camera(q,q['t0']); c1=Camera(q,q['t1'])
        for c in(c0,c1):
            if c.eye[1]<W.floor(c.eye)+.02: bad(q['t0'],q['id'],'camera','camera is under the ground','raise it')
            for b in sol:
                f=b['foot']
                if f[0]<c.eye[0]<f[2] and f[1]<c.eye[2]<f[3] and b.get('base',0)<c.eye[1]<b.get('base',0)+b['h']: bad(q['t0'],q['id'],'camera',f"camera is inside {b['id']}",'move it'); break
        if q.get('axis'):
            A,Bb=[W.at(x,q['t0'])['p'] for x in q['axis']]; n=np.cross(V(0,1,0),Bb-A); sd=np.sign(n@(c0.eye-A))
            if prev and prev[0]==tuple(q['axis']) and sd!=prev[1] and not q.get('crosses_line'): bad(q['t0'],q['id'],'screen direction',f"camera jumps across the line between {q['axis'][0]} and {q['axis'][1]}, so left and right swap",'stay on one side or show the move')
            A,Bb=[W.at(x,q['t1']-1/24)['p'] for x in q['axis']]; prev=(tuple(q['axis']),np.sign(np.cross(V(0,1,0),Bb-A)@(c1.eye-A)))   # people may pass each other during a shot
        if 'cast' in q:                                                   # nobody important may stand in a picture by accident
            for i,e in W.ent.items():
                if e['kind']=='character' and i not in q['cast']:
                    for t in np.linspace(q['t0'],q['t1']-1/24,9):
                        a=W.at(i,t); z=Camera(q,t).pt(a['p']+V(0,e['size'][1]*.6,0))
                        if a['state'].get('present')!='no' and z and 0<z[0]<1280 and 0<z[1]<720: bad(t,i,'continuity',f"is in view in shot '{q['id']}' without being in its cast",'move them, hide them for a reason, or add them'); break
        for x in q.get('shows',[]):                                       # what the drawing claims against what the world knows
            t=x.get('t',(q['t0']+q['t1'])/2)
            if x['id'] not in W.ent: bad(t,x['id'],'continuity','is drawn but does not exist in the world','add it or remove it'); continue
            a=W.at(x['id'],t); cam=Camera(q,t); z=cam.pt(a['p']+V(0,W.ent[x['id']]['size'][1]/2,0))
            if z is None or not -.15*cam.w<z[0]<1.15*cam.w: bad(t,x['id'],'continuity','is drawn, but the world has it out of this picture','move the camera or the thing')
            for k,v in x.get('state',{}).items():
                if a['state'].get(k)!=v: bad(t,x['id'],'continuity',f"drawn with {k} '{v}', the world says '{a['state'].get(k,'nothing')}'",'redraw it, or add the event that changes it')
            if x.get('streams'):
                e=W.ent[x['id']]; f=W.field(a['p']+V(0,e['size'][1]*.7,0),t)-W.vel(x['id'],t)*1.2; w=cam.side(V(f[0],0,f[2]))
                if w!=x['streams'] and not x.get('stream_reason'): bad(t,x['id'],'forces',f"hair and cloth drawn streaming {x['streams']}, the forces there push {w}",'follow the force or give the reason')
            if x.get('lit_from'):
                L=W.light_at(a['p']+V(0,1.3,0),t)
                if not L: bad(t,x['id'],'light','lit, but no light exists','add the light')
                else:
                    w=cam.side(L[0][2])
                    hx=L[0][2]@cam.r
                    if not(w in(x['lit_from'],'depth') or (abs(hx)>.25 and x['lit_from']==('right' if hx>0 else 'left'))): bad(t,x['id'],'light',f"drawn lit from {x['lit_from']}, {L[0][0]['id']} is {w}",'relight it')
            if x.get('height_px'):
                want=W.ent[x['id']]['size'][1]*cam.k/z[2] if z else 0
                if want and abs(x['height_px']/want-1)>.15: bad(t,x['id'],'scale',f"drawn {x['height_px']:.0f} px tall, the world makes it {want:.0f}",'resize it')
    for a,b in zip(d['shots'],d['shots'][1:]):
        if abs(a['t1']-b['t0'])>1/48 and not b.get('time_jump'): bad(b['t0'],b['id'],'timeline',f"{b['t0']-a['t1']:+.2f} s against the shot before",'close the gap or mark the time jump')
    seen=set(); B=[x for x in B if not((x['thing'],x['check'],x['defect']) in seen or seen.add((x['thing'],x['check'],x['defect'])))]
    return B,W
if __name__=='__main__':
    b,_=check(json.loads(Path(sys.argv[1]).read_text()))
    for x in b: print(f"BLOCKED {x['time']:6.2f}s | {x['thing']} | {x['check']} | {x['defect']} | {x['fix']}")
    print('WORLD BLOCKED' if b else 'WORLD HOLDS TOGETHER'); sys.exit(bool(b))
