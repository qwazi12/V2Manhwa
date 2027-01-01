"""Compact independent per-prop continuity evidence, no physics/render claims."""
from collections import defaultdict
import numpy as np
from world import actor_state as ACT,source_state_effects as SSE
from gates import motion_camera as MC
from plan import schema as PS

def need(x,msg):
    if not x:raise ValueError(msg)
def raw_transform(o,k):
    t=o['transforms'][0 if o['static'] else k]
    return dict(p=t['p'],q=t['q'])

class Scope:
    def __init__(self,P,S,M,AP,AT,props,objs,shapes,grips,clock,per,camera,fixed_supports=None):
        self.P=P;self.S=S;self.M=M;self.objs=objs;self.shapes=shapes;self.grips=grips;self.clock=clock;self.per=per;self.props=props
        self.last={};self.result={};self._holds={};self.cuts={s['i'][0] for s in S['shots'][1:]};self.native_grip={};self.proj={};self.events=defaultdict(list)
        src=ACT.ids(P['source']['units'],'source units')
        pprops=ACT.ids(P['props'],'plan props');self.fixed=fixed_supports or {}
        need(set(pprops)==set(props)|set(self.fixed) and not set(props)&set(self.fixed),'source/movable/fixed scope differs')
        need(P['source']['sha256']==PS.sha(P['source']['units']),'sealed source units digest changed')
        for act in P['actions']:
            if act.get('target') in props:
                k=clock.sample_i(P['timing']['actions'][act['id']]['effect']*per)
                self.events[(act['target'],k)].append(dict(action=act['id'],verb=act['verb'],actor=act['actor'],recipient=act.get('recipient'),event=act.get('event'),source=act['prov']))
        for pid,p in pprops.items():
            if pid in self.fixed:continue
            prov=p.get('prov') or {};anchor=None
            if prov.get('kind')=='source':anchor=SSE.source_anchor(src,prov['unit'],prov['quote'],prov.get('span'))
            # Catalogue owner is not current holder. It is observation only.
            self.result[pid]=dict(source_anchor=anchor,catalogue_owner=p.get('owner'),native_asset=dict(shape=props[pid]['shape'],mass=props[pid]['mass'],material=props[pid].get('material')),segments=[],transitions=[],cuts=[],holds=[])
            self.hold(pid,0,clock.terminal_i,'independently approved original prop design/source material, hidden geometry and actual visual/contact evidence missing')
            self.hold(pid,0,clock.terminal_i,'native sample geometry does not establish swept collision, load or contact force')
            G=M['things'][pid].get('grip_state')
            if G is not None:self.native_grip[pid]=ACT.partition(clock,G,pid+' native grip/support state')
        if camera is not None:
            _,shots,_,w,h=MC.initial_parents(camera,S,M,P)
            need(set(camera['samples'])==set(shots) and [(r['id'],r['i']) for r in camera['shots']]==[(k,v['i']) for k,v in shots.items()],'camera exact shot roster differs')
            for sid,s in shots.items():
                for row in MC.ticks(camera['samples'][sid],*s['i']):
                    self.proj[row['i']]=(sid,MC.read_projection(row,w,h)['M'],w,h)
    def hold(self,pid,a,b,reason):
        # Contiguous repeated holds compacted; all ranges inclusive native ticks.
        holds=self.result[pid]['holds']
        prev=self._holds.get((pid,reason))
        if prev is not None and prev['i'][1]+1==a:prev['i'][1]=b
        else:
            row=dict(i=[a,b],reason=reason);holds.append(row);self._holds[(pid,reason)]=row
    def screen(self,pid,k):
        if k not in self.proj:return dict(status='UNRENDERED_TERMINAL' if k==self.clock.terminal_i else 'NO_CAMERA_MEASUREMENT')
        from world import background_plan as B
        sid,M,w,h=self.proj[k];t=raw_transform(self.objs[pid],k)
        V=self.shapes[pid][0]@B.rot(t['q']).T+np.asarray(t['p'])
        Q=np.column_stack((V,np.ones(len(V))))@M.T
        planes=np.column_stack((Q[:,2],Q[:,0],w*Q[:,2]-Q[:,0],Q[:,1],h*Q[:,2]-Q[:,1]))
        status='OUTSIDE_FRUSTUM' if any(np.max(planes[:,j])<0 for j in range(5)) else 'INSIDE_FRUSTUM' if np.min(planes)>0 else 'PARTIAL_OR_NEAR_PLANE'
        return dict(shot=sid,status=status,occlusion='UNKNOWN_NO_PIXEL_OR_OCCLUDER_PROOF')
    def state_at(self,pid,k):
        st=self.last[pid][1]
        return dict(i=k,state=st,transform=raw_transform(self.objs[pid],k),camera=self.screen(pid,k))
    def observe(self,pid,k,state,grips,supports,penetrates):
        mode=state['mode'];owner=state['owner'];side=(state.get('attachment') or {}).get('joint')
        side=side[0] if side else None
        support=None
        if pid in self.native_grip:
            r=self.native_grip[pid][k];support=r.get('support')
            need(r.get('holder')==owner and r.get('hand')==side,'native grip-state holder/side contradicts semantic prop '+pid+' tick '+str(k))
            if support is not None:
                need(any(x['id']==support for x in self.M['surfaces']),'unknown native named prop support '+pid)
                if support not in supports:self.hold(pid,k,k,'declared native support lacks measured full finite base containment')
            elif mode=='rest':self.hold(pid,k,k,'native rest support omitted')
        elif mode=='attached':self.hold(pid,k,k,'native grip/support state ledger missing; no measured attachment/load credit')
        if len(grips)>1:self.hold(pid,k,k,'shared grip overlap is not measured load transfer')
        if mode!='rest' and penetrates:self.hold(pid,k,k,'sampled finite surface crossing candidate needs independent swept/physical interference evidence')
        if mode=='free':self.hold(pid,k,k,'free prop path/contact/rotation needs independently authored physical evidence')
        if mode=='rest' and not supports:self.hold(pid,k,k,'rest prop lacks exact finite support containment')
        cur=dict(mode=mode,owner=owner,side=side,grips=sorted(x[2] for x in grips),measured_supports=sorted(supports),declared_support=support)
        q=self.result[pid];last=self.last.get(pid)
        if last is None or last[1]!=cur:q['segments'].append(dict(i=[k,k],**cur))
        else:q['segments'][-1]['i'][1]=k
        change=last and any(last[1][t]!=cur[t] for t in ('owner','mode','side'))
        if last and (k in self.cuts or change):
            pre=self.state_at(pid,k-1);post=dict(i=k,state=cur,transform=raw_transform(self.objs[pid],k),camera=self.screen(pid,k))
            if k in self.cuts:
                q['cuts'].append(dict(i=k,before=pre,after=post,authority='NATIVE_SCENE_CUT_NOT_VISIBILITY_OR_PHYSICAL_TRANSFER'))
            if change:
                events=self.events.get((pid,k),[])
                q['transitions'].append(dict(i=k,before=pre,after=post,source_actions=events))
                self.hold(pid,k-1,k,'ownership/mode transition needs independent actual contact/force and visible performance evidence')
                if not events:self.hold(pid,k-1,k,'no exact authored source action at transition; do not infer offscreen transfer')
                if last[1]['owner'] and owner and last[1]['owner']!=owner:
                    if not any(a['verb'] in ('give','take') for a in events):self.hold(pid,k-1,k,'cross-owner change lacks exact give/take action')
                    old_owner=last[1]['owner'];old_side=last[1]['side']
                    if not (any((a,b)==(old_owner,old_side) for a,b,_ in grips) or any((a,b)==(owner,side) for a,b,_ in self.grips[pid][k-1])):
                        self.hold(pid,k-1,k,'cross-owner change lacks shared native contact witness; no offscreen transfer credit')
        self.last[pid]=(k,cur)
    def finalize(self):
        for pid,q in self.result.items():
            need(self.last[pid][0]==self.clock.terminal_i,'incomplete per-prop native scope')
            if not self.proj:self.hold(pid,0,self.clock.terminal_i,'exact camera absent; no cut projection or visual proof')
        return dict(camera_measured=bool(self.proj),native_samples=[0,self.clock.terminal_i],rendered_camera_samples=[0,self.clock.terminal_i-1] if self.proj else None,props=self.result,fixed_source_supports=self.fixed,production_eligible=False)
