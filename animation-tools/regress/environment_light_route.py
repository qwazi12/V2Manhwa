"""Signed original numerical author design metadata + exact route tests.
Throwaway test identities only; no image/audio/video or provider/render call.
"""
import sys,tempfile,unittest,copy,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import run as R,department_graph as DG,studio_app as A,policy as P,gateset as G,registry as REG,lineage as LIN
from render import environment_frame_plan as E
from regress.environment_frame_plan import work
from regress import keys
from manifest import Manifest
from gateset import Ctx
from finish import production_cels as PC
import signer as SG
def fixture(root):
    trust,people=keys.make(root/'test-keys',{'owner':'owner','reviewer':'reviewer'})
    proj=root/'project';proj.mkdir();m=Manifest(proj/'manifest.json',project='original',trust=trust)
    (proj/'layout.json').write_text('{}');m.register('layout','background-layout','layout.json')
    (proj/'panel.json').write_text('{}');m.register('panel','panel','panel.json')
    a=m.d['artifacts']['layout'];source=m.d['artifacts']['panel'];_,_,_,light,_,_=work()
    d=dict(format=E.LIGHT+'-1',layout=E.pin(a),sources=[E.pin(source)],states=[light],authority='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE',owner=None,reviewer=None)
    for role in ('owner','reviewer'):
        p=people[role];facts=E.light_facts(m.project,d,a,role);facts.update(signer=p.principal,key_id=p.id,event='TEST-light-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z')
        d[role]=dict(facts,sig=p.sign(SG.canon(facts)))
    return m,d,a
def stage(mode):
    if mode=='environment-frame-plan':
        inputs=['req','package','light'];out=dict(id='work',kind=E.KIND,path=E.PATH,shot='s',frames=[0,10]);diag=True
    else:
        inputs=['layout','intent','panel'];out=dict(id='light',kind=E.LIGHT,path=E.LIGHT_PATH);diag=False
    return dict(id=mode,department='background',diagnostic=diag,run=['{py}',R.ENVIRONMENT_WORKER,mode],needs=['source'],inputs=inputs,guard_inputs=[],makes=[out])
