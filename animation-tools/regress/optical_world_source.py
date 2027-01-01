"""Exact native optical world lineage, real two numerical source controls.

No real optical source art, renderer or device. The independently approved
world/state artifacts are metadata fixtures only; the actual selected
worker still requires every live upstream proof and media authorization.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run as _bootstrap_runner
from render import optical_production as OP
from regress.f6_motion import fixture,numeric_skeleton,S
from world import approved_native_state_join as NJ,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW
from studio import production_contract as C
from manifest import Manifest
from motion import worker as W
import keys

class Tests(unittest.TestCase):
    def test_two_current_native_world_ledgers(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner'})
                m=Manifest(home/'manifest.json',project='world-optical-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                p,_,stage=fixture(k);rigs={n:numeric_skeleton(base,n) for n in ('small','tall')};M,cam,why=S.solve_bundle(stage,rigs,width=160,height=120);self.assertIsNotNone(M,why)
                def put(i,kind,d,parents=(),guards=(),draft=False):
                    f=home/(i+'.json');f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,f.name,parents=parents,guard_parents=guards,draft=draft)
                def pin(i):return PC.pin(m.d['artifacts'][i])
                put('source','data',dict(format='fixture-original',text=p['source']));m.source('DISPOSABLE original numerical metadata test',True,people['owner'])
                put('story','story-source',p['source'],['source']);put('reading','story-reading',dict(fixture=True),['story']);put('plan','plan-2',p,['story','reading']);put('stage','stage',stage,['plan']);put('motion','motion',M,['stage','plan']);put('camera','camera',cam,['motion','stage','plan'])
                ids=['story','reading','plan','stage','motion']
                doc=dict(format=SP.NATIVE_FORMAT,context={i:pin(i) for i in ('story','plan','stage','motion')},reading=pin('reading'),project_identity=m.source_scope()['identity'])
                put('directive-evidence',SP.KIND,doc,ids);put('general-evidence',SP.KIND,doc,ids)
                self.assertEqual(pin('directive-evidence')['sha256'],pin('general-evidence')['sha256'])
                put('directives','world-directives',dict(fixture=True),['plan','stage','motion','directive-evidence'])
                join=dict(format=NJ.RULES,current_source_event=m.d['source']['event'],authority='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY',production_release=False,
                          roles={**{i:pin(i) for i in ('reading','plan','stage','motion','camera','directives')},'source':pin('story')})
                put('join',NJ.KIND,join,[*ids,'camera','directives'])
                def rqpin(i):
                    r=pin(i);r['fingerprint']=r.pop('fp');return r
                q=dict(inputs={'movement':rqpin('motion'),'camera':rqpin('camera')})
                put('request','renderrequest',q,['motion','camera'],['join'])
                put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                # Actual canonical graph establishes only directive evidence
                # as source state ancestry. The generic class is separate.
                roles=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated',render_mode='optical')
                ancestors=C.closure(roles,{i:set(v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct) for i,v in roles.items()})
                self.assertIn('world-directive-evidence',ancestors['render-request'])
                # Before graph correction, world-source-proof's role bound
                # only the generic evidence which wasn't in its request ancestry.
                self.assertNotIn('world-source-evidence',ancestors['render-request'])
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence','general-evidence'],[])
                self.assertNotIn('directive-evidence',live._upstream('request'));self.assertIn('directive-evidence',live._all_upstream('request'))
                self.assertNotIn('general-evidence',live._all_upstream('request'))
                self.assertEqual(OP.world_source(live,c,rec,'request','baseline','directive-evidence'),pin('directive-evidence'))
                with self.assertRaisesRegex(ValueError,'directive evidence'):OP.world_source(live,c,rec,'request','baseline','general-evidence')
                # Actual raw producer reaches exact world binding first;
                # a foreign selected artifact must not reach renderer request
                # verification or source pixel access even with simulated
                # upstream standing and media-scope boundary.
                put('depth',OP.N.KIND,dict(fixture=True),['request'])
                put('delivery',OP.DELIVERY,dict(fixture=True),['source'])
                raw_ids=['request','baseline','depth','general-evidence','delivery']
                ll,cc,rr=CW.selected_tree(m,R,project,raw_ids,[])
                with patch.object(OP,'selected',return_value=(ll,cc,rr)),patch.object(OP.Q.D,'verified_request',side_effect=AssertionError('not before world binding')),patch.object(OP.RW,'read_png',side_effect=AssertionError('no media')):
                    with self.assertRaisesRegex(ValueError,'directive evidence'):OP.prepare_raw(m,R,project,raw_ids,[],{})
                # Even an approved same-byte general ledger attached merely
                # as a guard on the join cannot replace exact selected source.
                put('join',NJ.KIND,join,[*ids,'camera','directives'],['general-evidence'])
                put('request','renderrequest',q,['motion','camera'],['join']);put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence','general-evidence'],[])
                self.assertIn('general-evidence',live._all_upstream('request'))
                self.assertEqual(OP.world_source(live,c,rec,'request','baseline','directive-evidence'),pin('directive-evidence'))
                with self.assertRaises(ValueError):OP.world_source(live,c,rec,'request','baseline','general-evidence')
                # Native join cannot be passed as source-selected geometry.
                put('request','renderrequest',q,['motion','camera','join']);put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence'],[])
                with self.assertRaisesRegex(ValueError,'guard only'):OP.world_source(live,c,rec,'request','baseline','directive-evidence')
                # Wrong/foreign current readback; exact selected identity is
                # independently checked even when its kind and bytes match.
                put('request','renderrequest',q,['motion','camera'],['join']);put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                broken=copy.deepcopy(join);broken['roles']['directives']['id']='foreign'
                put('join',NJ.KIND,broken,[*ids,'camera','directives'],['general-evidence']);put('request','renderrequest',q,['motion','camera'],['join']);put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence'],[])
                with self.assertRaises(ValueError):OP.world_source(live,c,rec,'request','baseline','directive-evidence')
                put('join',NJ.KIND,join,[*ids,'camera','directives'],['general-evidence']);put('request','renderrequest',q,['motion','camera'],['join']);put('baseline','bloodshotlayers',dict(fixture=True),['request'])
                # Current actual producer immediately stops before independent
                # source/pixel reads on a wrong canonical world ledger.
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence','general-evidence'],[])
                m.source('DISPOSABLE revoked source consent',False,people['owner'])
                live,c,rec=CW.selected_tree(m,R,project,['request','baseline','directive-evidence'],[])
                with self.assertRaises(PC.Hold):OP.world_source(live,c,rec,'request','baseline','directive-evidence')
                print('OPTICAL WORLD SOURCE',k,M['samples_n'],'exact selected directive ledger, guard join',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
