"""Independent head-gesture envelope and source speech/listener obligations.

The rig has neck/head articulation, not eye, jaw or lip bones. A measured nod
is an actual head gesture, gaze a head-direction proxy, never a demonstrated
eye fixation or lip-sync. No audio or media generation takes place here.
"""
import math,sys
from pathlib import Path
import numpy as np

def skeletal_module():
    root=Path(__file__).resolve().parents[1]
    for d in (root,root/'gates',root/'character'):
        if str(d) not in sys.path:sys.path.insert(0,str(d))
    try:from character import skeleton as SK
    except ImportError:import skeleton as SK
    return SK

def envelope(k,a,mid,b,amplitude):
    """C2 continuous pitch: neutral -> down -> neutral, exact native ticks."""
    if not a<=k<=b:return 0.
    u=(k-a)/(mid-a) if k<=mid else (b-k)/(b-mid)
    u=min(1.,max(0.,u))
    return amplitude*u**3*(10-15*u+6*u*u)

def pitch_at(gestures,k):
    active=[g for g in gestures if g['a']<k<g['b']]
    if len(active)>1:raise ValueError('overlapping independently requested head gestures need choreography')
    if not active:return 0.
    g=active[0];return envelope(k,g['a'],g['mid'],g['b'],g['deg'])

def speech_obligation(plan,a,at):
    """Exact source event/timing record; does not assert sound or actor lips."""
    if a.get('verb') not in ('speak','shout','listen'):raise ValueError('unsupported speech/listener verb')
    e=next((e for e in plan.get('reader',{}).get('events',[]) if e['id']==a.get('event')),None)
    if not e or e['actor']!=a['actor'] or e['verb']!=a['verb'] or e.get('target')!=a.get('target') or e.get('words')!=a.get('words'):
        raise ValueError('speech/listener source event identity missing or inconsistent')
    t=plan['timing']['actions'][a['id']]
    return dict(request=a['id'],event=e['id'],source=dict(unit=e['unit'],quote=e['quote']),actor=e['actor'],target=e['target'],role='speaker' if a['verb'] in ('speak','shout') else 'listener',
                words=e.get('words'),native_range=[at(i) for i in t['f']],effect=at(t['effect']),physical_status='HOLD',
                missing=['exact authorized timed audio/phoneme witness or separately approved narrator-recount intent','actual facial/eye and lip articulation or explicit non-lip-sync treatment','independent source and rendered performance review'])

def matrix(q):
    w,x,y,z=np.asarray(q,float);n=w*w+x*x+y*y+z*z
    if not math.isfinite(n) or abs(n-1)>2e-5:raise ValueError('non-unit head joint quaternion')
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def measured_head(motion,actor,first,last):
    """Read actual rendered-native local joint rotations, never producer tracks."""
    SK=skeletal_module()
    if motion['format']!='motion-3' or not 0<=first<last<motion['samples_n']:raise ValueError('exact native motion interval required')
    rows=[]
    for k in range(first,last+1):
        row=motion['samples'][k]
        if row['i']!=k or actor not in row['actors']:raise ValueError('missing actor/sample in head measurement')
        loc=row['actors'][actor]['local'];angles=[]
        for joint in ('neck','head'):
            m,err=SK.movements(joint,matrix(loc[joint]))
            if not math.isfinite(err) or err>.01:raise ValueError('actual head rotation cannot be decomposed')
            angles.append([m.get('turn',0.),m.get('flex',0.)])
        rows.append(np.array(angles).sum(axis=0))
    return np.asarray(rows)

def directed_residual(motion,request,skeleton):
    """Measured pitch residual over an independently derived target direction.

    Rebuild neutral head origin from the pinned rig and actual chest frame;
    target is the other person's actual native head location. This is a head
    direction check, not eye-tracking or proof of intention.
    """
    SK=skeletal_module()
    actor=request['actor'];other=request['target']['person'];a,b=request['i']
    actual=measured_head(motion,actor,a,b);n=b-a;q=max(1,round(n/3));res=[];yaw_err=[]
    chain=['chest']
    while SK.PARENT[chain[0]]!='pelvis':chain.insert(0,SK.PARENT[chain[0]])
    for k,ang in zip(range(a,b+1),actual):
        r=motion['samples'][k]['actors'][actor];R=matrix(r['root']['q'])
        for joint in chain:R=R@matrix(r['local'][joint])
        origin=np.asarray(r['joints']['neck'])+R@np.asarray(skeleton.offset['head'])
        target=np.asarray(motion['samples'][max(0,k-1)]['actors'][other]['joints']['head'])
        v=R.T@(target-origin)
        turn=-math.degrees(math.atan2(v[0],v[2]));flex=math.degrees(math.atan2(-v[1],math.hypot(v[0],v[2])))
        def smooth(u):
            u=min(1.,max(0.,u));return u**3*(10-15*u+6*u*u)
        w=smooth((k-a)/q)*smooth((b-k)/q)
        res.append(float(ang[1]-w*flex));yaw_err.append(float(abs(ang[0]-w*turn)))
    return np.asarray(res),np.asarray(yaw_err)