class Test(unittest.TestCase):
    def test_signature_exactness(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,d,a=fixture(Path(tmp));E.intent_shape(d);E.verify_light_signatures(m,d,a)
            bad=copy.deepcopy(d);bad['states'][0]['opacity_u8']+=1
            with self.assertRaisesRegex(PC.Invalid,'signature from different'):E.verify_light_signatures(m,bad,a)
    def test_light_intent_source_swap(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,d,a=fixture(Path(tmp));d['sources'][0]['sha256']='4'*64
            with self.assertRaisesRegex(PC.Invalid,'different source/state'):E.verify_light_signatures(m,d,a)
    def test_given_intent_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,d,a=fixture(Path(tmp));p=m.root/'intent.json';p.write_bytes(E.B.canon(d));m.register('intent',E.INTENT,'intent.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='intent')
            f=E.intent_gate(c);self.assertEqual(f[0]['verdict'],'PASS');self.assertIn('structure only',f[0]['observed'])
    def test_given_intent_missing_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,d,a=fixture(Path(tmp));d['owner']=None;p=m.root/'intent.json';p.write_bytes(E.B.canon(d));m.register('intent',E.INTENT,'intent.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='intent')
            self.assertEqual(E.intent_gate(c)[0]['verdict'],'NEEDS REVIEW')
    def test_ordinary_runner_given_light_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();m,d,a=fixture(root)
            intent=root/'intent.json';intent.write_bytes(E.B.canon(d))
            project=root/'entry.json';project.write_bytes(E.B.canon(dict(name='original-light-intake',fps=24,stages=[dict(id='intent',department='lighting',kind=E.INTENT,files=[str(intent)])])))
            out=root/'runner';report,code=R.run(project,out,quiet=True)
            self.assertIsNone(report.get('released'))
            self.assertFalse(any(x.suffix in ('.png','.wav','.mov','.mp4') for x in out.rglob('*')))
            live=Manifest(out/'manifest.json',project='original-light-intake')
            a=live.d['artifacts']['environment-light-intent:intent']
            self.assertEqual(a['kind'],E.INTENT)
            v=live.verdict(a['id'],'light-intent',E.RULES);self.assertIsNotNone(v)
            self.assertEqual(v['verdict'],'PASS') # structure only, no source signature credit
    def test_exact_metadata_modes(self):
        for mode in R.ENVIRONMENT_MODES:
            s=stage(mode);self.assertEqual(R.coordinator_mode(s),mode);self.assertFalse(R.media_stage(s));self.assertTrue(A.verify_data_graph({'stages':[s]}))
            self.assertEqual(R.coordinator_execution(mode),'in-process-environment-metadata')
            bad=copy.deepcopy(s);bad['diagnostic']=not bad['diagnostic']
            with self.assertRaises(ValueError):R.coordinator_mode(bad)
        bad=stage('environment-frame-plan');bad['makes'][0]['frames']=[10,0]
        with self.assertRaises(ValueError):R.coordinator_mode(bad)
    def test_exact_dispatch_no_media(self):
        for mode,fn in [('environment-frame-plan','stage'),('environment-light-design','stage_light')]:
            s=stage(mode)
            with patch.object(E,fn,return_value={'metadata_only':True}) as call:
                v=R.coordinator_call(mode,None,{},s['inputs'],[],None,declared=s['makes'][0],approved_media=False)
                self.assertTrue(v['metadata_only']);call.assert_called_once();self.assertFalse(call.call_args.kwargs['code_only'])
    def test_department_exact_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);p=dict(name='original route fixture',fps=[24],stages=[
                dict(id=id,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=art,kind=kind,path=id+'.json')])
                for id,art,kind in [('q','req','renderrequest'),('env','package','environment-surface-package'),('layout','layout','background-layout'),('panel','panel','panel'),('intent','intent',E.INTENT)]])
            req=dict(id='light-design',mode=E.LIGHT,needs=['layout','intent','panel'],inputs=['layout','intent','panel'],params={'output_id':'light'})
            r=DG.extend(p,[req],home)['project'];s=r['stages'][-1];self.assertFalse(s.get('diagnostic',False));self.assertEqual(R.coordinator_mode(s),E.LIGHT)
            e=dict(id='environment-work',mode=E.KIND,needs=['q','env','light-design'],inputs=['req','package','light'],params={'output_id':'work','shot':'s','frames':[0,10]})
            z=DG.extend(r,[e],home)['project']['stages'][-1];self.assertTrue(z['diagnostic']);self.assertEqual(R.coordinator_mode(z),E.KIND)
            with self.assertRaises(ValueError):DG.extend(r,[dict(e,inputs=['req','light','package'])],home)
            with self.assertRaises(ValueError):DG.extend(p,[dict(req,inputs=['layout','panel','intent'])],home)
    def test_receipt_exact_and_no_physical_approval(self):
        for mode in R.ENVIRONMENT_MODES:
            s=stage(mode);o=s['makes'][0];f={o['path']:{'sha256':'1'*64}}
            roles=['renderrequest','environment-surface-package','environment-light-design'] if mode==E.KIND else ['background-layout',E.INTENT,'panel']
            w=dict(format=E.RULES,mode=mode,production_eligible=False,selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],roles)],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'1'*64})
            if mode==E.KIND:w.update(must_register_draft=True,authority='PRIVATE_ENVIRONMENT_WORK_METADATA_ONLY',scope={'shot':'s','frames':[0,10],'full':False})
            else:w.update(physical_light_approved=False,authority='SIGNED_AUTHOR_LIGHT_DESIGN_ONLY',states=1,source_intent=w['selected'][1])
            self.assertTrue(LIN.environment_matches(s,w,f));self.assertFalse(LIN.environment_matches(s,dict(w,production_eligible=True),f))
            if mode==E.LIGHT:self.assertFalse(LIN.environment_matches(s,dict(w,physical_light_approved=True),f))
    def test_routes(self):
        self.assertIn(E.INTENT,P.POLICY['given']);self.assertNotIn(E.LIGHT,P.POLICY['given'])
        for k,g,fn in [(E.INTENT,'light-intent',E.intent_gate),(E.LIGHT,'light-design',E.light_gate),(E.KIND,'environment-frame-plan',E.gate)]:
            self.assertEqual(P.POLICY['gates'][k][g],E.RULES);self.assertEqual(G.ROUTES[k][g][0],fn)
        from render import environment_light_calibration as ELC
        self.assertEqual(P.POLICY['gates'][E.LIGHT]['physical-light'],ELC.RULES)
        self.assertEqual(G.ROUTES[E.LIGHT]['physical-light'][0],ELC.gate)
        for row in E.REGISTRY:self.assertFalse(REG.checker_problem(row))
if __name__=='__main__':unittest.main()
