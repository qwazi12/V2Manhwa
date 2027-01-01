"""Actual numeric native turn graph + disposable independent signature controls.
No media, no real owner signing, no production source or rig approval.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from f6_native_loaded_turn import source
from f6_motion_worker import layout_doc
from motion import native_turn_worker as NW,native_turn_record as NT,native_turn_authority as A,worker as W,solve as S
from world import rigid_angular as RA
from manifest import Manifest
from keys import make
import gateset as GS,policy as PL,run as RUN
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.temp=tempfile.TemporaryDirectory();h=Path(c.temp.name).resolve();d=h/'project';d.mkdir();c.root=d;trust,c.keys=make(h/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json','turn-authority-fixture',trust=trust);c.m=m
        def reg(i,k,v,parents=(),draft=False,guards=()):
            f=d/(i+'.json');f.write_bytes(v if type(v) is bytes else W.canon(v)+b'\n');m.register(i,k,f.name,parents=parents,draft=draft,guard_parents=guards);return f
        c.reg=staticmethod(reg)
        st,rig,p,l,w=source(0,d);C=copy.deepcopy(st['native_loaded_turn']['contract']);key=l['people'][w['actor']]['skeleton'];rsha=W.sha(Path(rig).read_bytes())
        cal=C['calibration'];body=C['body_calibration'];load=l['requests'][w['lift']]['params']['load_calibration']
        for role,v in (('object-angular',cal),('holder-body',body),('grip-load',load)):
            ev=dict(format=A.EVIDENCE,role=role,actor=w['actor'],object=w['target'],rig_sha256=rsha,measurement=A.calibration_payload(v),method='Disposable synthetic exact numeric measurement control',source_ref='isolated source fixture; no real measurement or material authority',source_class='SYNTHETIC_CONTROL')
            f=reg('e-'+role,'data',ev);v['evidence']['sha256']=W.sha(f.read_bytes())
        l['requests'][w['lift']]['params']['angular_calibration_sha256']=RA.digest(cal)
        intent=C['intent'];intent['calibration_sha256']=RA.digest(cal);intent['layout_sha256']=RA.digest(l)
        rawp=reg('raw-plan','data',p);pf=reg('plan','plan-2',p,['raw-plan'],True)
        rawl=reg('raw-layout','data',layout_doc(p,pf.read_bytes(),l));reg('layout','metric-layout',rawl.read_bytes(),['raw-layout','plan'],True)
        rawr=reg('raw-rig','data',Path(rig).read_bytes());reg('rig','skeleton',rawr.read_bytes(),['raw-rig'],True)
        g=reg('geometry','data',dict(format=NW.GEOMETRY,object=w['target'],authority='NUMERIC_DRAFT_UNVERIFIED',geometry=C['geometry']))
        ca=reg('angular','data',cal);bo=reg('body','data',body);it=reg('intent','data',intent)
        fe=reg('feet','data',dict(format=NW.FEET,actor=w['actor'],object=w['target'],source_witness_sha256=intent['source_witness_sha256'],authority='NUMERIC_DRAFT_UNVERIFIED',feet=C['first_feet']))
        m.register('model','data',str(W.MODEL))
        def sel(i):return dict(id=i,sha256=m.d['artifacts'][i]['sha256'])
        ids={'plan':'plan','layout':'layout','geometry':'geometry','angular':'angular','body':'body','intent':'intent','feet':'feet','model':'model'}
        reg('selection','data',dict(format=NW.SELECT,roles={k:sel(v) for k,v in ids.items()},rigs={key:sel('rig')}))
        code=[]
        for f in ('motion/native_turn_worker.py','motion/native_loaded_turn.py','motion/loaded_turn_author.py','plan/loaded_turn_source.py','world/rigid_angular.py','world/body_parcels.py','motion/solve.py','world/loaded_turn_transport.py','motion/native_turn_authority.py','motion/native_turn_source_lifecycle.py'):
            i='code:'+f;m.register(i,'code',str(R/f));code.append(i)
        def entry(i):
            a=m.d['artifacts'][i];return dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draft=a['draft'],draws=a.get('draws'),**({'guard_parents':a['guard_parents']} if a.get('guard_parents') else {}))
        def entries(roles):return {i:entry(i) for i in [*roles,*code]}
        selected=[*ids.values(),'rig','selection'];A0=NW.author_build(entries(selected),diagnostic=True)
        reg('author',NT.AUTHOR,A0,[*selected,*code],True)
        st=NW.stage_from_record(entries(['plan','layout','author']),'plan','layout','author',diagnostic=True)
        reg('stage','stage',st,['plan','layout','author'],True)
        native,why=S.solve(st,{key:str(m.file('rig'))});assert native is not None,why
        native['skeletons'][w['actor']]['path']=m.file('rig').name
        roles=['plan','layout','author','rig','model','stage'];reg('motion','motion',S.text(native).encode(),roles,True)
        pr=NW.proof_build(entries([*roles,'motion']),diagnostic=True);reg('proof',NT.PROOF,pr,[*roles,'motion',*code],True)
        for id_,gate in (('author','turn-author'),('proof','turn-proof')):
            v=GS.run_gates(m,id_,PL.POLICY,GS.Ctx(R,{},m.file(id_),m=m,id=id_));print('actual independent native technical gate',id_,v,flush=True);assert v[gate]=='PASS',v
        m.source('disposable exact numeric source roots, not real calibration',True,c.keys['owner']);assert m.source_ok();c.source_scope=copy.deepcopy(m.d['source']['scope'])
        c.base=['author','proof',*['e-'+k for k in A.ROLES]]
        obs={k:dict(decision='CONFIRMED_EXACT_SCOPE',observed='Disposable independent review control; actual human calibration not represented') for k in A.REVIEW_AREAS}
        obs['native-motion']=dict(decision='FIXTURE_MISMATCH_ACKNOWLEDGED',observed='Disposable reviewer recognizes actual source/native contact timing discrepancies; no physical semantic waiver')
        response=A.review_payload(m,c.base,obs);reg('review',A.REVIEW,response,c.base)
    @classmethod
    def tearDownClass(c):c.temp.cleanup()
    def test_distinct_signed_exact_source_successor(self):
        m=self.m;self.assertTrue(m.source_ok())
        rr=A.review_row(m,'review');m.record('review',A.RG,'PASS',[rr],rule_version=A.RR,by=self.keys['owner'])
        obs={k:dict(decision='CONFIRMED_EXACT_CALIBRATION_SCOPE',evidence_sha256=m.d['artifacts']['e-'+k]['sha256'],observed='Disposable owner exact source calibration fixture') for k in A.ROLES}
        with self.assertRaisesRegex(ValueError,'reviewer signature'):A.owner_payload(m,[*self.base,'review'],obs)
        m.record('review',A.RG,'PASS',[rr],rule_version=A.RR,by=self.keys['reviewer'])
        o=A.owner_payload(m,[*self.base,'review'],obs);self.reg('owner',A.OWNER,o,[*self.base,'review'])
        orow=A.owner_row(m,'owner')
        m.record('owner',A.OG,'PASS',[orow],rule_version=A.OR,by=self.keys['reviewer'])
        with self.assertRaisesRegex(ValueError,'owner signature'):A.selected(m,[*self.base,'review','owner'])
        m.record('owner',A.OG,'PASS',[orow],rule_version=A.OR,by=self.keys['owner'])
        ids=[*self.base,'review','owner'];d=A.selected(m,ids);self.assertEqual(d['source_authority'],'FIXTURE_SCOPE_ONLY');self.assertFalse(d['production_eligible']);lifecycle=d['scope']['source_contact_lifecycle'];self.assertEqual(lifecycle['status'],'MISMATCH');self.assertEqual([(r['source_i'],r['native_i']) for r in lifecycle['event_effects']],[(370,370),(770,701),(2900,2875),(3160,3061)]);self.assertEqual(d['scope']['source_permission_sha256'],A.digest(m.d['source']))
        self.assertEqual(m.d['source']['scope'],self.source_scope);self.assertTrue(m.source_ok())
        out=self.root/'successor';out.mkdir();dec=dict(id='successor',kind=A.KIND,path='native-turn-source-authority.json')
        spec=dict(run=['{py}','motion/native_turn_authority.py','native-turn-source-authority'],diagnostic=True,inputs=ids,makes=[dec]);self.assertEqual(RUN.coordinator_mode(spec),A.KIND)
        result=A.stage_metadata(m,R,{},ids,[],out,dec);self.assertFalse(result['production_eligible'])
        m.register('successor',A.KIND,str((out/dec['path']).relative_to(self.root)),parents=ids,draft=True)
        self.assertEqual(GS.run_gates(m,'successor',PL.POLICY,GS.Ctx(R,{},m.file('successor'),m=m,id='successor'))[A.SG],'PASS')
        self.assertIn('FIXTURE_SCOPE_ONLY',A.production_hold(m,['motion','successor'],['native-guides'])[0]['detail'])
        self.assertTrue(m.d['artifacts']['author']['draft'] and m.d['artifacts']['proof']['draft']);self.assertTrue(m.source_ok())
    def test_wrong_stale_guard_and_owner_only_refused(self):
        m=self.m;ids=[*self.base,'review','owner']
        self.assertIn('Missing exact',A.production_hold(m,['motion'],['native-guides'])[0]['detail'])
        for bad in ([x for x in ids if x!='review'],[x for x in ids if x!='e-grip-load'],[x for x in ids if x!='proof']):
            with self.assertRaises(ValueError):A.selected(m,bad)
        # Reclassifying required calibration as guard-only on exact existing
        # successor must fail, not silently use guard ancestry.
        a=m.d['artifacts']['successor'];parents=[q['id'] for q in a['parents']]
        m.register('successor',A.KIND,a['path'],parents=[i for i in parents if i!='e-holder-body'],guard_parents=['e-holder-body'],draft=True)
        self.assertEqual(GS.run_gates(m,'successor',PL.POLICY,GS.Ctx(R,{},m.file('successor'),m=m,id='successor'))[A.SG],'FAIL')
        self.assertIn('Missing exact',A.production_hold(m,['motion','successor'],['native-guides'])[0]['detail'])
        # Changing derived review invalidates its signature and successor,
        # without adding/re-signing any raw source root.
        _,r=A.read(m,'review',A.REVIEW);r['observations']['metric-geometry']['observed']='Different unsigned review observation'
        self.reg('review',A.REVIEW,r,self.base);self.assertTrue(m.source_ok())
        with self.assertRaises(ValueError):A.selected(m,ids)
if __name__=='__main__':unittest.main(verbosity=2)
