"""Current source-semantic exposure -> specific preapproved part-paint use.

Pure structural replay; never reads pixels or grants approval. The caller's
current independently gated XS and production job/returned-cel records remain
mandatory. Copy identity/independent visual judgement are separate.
"""
from bisect import bisect_right
from collections import defaultdict
from finish import cel_performance_binding as CB,production_cels as PC

need=PC.need
ROLES=('head','Lhand','Rhand')
class Exposure:
    def __init__(self,xsheet):
        self.sem=xsheet.get('source_semantics')
        self.by={};self.draw={}
        if self.sem is None:return
        sem=self.sem
        need(type(sem['grid']) is int and sem['grid']>0 and PC.hx(sem['source_plan_sha256']),'invalid current source-semantic exposure')
        need(sem['mouth_policy']=='NO_ACTOR_LIP_SYNC_NARRATOR_OR_WORDLESS','unsupported semantic mouth mode, no proxy')
        grouped=defaultdict(list)
        for a,rows in xsheet['drawings'].items():
            for d in rows:
                key=(a,d['shot'],d['id']);need(key not in self.draw,'duplicate current semantic drawing')
                self.draw[key]=d
        for r in sem['boundaries']:
            a,s,i=r['actor'],r['shot'],r['i']
            need(type(i) is int and i%sem['grid']==0 and (a,s,f'{a}@{i}') in self.draw and set(r['state'])==set(ROLES),'source semantic boundary lacks exact drawing or state')
            grouped[a,s].append(r)
        for k,rows in grouped.items():
            ts=[r['i'] for r in rows];need(ts==sorted(set(ts)),'duplicate/reordered source semantic boundaries')
            self.by[k]=(ts,rows)
    def state(self,a,s,i,role):
        need((a,s) in self.by,'missing exact source actor/shot semantic state')
        ts,rows=self.by[a,s];n=bisect_right(ts,i)-1
        need(n>=0,'no current source semantic state at drawing tick')
        return rows[n]['state'][role]
    def bind(self,j):
        perf=j.get('source_performance');role=CB.roles(j['part'])
        if self.sem is None:
            need(perf is None,'semantic job cannot use an unbound legacy exposure')
            return None
        transparent=j.get('state') in ('absent','out')
        need(j.get('disposition')==('TRANSPARENT_ONLY' if transparent else 'PAINT_CANDIDATE'),'source semantic workorder disposition contradicts visible native use')
        if role is None or transparent:
            need(perf is None,'foreign source performance payload on non-performance or transparent part')
            return None
        need(isinstance(perf,dict),'source-semantic part lacks current exact performance work order')
        sem=self.sem;a,s,i=j['actor'],j['shot'],j['i'];drawn=j['drawn_i'];g=sem['grid'];k=i//g*g
        d=self.draw.get((a,s,j['drawing']))
        need(d is not None and drawn==d['i'] and drawn<=k<d['until'],'source-semantic drawing stale or foreign to current exact held exposure')
        now=self.state(a,s,k,role);prev=self.state(a,s,drawn,role)
        need(PC.same(now,prev),'source-semantic change inside stale held raster')
        want=dict(authority='SOURCE_BOUND_PAINT_REQUIREMENTS_ONLY',source_plan_seal=sem['source_plan_sha256'],plan_actor=a,role=role,source_grid_i=k,body_drawn_i=drawn,source_state=now,mouth_policy=sem['mouth_policy'],actual_visual_approval=False)
        need(all(z in perf and PC.same(perf[z],v) for z,v in want.items()),'current semantic raster state differs from exact approved exposure')
        ref=perf['source_plan'];identity=perf['actor_binding']
        need(type(ref) is dict and PC.hx(ref.get('sha256')) and perf['asset_actor']==identity['asset_actor'] and perf['canonical_entity']==identity['canonical_entity'],'foreign semantic source/actor identity')
        refs=perf['source_refs']
        if role=='head':
            from finish import performance_exposure as PE
            owed={now['expression_role'],'eyes-'+now['eyes'],'head-turn','head-tilt'}
            for t in now['transitions']:
                if t['field']=='expression':owed.update((PE.expression_role(t['from_value']),PE.expression_role(t['to_value'])))
                if t['field']=='eyes':owed.update(('eyes-'+t['from_value'],'eyes-'+t['to_value']))
            need(None not in owed and set(refs)==owed and isinstance(perf['directional_view'],dict),'source expression/eye/directional reference scope differs')
        else:
            owed={':'.join((role[0],f,now['pose'])) for f in ('palm','back')}
            need(set(refs)==owed and perf['directional_view'] is None,'source side-specific hand pose reference scope differs')
        return perf

    def workorder(self,request,jobset):
        """Native source-semantic jobs must use the same exact current request
        role and approved pack roster, never an equivalent-looking actor pack."""
        if self.sem is None:return
        def norm(q):
            return dict(id=q['id'],kind=q['kind'],version=q['version'],fp=q['fingerprint'],sha256=q['sha256'])
        for role,r in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
            need(PC.same(jobset['inputs'][role],norm(request['inputs'][r])),'source semantic workorder from foreign current render request')
        packs=jobset['packs'];want=[norm(r) for r in request['inputs']['designs']]
        need(len(packs)==len(want) and len({r['id'] for r in want})==len(want) and PC.same(sorted(packs.values(),key=lambda x:x['id']),sorted(want,key=lambda x:x['id'])),'source semantic workorder from foreign approved asset pack')
