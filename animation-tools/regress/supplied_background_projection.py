"""Two unrelated inert registered source views. Metadata/refusal only."""
import tempfile,copy,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from world import supplied_background_projection as A
from regress import supplied_background_adoption as F
class Tests(unittest.TestCase):
    def fixture(self,root,k):
        m,put,_,_=F.Tests().fixture(root,k)
        d=A.W.exact_json(m.file('work').read_bytes(),'work')
        source,target=[j for j in d['jobs'] if j['scope']['role']=='background']
        put('req',A.SBA.REQUEST,{'not':'actual request'},['supplied','work'])
        put('obs',A.SBA.OBS,{'not':'actual observation'},['req','supplied','work'])
        put('ad',A.SBA.ADOPT,{'not':'actual adoption'},['obs','req','supplied','work'])
        u=source['uses'][0];o=A.SBA.plate_declaration('plate',source['id'],u)
        # Inert metadata source-role record, not a PNG and no actual approval.
        p=root/'plate.json';p.write_text('{"not":"actual source plate"}')
        ids=['ad','obs','req','supplied','work','layout','motion','camera','picture']
        m.register('plate','plate',p.name,parents=ids,shot=u['shot'],frames=[u['i'],u['i']])
        project=dict(name=m.project,stages=[dict(id='plate',run=['{py}',A.SBA.WORKER,A.SBA.PLATE],inputs=ids,makes=[o])])
        return m,put,project,source,target
    def test_two_registered_metadata_cross_view_requests(self):
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);m,put,p,s,t=self.fixture(root,k);u=t['uses'][0]
                read=Path.read_bytes
                def forbid(path):
                    if path.name in ('plate.json','supplied.bin'):raise AssertionError('no source media read')
                    return read(path)
                with patch.object(Path,'read_bytes',forbid):
                    d=A.request(m,p,'plate','work',t['id'],u)
                    self.assertEqual(d['target_use'],u);self.assertFalse(d['actual_pixels_verified']);self.assertFalse(d['production_release'])
                    self.assertNotEqual(d['target_guide']['camera'],d['source_guide']['camera'])
                    for field,val in [('state',dict(t['scope']['state'],lighting='foreign')),('palette',{}),('surfaces',[]),('camera',s['scope']['camera'])]:
                        bad=copy.deepcopy(d['target_guide']);bad[field]=val
                        with self.assertRaises(ValueError):A.compatible(d['source_guide'],bad)
                    with self.assertRaises(ValueError):A.request(m,p,'plate','work',s['id'],s['uses'][0])
                    with self.assertRaises(ValueError):A.request(m,p,'plate','work',t['id'],dict(u,i=999))
                from studio import run as RUN,gateset as GS
                import os
                o=A.declaration(A.REQUEST,'projection',t['id'],u)
                st=dict(id='projection-stage',run=['{py}',A.WORKER,A.REQUEST],inputs=['plate','work'],makes=[o]);p['stages'].append(st)
                stage=root.resolve()/'.staging'/('attempt-'+str(os.getpid()))/'stage-1';stage.mkdir(parents=True)
                with patch.object(Path,'read_bytes',forbid):
                    proof=RUN.coordinator_call(A.REQUEST,m,p,['plate','work'],[],stage,declared=o)
                q=stage/o['path'];m.register('projection',A.REQUEST,str(q.relative_to(root.resolve())),parents=['plate','work'])
                c=SimpleNamespace(m=m,id='projection',file=q,project=p)
                with patch.object(Path,'read_bytes',forbid):
                    self.assertEqual(GS.ROUTES[A.REQUEST]['supplied-projection-request'][0](c)[0]['verdict'],'PASS')
                self.assertFalse(proof['ordered_renderer_layer_verified']);ref=A.PC.pin(m.d['artifacts']['projection'])
                guide=d['source_guide'];surfs=[dict(surface=x['id'],material=x['material'],model='OPAQUE_VIEW_INVARIANT_SOURCE_CANDIDATE',source_refs=guide['source_refs']) for x in guide['surfaces']]
                if guide['sky']:surfs.append(dict(surface=guide['sky']['id'],material=guide['sky']['material'],model='OPAQUE_VIEW_INVARIANT_SOURCE_CANDIDATE',source_refs=guide['source_refs']))
                pack=dict(format=A.MODEL_REVIEW+'-1',request=ref,source_plate=d['source_plate'],surfaces=surfs)
                # Structural only, not signed evidence, no pixel/model claim.
                self.assertEqual(A.model_packet_shape(pack,d,ref),pack)
                for model in ('UNKNOWN','TRANSMISSIVE','REFLECTIVE'):
                    bad=copy.deepcopy(pack);bad['surfaces'][0]['model']=model
                    with self.assertRaises(ValueError):A.model_packet_shape(bad,d,ref)
                bad=copy.deepcopy(pack);bad['surfaces'].pop()
                with self.assertRaises(ValueError):A.model_packet_shape(bad,d,ref)
                with self.assertRaises(ValueError):A.signed_pair(m,m.d['artifacts']['projection'],d)
    def test_closed_route_and_missing_actual_raster(self):
        from studio import run as R,department_graph as DG,studio_app as APP,policy as PL,gateset as GS,registry as REG,lineage as LIN
        for mode in (*A.MODES,A.PLATE):
            params={'output_id':'out'}
            if mode in (A.REQUEST,A.PLATE):params.update(job='a'*64,use=dict(rate='24',frame=0,i=0,shot='s',source_claims_sha256='a'*64))
            worker,dept,o=DG.declaration(mode,'stage',params)
            st=dict(id='stage',department=dept,run=['{py}',worker,mode],inputs=[str(i) for i in range(len(A.PLATE_ROLES if mode==A.PLATE else A.ROLES[mode]))],makes=o)
            self.assertEqual(R.coordinator_mode(st),mode)
            self.assertEqual(R.media_stage(st),mode!=A.REQUEST)
            self.assertFalse(LIN.supplied_projection_matches(st,{}, {},[],[]))
            if mode!=A.REQUEST:
                self.assertIn(mode,R.PRIVATE_GATE_READ_MODES)
                with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
                with self.assertRaises(ValueError):R.coordinator_call(mode,None,{},st['inputs'],[],None,declared=o[0])
            else:self.assertTrue(APP.verify_data_graph({'stages':[st]}))
            with self.assertRaises(ValueError):R.coordinator_mode(dict(st,diagnostic=True))
        for r in A.REGISTRY:self.assertFalse(REG.checker_problem(r))
        self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
    def test_future_source_and_observation_refuse_before_access(self):
        with patch.object(Path,'read_bytes',side_effect=AssertionError('no media access')),patch.object(A.PC,'exact',side_effect=AssertionError('no source closure')):
            for mode in (A.CANDIDATE,A.OBS):
                o=A.declaration(mode,'out')
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,o,approved_media=True)
                with self.assertRaises(ValueError):A.media_source(None,None,[],o)
            with self.assertRaises(ValueError):A.observation(None,None,[],A.declaration(A.OBS,'out'))
            with self.assertRaises(ValueError):A.plate_stage(None,None,None,[],[],None,{},approved_media=True)
    def test_exact_target_view_not_original_or_complete_ledger(self):
        from render import native_raster_worker as NRW,raster_provenance as RPV
        from world import native_background_coverage as NBC
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                m,put,p,source,target=self.fixture(Path(tmp),k);u=target['uses'][0]
                put('target-obs',A.OBS,{'not':'actual independent observation'},['plate','work'])
                put('target-plate','plate',{'not':'actual projected pixels'},['target-obs','plate','work'])
                self.assertTrue(A.projected_plate(m.d['artifacts']['target-plate'],m.d['artifacts']))
                self.assertFalse(A.SBA.supplied_plate(m.d['artifacts']['target-plate'],m.d['artifacts']))
                c=SimpleNamespace(m=m,id='target-plate',file=m.file('target-plate'),project=p,root=Path.cwd())
                with patch.object(Path,'read_bytes',side_effect=AssertionError('no media read')):
                    self.assertEqual(A.EAR.plate_gate(c)[0]['verdict'],'NEEDS REVIEW')
                # Existing exact target source use and ordered-layer ledger
                # cannot treat original source view as the projected target.
                e={};q={'size':target['scope']['canvas']}
                for x in source['uses']+target['uses']:
                    e[x['rate'],x['frame'],'background']={'entry':dict(rate=x['rate'],n=x['frame'],i=x['i'],shot=x['shot']),'layer':dict(kind='background',id='background')}
                row=dict(role='background-only',actor_placeholders=False,size=q['size'],guide_shot=u['shot'],guide_i=u['i'])
                uses=NRW.plate_uses(q,e,row);self.assertTrue(uses)
                self.assertTrue(all(v['shot']==u['shot'] and v['i']==u['i'] for v in uses))
                with patch.object(RPV,'compare_pixels',side_effect=AssertionError('wrong tick must fail before pixel readback')):
                    with self.assertRaises(ValueError):RPV.plate_use({'kind':'background'},source['uses'][0],None,None,row,q['size'])
                work=A.W.exact_json(m.file('work').read_bytes(),'source work')
                with self.assertRaisesRegex(ValueError,'coverage incomplete'):
                    NBC.roster(work,[dict(shot=u['shot'],i=u['i'],scope=target['scope'],uses=target['uses'],use=u,plate=A.PC.pin(m.d['artifacts']['target-plate']),observation=A.PC.pin(m.d['artifacts']['target-obs']))])

if __name__=='__main__':unittest.main()
