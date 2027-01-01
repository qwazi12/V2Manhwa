"""Real registered numerical source controls; art witness simulation only.

No artwork or media files. The independent actual CEL/NBC gates are not
claimed to have observed this fixture. Source permission uses disposable
keys; the witness boundary is explicitly mocked only after proving missing
real witness refuses.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import request_production as A
from regress.f6_motion import fixture,numeric_skeleton,S
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from world import native_background_coverage as NBC,environment_art_jobs as EJ
from motion import worker as W
from manifest import Manifest
from studio import production_contract as C,run as RUN
import keys,gateset as GS
class Tests(unittest.TestCase):
    def test_two_registered_source_art_guards(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='source-art-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                p,_,stage=fixture(k);paths={n:numeric_skeleton(base,n) for n in ('small','tall')};M,cam,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(M,why)
                def put(i,kind,d,parents=(),draft=False):
                    f=home/(i+'.json');f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,f.name,parents=parents,draft=draft)
                def pin(i):return PC.pin(m.d['artifacts'][i])
                put('source','data',dict(format='fixture-source',text=p['source']));m.source('DISPOSABLE numerical metadata only',True,people['owner'])
                put('plan','plan-2',p,['source']);put('stage','stage',stage,['plan']);put('motion','motion',M,['stage']);put('camera','camera',cam,['motion','stage'])
                put('xsheet','xsheet',dict(fixture=True),['motion']);put('picture','picture-plan',dict(fixture=True,size=[160,120]),['motion','camera','xsheet'])
                put('pack','asset-pack',dict(fixture=True),['source']);put('prop','prop-continuity-production',dict(roles={'motion':pin('motion'),'camera':pin('camera')}),['motion','camera'])
                put('layout','background-layout',dict(fixture=True),['motion','camera','picture']);put('catalog','background-plate-catalog',dict(fixture=True),['layout','motion','camera','picture']);put('work',EJ.KIND,dict(fixture=True),['layout','motion','camera','picture'])
                common=['layout','motion','camera','picture','catalog','work'];bins={m.d['artifacts'][i]['kind']:pin(i) for i in common}
                rates=['24','48','60'];bp=dict(format=NBC.PLAN+'-1',inputs=bins,rates=rates,rows=[dict(fixture=True)],authority='EXACT_CURRENT_SOURCE_VIEW_ROSTER_NO_FINAL_FILM_AUTHORITY')
                put('bg-plan','background-requests',bp,common);ob=dict(format=NBC.OBS+'-2',plan=pin('bg-plan'),inputs=bins,rates=rates,frames=[dict(fixture=True)],authority='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE',production_release=False)
                put('bg','background-observation',ob,[*common,'bg-plan'])
                body=dict(fixture=True,source=p['source']);job={**body,'id':PC.digest(body),'uses':[]}
                n=dict(format=CEL.JOBS,version=CEL.RULES,inputs={r:pin(i) for r,i in [('motion','motion'),('camera','camera'),('xsheet','xsheet'),('plan','picture')]},shots={},painter_model={},packs={'actor':pin('pack')},jobs=[job],authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
                pick=['motion','camera','xsheet','picture','pack'];j=PC.recipe(n,[pin(i) for i in pick],[]);put('jobs',PC.JOB_KIND,j,pick)
                put('cel',PC.CEL_KIND,dict(fixture=True),['jobs']);d=dict(format=PC.RETURN_FORMAT,version=PC.RULES,job_set=pin('jobs'),returns=[dict(job=job['id'],cel=pin('cel'))],art_approved=False,production_release=False)
                put('returns',PC.RETURN_KIND,d,['jobs','cel'])
                guards=['prop','bg','returns'];live,c,rec=CW.selected_tree(m,ROOT,project,pick,guards)
                # Actual current runner requires exact omitted-dependency
                # complement. Neither art result can be selected geometry.
                req=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
                self.assertIn('background-observation',req['render-request'].ancestors if 'background-observation' in req['render-request'].ancestors else req['render-request'].guard_direct)
                st=dict(id='request',run=['{py}',A.WORKER,A.MODE],needs=[*pick,*guards],inputs=pick,guard_inputs=guards,makes=[dict(id='rq',kind=A.KIND,path=A.PATH)])
                self.assertEqual(RUN.selected_inputs(st,{i:[i] for i in [*pick,*guards]}),pick);self.assertEqual(RUN.coordinator_mode(st),A.MODE)
                r,_=A.roles(rec,pick,guards)
                with self.assertRaises(ValueError):A.roles(rec,pick+['bg','returns'],['prop'])
                with self.assertRaises(ValueError):A.roles(rec,pick,['prop','bg'])
                with self.assertRaises(PC.Hold):A.source_art_guards(live,c,rec,r,'bg','returns')
                # Actual derive direction, not just a shape helper: native
                # worker now refuses absent pair before later native guards.
                project['stages']=[dict(id='motion-worker',run=['{py}','motion/approved_native.py','approved-native-motion'],makes=[dict(id='motion',kind='motion',path='motion.json')])]
                extra=['approved-native-state-join','native-obligation-intent','source-performance-requirements','source-reaction-scope']
                for k in extra:put(k,k,dict(inert_guard_fixture=True),['motion'])
                from world import prop_production as PPP
                with patch.object(PC,'approved'),patch.object(PPP,'gate',return_value=[dict(verdict='PASS')]):
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,pick,['prop'])
                    with self.assertRaisesRegex(ValueError,'selected native source motion requires exact independent background/cels'):
                        A.derive(ll,cc,rr,pick,['prop'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,pick,guards+extra)
                    with self.assertRaisesRegex(PC.Hold,'source art gate replay'):
                        A.derive(ll,cc,rr,pick,guards+extra)
                project['stages']=[]

                # Test only source/role metadata comparison at exact witness
                # boundary; no synthetic fixture witness is enrolled/published.
                def witness(_m,i,*args):return [dict(rule='NBC-02' if i=='bg' else 'PCR-04',verdict='PASS')]
                with patch.object(GS,'witness_rows',side_effect=witness):
                    A.source_art_guards(live,c,rec,r,'bg','returns')
                    put('foreign-camera','camera',cam,['motion','stage']);put('foreign-pack','asset-pack',dict(fixture=True),['source'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,[*pick,'foreign-camera','foreign-pack'],guards)
                    for changed in (dict(r,camera='foreign-camera'),dict(r,designs=['foreign-pack'])):
                        with self.assertRaises(ValueError):A.source_art_guards(ll,cc,rr,changed,'bg','returns')
                    # Stale metadata exact file pins refuse through manifest
                    # before the art gate is consulted, even with same kind.
                    changed=copy.deepcopy(ob);changed['inputs']['motion']['id']='foreign'
                    put('bg','background-observation',changed,[*common,'bg-plan'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,pick,guards)
                    with self.assertRaises(ValueError):A.source_art_guards(ll,cc,rr,r,'bg','returns')
                    put('bg','background-observation',ob,[*common,'bg-plan'])
                    bad=copy.deepcopy(d);bad['returns']=[]
                    put('returns',PC.RETURN_KIND,bad,['jobs','cel']);ll,cc,rr=CW.selected_tree(m,ROOT,project,pick,guards)
                    with self.assertRaises(ValueError):A.source_art_guards(ll,cc,rr,r,'bg','returns')
                self.assertTrue(m.source_ok())
                print('EXACT SOURCE ART GUARD',k,M['samples_n'],len(cam['shots']),flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
