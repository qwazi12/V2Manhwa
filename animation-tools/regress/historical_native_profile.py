"""Actual current historical mapping and canonical department request controls.
All data-only, no historical files, images, observer or provider."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from assets import historical_character_roles as HR,historical_character_readoption as HCR,historical_character_archive as HCA,historical_character_observation as HCO,design_adoption as DA,component_catalog as CC
from studio import historical_character_planning as PL,production_contract as P,native_character_contract as NC
import f_historical_character_readoption as F
from motion import worker as W
class Tests(unittest.TestCase):
    def data(self):
        archive,ap,source,sp,design,dp,cs=F.Tests().fixture();work=HCR.jobs(archive,ap,source,sp,design,dp,cs);wp=F.Tests().pin(HCR.KIND,'work')
        actor=work['actor'];rs=HR.mapping(archive,ap,work,wp,actor)
        c2=dict(format=DA.RECIPE,job_set=wp,pack=ap,actor=actor,canonical_entity=work['entity'],state=work['state'],holds=[],art_approved=False,production_release=False,design_set={},character_sheet={},bindings=[dict(role=k[1],raw=x['candidate'],job=x['job'],file=DA.viewfile(k[1])) for k,x in rs.items() if k[0]=='design-view-materialized'])
        gp=F.Tests().pin(HCO.GEOM,'geom');sh=F.Tests().pin('character-sheet','sheet');sk=F.Tests().pin('skeleton','rig')
        gj=[dict(role=k[1],side=k[2],view=k[3],subject={'actor':actor,'canonical_entity':work['entity']},id=W.sha(W.canon(k)),component={'geometry':'current'}) for k in rs if k[0]=='component-materialized']
        geom=dict(format=HCO.GEOM_RULE,model=None,provider_authorized=False,component_basis=dict(state=work['state'],source_record=sp,sheet=sh,skeleton=sk),jobs=gj)
        c3=dict(format=CC.RECIPE,art_approved=False,production_release=False,base_catalog={},multiview=dict(candidate_pack=wp,job_set=gp,actor=actor,state=work['state'],entries=[dict(role=j['role'],side=j['side'],view=j['view'],raw=rs[('component-materialized',j['role'],j['side'],j['view'])]['candidate'],job=j['id'],component=j['component'],art={'file':'component-'+j['id']+'.png'}) for j in gj]))
        return archive,ap,work,wp,actor,sp,c2,c3,geom,gp,sh,sk
    def test_exact_current_roles_no_old_approvals(self):
        archive,ap,work,wp,actor,sp,c2,c3,geom,gp,sh,sk=self.data()
        M=HR.current_recipes(archive,ap,work,wp,actor,c2,c3,geom,gp);self.assertEqual(len(M['C2']),2);self.assertEqual(len(M['C3']),1);self.assertTrue(all(r['candidate']['kind']==HCA.CANDIDATE for r in M['C2']+M['C3']))
        for mutation in ('missing','duplicate','foreign','old','geometry','state','signature'):
            archive,ap,work,wp,actor,sp,c2,c3,geom,gp,sh,sk=self.data()
            if mutation=='missing':c2['bindings'].pop()
            if mutation=='duplicate':c3['multiview']['entries']*=2
            if mutation=='foreign':c3['multiview']['actor']='other'
            if mutation=='old':c2['bindings'][0]['raw']=archive['transfer'][0]['source']
            if mutation=='geometry':c3['multiview']['entries'][0]['component']={'geometry':'old'}
            if mutation=='state':work['state']='other'
            if mutation=='signature':c2['design_set']['approval']={'by':'prior-owner'}
            with self.assertRaises(ValueError):HR.current_recipes(archive,ap,work,wp,actor,c2,c3,geom,gp)
    def test_closed_department_requests(self):
        archive,ap,work,wp,actor,sp,c2,c3,geom,gp,sh,sk=self.data()
        stage={p['id']:'s-'+p['id'] for p in [ap,wp,sp,gp,sh,sk,*[j['candidate'] for j in work['jobs']]]}
        tr=PL.transfer_requests(archive,ap,actor,stage);self.assertEqual(len(tr['requests']),3);self.assertTrue(all(q['inputs']==[ap['id']] and q['mode']==HCA.CANDIDATE for q in tr['requests']))
        for group,phase in (('design-view-materialized','C2'),('component-materialized','C3')):
            rows=[x for x in work['jobs'] if x['role']['kind']==group];subs={x['job']:F.Tests().pin('data','ob-'+str(n)) for n,x in enumerate(rows)};stage2=stage|{p['id']:'s-'+p['id'] for p in subs.values()}
            if phase=='C2':glob=F.Tests().pin('data','global');stage2['global']='s-global';extra=dict(global_measurement=glob)
            else:extra=dict(geometry=geom,geometry_pin=gp,sheet=sh,skeleton=sk)
            d=PL.observation_requests(archive,ap,work,wp,actor,sp,subs,stage2,phase=phase,**extra)
            self.assertEqual(len(d['requests']),len(rows)+2);self.assertTrue(d['current_independent_review_required']);self.assertFalse(d['media_authorized']);self.assertTrue(all(q['mode'] in HCO.MODES for q in d['requests']))
            bad=copy.deepcopy(subs);bad.pop(next(iter(bad)))
            with self.assertRaises(ValueError):PL.observation_requests(archive,ap,work,wp,actor,sp,bad,stage2,phase=phase,**extra)
        rp=F.Tests().pin(DA.RECIPE_KIND,'c2-recipe');stage['c2-recipe']='s-c2';m=PL.materialization_requests(archive,ap,work,wp,actor,c2,rp,stage,phase='C2');self.assertEqual(len(m['requests']),2)
        self.assertTrue(all(q['inputs'][0]==rp['id'] for q in m['requests']))
        with self.assertRaises(ValueError):PL.materialization_requests(archive,ap,work,wp,actor,dict(c2,bindings=[]),rp,stage,phase='C2')
    def test_canonical_graph_no_future_pack_cycle(self):
        cast=['hero','friend'];q=P.requirements('chapter-package','wordless',cast,[24,48,60],character_mode='native-reuse')
        self.assertNotIn('asset-pack@hero',q['design-work-orders'].direct);self.assertEqual(sum(k.startswith('pose-evidence@') for k in q),90)
        self.assertFalse(any(k.startswith(('design-provider-','component-provider-')) for k in q));self.assertIn('historical-prior-manifests',q);self.assertTrue(q['historical-prior-manifests'].many)
        for a in cast:
            for name,mode in (('design-observation',HCO.C2_MODE),('component-observation',HCO.C3_MODE),('design-recipe',HCO.C2_RECIPE_MODE),('component-recipe',HCO.C3_RECIPE_MODE),('historical-component-geometry',HCO.GEOM)):
                self.assertEqual(P.expected_coordinator(name+'@'+a,character_mode='native-reuse',source_mode='chapter-package'),mode)
            self.assertEqual(q['design-view@'+a].any_direct,('historical-design-candidate@'+a,));self.assertEqual(q['component-materialized@'+a].any_direct,('historical-component-candidate@'+a,))
        # Every required edge exists and no dependency cycle.
        active=set();done=set()
        def visit(k):
            self.assertNotIn(k,active)
            if k in done:return
            active.add(k)
            for v in q[k].direct+q[k].ancestors+q[k].any_direct+q[k].any_ancestors+q[k].guard_direct:self.assertIn(v,q);visit(v)
            active.remove(k);done.add(k)
        for k in q:visit(k)
if __name__=='__main__':unittest.main()
