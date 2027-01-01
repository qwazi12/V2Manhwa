"""Bounded authored free-reach waypoint search, numerical diagnostic only.

A waypoint is an explicit joint-angle offset at a fixed fraction of the
existing source free phase. Two eased joint-coordinate segments preserve
the required endpoints. Quintic weights are C2; actual changing body rows
are checked at native ticks and on the separately defined interpolant,
not claimed to be C2 measured physical motion.
No modification to source acquire/release, stance, handle, temporal clock,
digit grip or hard joint/rate limits. Every trial is independently checked
by the actual coupled solver, including its continuous capsule interpolant.
"""
import copy
from motion import aperture_joint_bridge as B
from motion import coupled_aperture as C, worker as W
from world import native_aperture as N
from character import skeleton as SK

FORMAT='aperture-free-waypoint-authoring-1'
RESULT='aperture-free-waypoint-candidate-1'
MAX_OPTIONS=12
need=B.need;wait=B.wait

def check_option(o,side,d):
    need(type(o) is dict and set(o)=={'numerator','denominator','offsets_deg'},'invalid waypoint option')
    n,k=o['numerator'],o['denominator'];need(type(n) is int and type(k) is int and 2<=k<=12 and .2<=n/k<=.8,'waypoint must lie in bounded interior of source phase')
    allowed={side+'shoulder':{'flex','abd','rot'},side+'elbow':{'flex','pron'},side+'wrist':{'flex','dev'}}
    z=o['offsets_deg'];need(type(z) is dict and z and set(z)<=set(allowed),'foreign waypoint arm joint')
    for j,v in z.items():
        need(type(v) is dict and v and set(v)<=allowed[j] and all(N.A.finite(x) and abs(x)<=d for x in v.values()),'unsupported waypoint axis or beyond authored offset')
    need(any(abs(x)>1e-9 for v in z.values() for x in v.values()),'zero offset is not new waypoint')

def validate(author,prior,pin,bridge_author,side):
    need(type(author) is dict and set(author)=={'format','authority','prior_bridge','source_ref','side','max_abs_offset_deg','options'},'invalid exact waypoint author fields')
    need(author['format']==FORMAT and author['authority']=='AUTHOR_BOUNDED_FREE_WAYPOINT_CANDIDATE' and author['prior_bridge']==pin and pin['kind']==B.KIND and pin['sha256']==W.sha(W.canon(prior)+b'\n'),'foreign prior actual bridge')
    need(prior['status']=='HOLD_ACTUAL_BRIDGE_PATH' and prior['faults'] and not prior['event_tracks'],'exact prior failed bridge required')
    need(author['side']==side and side in ('L','R') and isinstance(author['source_ref'],str) and len(author['source_ref'].strip())>=12,'missing source side/author provenance')
    d=author['max_abs_offset_deg'];need(N.A.finite(d) and 0<d<=30,'invalid bounded authored angles')
    opts=author['options'];need(type(opts) is list and 1<=len(opts)<=MAX_OPTIONS and len({N.digest(o) for o in opts})==len(opts),'missing/duplicate or excessive authored waypoint roster')
    for o in opts:check_option(o,side,d)
    B.Bridge(bridge_author)
    return opts

class Waypoint(B.Bridge):
    def __init__(self,a,option):
        super().__init__(a);self.option=copy.deepcopy(option);self.phase_ticks={}
    def phase_pose(self,sk,base,side,endpoint,i,life):
        check_option(self.option,side,30.)
        ap,cl,op,wd=[life[k] for k in ('approach_i','close_i','open_i','withdraw_i')]
        # Same geometric path direction from instantaneous base to exact
        # endpoint on both free phases; withdrawal traverses it backwards.
        if i<=cl:span=cl-ap;t=i-ap;phase='approach'
        else:span=wd-op;t=wd-i;phase='withdraw'
        need(span>=2 and 0<=t<=span,'waypoint cannot change exact source grip phase')
        n,k=self.option['numerator'],self.option['denominator']
        p=(span*n+k//2)//k
        wait(0<p<span,'waypoint rounds to a free phase endpoint')
        self.phase_ticks[phase]=ap+p if phase=='approach' else wd-p
        # Independent actual FK and unchanged hard limits at the explicit
        # interior knot; no offset to any hand digit or non-arm joint.
        q,_,_=super().pose(sk,base,side,endpoint,p/span)
        q,_,_=B.READY.ready_row(sk,q,self.option['offsets_deg'])
        if t<=p:return super().pose(sk,base,side,q,C.ease(t/p))
        # Blend exact local arm coordinates from waypoint to solved endpoint,
        # preserving actual current non-arm pose rather than a stale frame.
        return super().pose(sk,q,side,endpoint,C.ease((t-p)/(span-p)))
    def evidence(self):
        return dict(super().evidence(),source_waypoint=self.option,phase_ticks=self.phase_ticks)
    def rates(self,sk,side,rows):
        return dict(super().rates(sk,side,rows),source_waypoint=self.option,phase_ticks=self.phase_ticks)

def run(src,reading,plan,layout,scope,state,statepin,handle_author,stance,prior_stance,stancepin,ready_author,prior_ready,readypin,bridge_author,prior_bridge,bridgepin,author,paths):
    opts=validate(author,prior_bridge,bridgepin,bridge_author,ready_author['side'])
    args=(src,reading,plan,layout,scope,state,statepin,handle_author,stance,prior_stance,stancepin,ready_author,prior_ready,readypin,bridge_author,paths)
    baseline=B.run(*args)
    need(B.PC.same(baseline,prior_bridge),'prior actual bridge differs from independent source replay')
    trials=[];chosen=None;tracks=[]
    # Deterministic bounded candidate order, no arbitrary continuous search.
    for opt in sorted(opts,key=lambda z:(sum(v*v for a in z['offsets_deg'].values() for v in a.values()),N.digest(z))):
        d=B.run(*args,waypoint_option=opt)
        trials.append(dict(option=opt,status=d['status'],faults=d['faults']))
        if d['status']=='NUMERIC_COUPLED_BRIDGE_CANDIDATE':
            chosen=opt;tracks=d['event_tracks'];break
    return dict(format=RESULT,prior_bridge=bridgepin,prior_faults=baseline['faults'],trials=trials,chosen=chosen,event_tracks=tracks,status='NUMERIC_COUPLED_WAYPOINT_CANDIDATE' if chosen else 'HOLD_NO_AUTHORED_CLEAR_WAYPOINT',production_release=False,physical_force_approved=False,visual_verified=False,holds=['unapproved authored free-reach numeric interpolation only','actual pressure/material anatomy, force, source visual pose and production approval held'])
