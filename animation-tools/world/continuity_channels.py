"""Narrow independently measured source look + undirected nod compatibility.

A head turn and a nod share pitch, but the native solver adds a bounded nod
envelope to the exact head-direction curve. Accept this specific composition
only after re-deriving both channels against the actual native local rotations
and target geometry; never generalize to two nods or different gaze targets.
No eye fixation, facial drawing, source approval or physical release inferred.
"""
import math
import numpy as np
from motion import actions as A, performance as PERF

# Native rotations are serialized as normalized local quaternions. 0.02 deg
# reconciles finite FK decomposition/encoding error, not a creative tolerance.
ANGLE_ERROR_DEG=.02

def candidate(actions):
    return len(actions)==2 and all(a.get('role')=='told' for a in actions) and sum(a.get('verb') in ('look','notice') for a in actions)==1 and sum(a.get('verb')=='nod' for a in actions)==1

def compatible(actions,stage,motion,*,clock):
    if not candidate(actions):return None
    look=[a for a in actions if a.get('verb') in ('look','notice')]
    nod=[a for a in actions if a.get('verb')=='nod']
    look,nod=look[0],nod[0]
    who=look.get('actor');target=look.get('target')
    if not who or not target or target==who or nod.get('actor')!=who or nod.get('target') is not None:return None
    if any(not isinstance(a.get('prov'),dict) or a['prov'].get('kind')!='source' for a in (look,nod)):return None
    try:
        def request(a,verb,t):
            r=[r for r in stage['requests'] if r['id']==a['id']]
            if len(r)!=1:return None
            r=r[0]
            if (r['actor'],r['verb'],r['target'])!=(who,verb,t):return None
            states=[q for q in motion['state'][who] if q.get('request')==a['id']]
            if len(states)!=1 or states[0]['action']!=verb or states[0]['i']!=r['i']:return None
            if verb=='look' and states[0].get('attention')!=t:return None
            if verb=='nod' and states[0].get('attention') is not None:return None
            return r
        L=request(look,'look',{'person':target});N=request(nod,'nod',None)
        if L is None or N is None:return None
        low=max(L['i'][0],N['i'][0]);high=min(L['i'][1],N['i'][1])
        last=high if high==clock.terminal_i else high-1
        if not 0<low<last<clock.samples_n:return None
        # Exact solver envelopes from the separately source-bound stage requests.
        lp=A.phases(L);np_=A.phases(N);hz=float(clock.hz)
        a=lp['turn_to'][0];b=max(lp['turn_to'][1],a+round(.15*hz));c=L['i'][1];d=min(clock.terminal_i,c+round(.4*hz))
        na,nb=N['i'];mid=np_['down'][1];amp=N.get('params',{}).get('nod_deg',12.)
        if type(amp) not in (int,float) or not math.isfinite(amp) or not 5<=amp<=25:return None
        measured=PERF.measured_head(motion,who,low,last)
        errs=[];aim=[];pitch=[]
        for k,z in zip(range(low,last+1),measured):
            r=motion['samples'][k]['actors'][who];previous=motion['samples'][k-1]['actors'][target]
            R=PERF.matrix(r['root']['q'])
            for joint in ('spine1','spine2','chest'):R=R@PERF.matrix(r['local'][joint])
            # Undo only the actual neck rotation to recover the head origin
            # before gaze. Rest offset is the same native head-neck geometry,
            # not a guessed character dimension.
            delta=np.asarray(r['joints']['head'],float)-np.asarray(r['joints']['neck'],float)
            neutral=np.asarray(r['joints']['neck'],float)+R@PERF.matrix(r['local']['neck']).T@R.T@delta
            v=R.T@(np.asarray(previous['joints']['head'],float)-neutral)
            if not np.all(np.isfinite(v)) or np.linalg.norm(v)<1e-8:return None
            w=float(A.ease((k-a)/max(1,b-a))*(1-A.ease((k-c)/max(1,d-c))))
            turn=-math.degrees(math.atan2(v[0],v[2]));flex=math.degrees(math.atan2(-v[1],math.hypot(v[0],v[2])))
            gesture=PERF.envelope(k,na,mid,nb,amp)
            expected=np.array([w*turn,w*flex+gesture]);errs.append(float(np.max(np.abs(expected-z))));aim.append(w);pitch.append(gesture)
        if max(errs)>ANGLE_ERROR_DEG or max(aim)<=0 or max(pitch)-min(pitch)<=.1:return None
        return dict(primary=nod['id'],channels=[
            dict(channel='head-direction',action=look['id'],source=look['prov'],target=target),
            dict(channel='bounded-nod-pitch',action=nod['id'],source=nod['prov'])],
            measurement=dict(i=[low,last],max_native_angle_error_deg=max(errs),tolerance_deg=ANGLE_ERROR_DEG,
                authority='NATIVE_HEAD_PROXY_NOT_EYE_OR_ART_PROOF'))
    except (Exception,SystemExit):
        # Unsupported or incomplete source/metric/native proof is an explicit
        # caller HOLD. Never substitute a synthetic pose.
        return None
