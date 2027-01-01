"""Registered ordinary diagnostic loaded-turn author/stage/motion/replay.

All semantic and calibrated inputs are exact registered synthetic fixtures.
No art, renderer, model provider or source authority is exercised.
"""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from motion import native_turn_worker as NW,native_turn_record as NR,worker as W
from f6_native_loaded_turn import source
from f6_motion_worker import write,layout_doc,row,artifact,ENV
from manifest import Manifest
import gateset as GS,policy as PL

def project(root,wrong=False,full=True,source_aligned=False):
    if source_aligned:
        from regress.f6_native_turn_effects import fixture
        stage,rig,p,l,w=fixture(0,root)
    else:stage,rig,p,l,w=source(0,root)
    rig=Path(rig);key=l['people'][w['actor']]['skeleton']
    C=stage['native_loaded_turn']['contract'];pfile=write(root/'plan.json',p)
    lfile=write(root/'layout.json',layout_doc(p,pfile.read_bytes(),l))
    paths=dict(plan=pfile,layout=lfile,geometry=write(root/'geometry.json',dict(format=NW.GEOMETRY,object=w['target'],authority='NUMERIC_DRAFT_UNVERIFIED',geometry=C['geometry'])),angular=write(root/'angular.json',C['calibration']),body=write(root/'body.json',C['body_calibration']),intent=write(root/'intent.json',C['intent']),feet=write(root/'feet.json',dict(format=NW.FEET,actor=w['actor'],object=w['target'],source_witness_sha256=C['intent']['source_witness_sha256'],authority='NUMERIC_DRAFT_UNVERIFIED',feet=C['first_feet'])),model=W.MODEL)
    ids={k:'src:'+v.name for k,v in paths.items()}
    ids.update(plan='typed-plan',layout='typed-layout',model='src:world/anatomical_segment_model_v1.json')
    sr=lambda i,f:dict(id=i,sha256=W.sha(f.read_bytes()))
    roles={k:sr(ids[k],v) for k,v in paths.items()}
    if wrong:roles['geometry']['sha256']='0'*64
    sel=write(root/'selection.json',dict(format=NW.SELECT2 if source_aligned else NW.SELECT,roles=roles,rigs={key:sr('typed-rig',rig)}))
    script=root/'copy_fixture.py';script.write_text('import sys\nfrom pathlib import Path\np=Path(sys.argv[2]);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Path(sys.argv[1]).read_bytes())\n')
    def typed(id,kind,src,needs,inputs):
        return dict(id=id,needs=needs,inputs=inputs,diagnostic=True,run=['{py}',str(script),str(src),'{stage}/'+id+'/value.json'],makes=[dict(id=id,kind=kind,path=id+'/value.json')])
    rig_id='src:'+str(rig.relative_to(root))
    stages=[dict(id='sources',files=[str(x) for x in [*paths.values(),rig,sel]],kind='data'),
            typed('typed-plan','plan-2',pfile,['sources'],['src:plan.json']),
            typed('typed-layout','metric-layout',lfile,['sources','typed-plan'],['src:layout.json','typed-plan']),
            typed('typed-rig','skeleton',rig,['sources'],[rig_id])]
    common=['typed-plan','typed-layout','turn-author','typed-rig',ids['model']]
    author_in=[*ids.values(),'typed-rig','src:selection.json']
    stages += [dict(id='author',needs=['sources','typed-plan','typed-layout','typed-rig'],inputs=author_in,diagnostic=True,timeout=900,run=['{py}','motion/native_turn_worker.py','--mode','author','--inputs','{inputs}','--output','{stage}/turn','--diagnostic'],makes=[dict(id='turn-author',kind=NW.AUTHOR,path='turn/author.json')])]
    if full:
        base=['{py}','motion/worker.py','--inputs','{inputs}']
        args=['--plan','typed-plan','--layout','typed-layout']
        stages += [dict(id='stage',needs=['typed-plan','typed-layout','author'],inputs=['typed-plan','typed-layout','turn-author'],diagnostic=True,timeout=900,run=base+['--mode','stage']+args+['--output','{stage}/stage','--diagnostic'],makes=[dict(id='solved-stage',kind='stage',path='stage/stage.json'),dict(id='stage-receipt',kind='report',path='stage/receipt.json')]),
                   dict(id='motion',needs=['sources','typed-plan','typed-layout','typed-rig','author','stage'],inputs=[*common,'solved-stage'],diagnostic=True,timeout=900,run=base+['--mode','motion','--stage','solved-stage']+args+['--model',ids['model'],'--skeleton',key+'=typed-rig','--output','{stage}/motion','--diagnostic'],makes=[dict(id='solved-motion',kind='motion',path='motion/motion.json'),dict(id='motion-receipt',kind='report',path='motion/receipt.json')]),
                   dict(id='proof',needs=['sources','typed-plan','typed-layout','typed-rig','author','stage','motion'],inputs=[*common,'solved-stage','solved-motion'],diagnostic=True,timeout=900,run=['{py}','motion/native_turn_worker.py','--mode','proof','--inputs','{inputs}','--output','{stage}/turn','--diagnostic'],makes=[dict(id='turn-proof',kind=NW.PROOF,path='turn/proof.json')])]
    P=dict(name='turn-draft-'+str(wrong)+str(full),fps=[24,48,60],source=dict(origin='synthetic independently calibrated numeric fixture only'),stages=stages)
    return write(root/'project.json',P),root/'out',P

def run(p,out):
    r=subprocess.run([sys.executable,str(R/'studio/run.py'),str(p),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=3000)
    if not (out/'gate-report.json').is_file():raise AssertionError('runner did not report: '+r.stdout[-1500:]+r.stderr[-1500:])
    return r,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();h=c.root/'good';h.mkdir()
        c.good=project(h);pf,out,P=c.good;c.result=run(pf,out)
        print('actual turn-runner',[(x['stage'],x['state'],x['gates']) for x in c.result[1]['stages']],flush=True)
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_turn_author_stage_motion_replay(self):
        p,out,P=self.good;r,rep,m=self.result
        for sid,i,gate in (('author','turn-author','turn-author'),('proof','turn-proof','turn-proof')):
            sr=row(rep,sid);self.assertIn(sr['state'],('RAN','CURRENT'),(sr,r.stdout[-2000:],r.stderr[-2000:]))
            self.assertEqual(sr['gates'][i][gate],'PASS',sr)
            self.assertTrue(m['artifacts'][i]['draft'])
            a=artifact(out,m,i);self.assertFalse(a['production_eligible']);self.assertEqual(a['source_authority'],'UNVERIFIED')
        self.assertTrue(rep['release']['blocked']);self.assertNotEqual(row(rep,'stage')['gates']['solved-stage']['stage'],'FAIL')
        for g in ('temporal','support','grasp'):
            self.assertNotEqual(row(rep,'motion')['gates']['solved-motion'][g],'FAIL')
        self.assertTrue(m['artifacts']['solved-motion']['draft'])
        M=artifact(out,m,'solved-motion');self.assertGreater(M['samples_n'],3000);self.assertEqual(M['solver']['independent_native_checks']['failed'],0)
        self.assertEqual(artifact(out,m,'turn-proof')['motion_sha256'],m['artifacts']['solved-motion']['sha256'])
        for a in ('solved-stage','solved-motion'):
            self.assertIn('turn-author',{x['id'] for x in m['artifacts'][a]['parents']})
    def test_wrong_selected_author_or_guard_refused(self):
        d=self.root/'wrong';d.mkdir();pf,out,P=project(d,wrong=True,full=False);_,rep,m=run(pf,out)
        self.assertNotIn('turn-author',m['artifacts']);self.assertIn(row(rep,'author')['state'],('FAILED','BLOCKED'))
        _,out,P=self.good;m=Manifest(out/'manifest.json',project=P['name']);a=m.d['artifacts']['turn-author'];p=[q['id'] for q in a['parents']];g=next(i for i in p if i.endswith('geometry.json'))
        m.register('turn-author',NW.AUTHOR,a['path'],parents=[i for i in p if i!=g],guard_parents=[g,*[q['id'] for q in a.get('guard_parents',[])]],draft=True)
        self.assertEqual(GS.run_gates(m,'turn-author',PL.POLICY,GS.Ctx(R,P,m.file('turn-author'),m=m,id='turn-author'))['turn-author'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
