"""Registered metadata coordinator proof, disposable source review/owner keys.

Actual exact work order replay, existing documentary ledger, real numeric
metric candidate, no fake art/source-geometry production approval or media.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from regress.layout_requirements import plan,fixture,DIM,TEXT
from motion import layout_requirements_record as MR,layout_requirements as Q,layout_approved as A,worker as W
from plan import readings as RD,schema as X
from manifest import Manifest
from gateset import Ctx
import keys,signer as SG

class Tests(unittest.TestCase):
    def setup_fixture(self,text=DIM,*,wrong=''):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'})
        src,P,C=plan(text);P['reader']['review']=RD.review(P,people['reviewer'],'exact disposable source fixture review');P=X.seal(P)
        with patch.object(SG,'TRUST',Path(trust)):self.assertEqual(X.reviewed(P),('reviewer',''))
        m=Manifest(d/'manifest.json',project='registered-metric-source-fixture',trust=trust);project=dict(name=m.project,source={'origin':'disposable source fixture only'},stages=[])
        def put(i,k,data,parents=(),guards=(),draft=True):
            f=d/(i+'.json');f.write_bytes(data if type(data) is bytes else W.canon(data)+b'\n');m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
        put('story','story-source',src);put('plan','plan-2',P,['story'])
        K,B,Pr,ss=fixture(P,h)
        if wrong=='height':
            pid=next(iter(Pr['props']));Pr['props'][pid]['shape']['size'][1]=1.
        if wrong=='material':
            pid=next(iter(Pr['props']));Pr['props'][pid]['material']['id']='wood'
        for i,value in [('kit',K),('bindings',B),('props',Pr)]:put(i,'data',value)
        rigs=[]
        for i,raw in ss.items():
            j='skeleton-'+i;put(j,'skeleton',raw);rigs.append(j)
        cs=[];vals={};u=src['units'][0]
        for role,value in [('kit',K),('bindings',B),('props',Pr)]:
            for p,v in A.leaves(value):
                k=role+p;vals[k]=v;cs.append(dict(role=role,path=p,calibration='cal',measurement=k))
        put('claims','data',dict(format=A.CLAIMS,fields=cs))
        cal=dict(format=A.CAL,origin='independent synthetic source fixture metric records, no actual measurements',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=vals)
        put('cal','data',cal);m.source(project['source']['origin'],True,people['owner']);self.assertTrue(m.source_ok())
        def stage(mode,i,ids,*,diagnostic=True):
            out=MR.declaration(mode,i);s=dict(id=i+'-stage',run=['{py}',MR.WORKER,mode],inputs=list(ids),guard_inputs=[],makes=[out],cwd='.',diagnostic=diagnostic);project['stages'].append(s)
            folder=d/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
            MR.stage_metadata(m,ROOT,project,ids,[],folder,out,mode=mode,diagnostic=diagnostic,code_only=False)
            return put(i,out['kind'],(folder/out['path']).read_bytes(),ids,draft=diagnostic)
        return m,project,put,stage,['story','plan','kit','bindings','props','claims','cal',*rigs],people

    def test_exact_registered_request_and_candidate(self):
        for text in (TEXT,DIM):
            m,p,put,stage,ids,people=self.setup_fixture(text)
            ctx=stage(MR.REQUEST,'request',['story','plan']);q=MR.gate(ctx);self.assertEqual(q[0]['verdict'],'PASS',q);R=MR.CEL.read(ctx.file);self.assertTrue(R['diagnostic']);self.assertFalse(R['production_eligible']);self.assertEqual(R['roles']['plan'],MR.PC.pin(m.d['artifacts']['plan']))
            ctx=stage(MR.CANDIDATE,'candidate',['request',*ids]);q=MR.gate(ctx);self.assertEqual(q[0]['verdict'],'PASS',q);C=MR.CEL.read(ctx.file);self.assertFalse(C['production_eligible']);self.assertFalse(C['production_release']);self.assertEqual(C['work_order'],MR.PC.pin(m.d['artifacts']['request']));self.assertEqual(len(C['documentary_claim_scope_sha256']),64)
            if text==DIM:self.assertEqual({(z['field'],z['actual']) for z in C['numerical']['source_values_compared']},{('height_m',2.),('material','steel')})
            # A non-draft copy of draft request is never promoted, even if
            # its bytes exactly match the output; source authority absent.
            bad=put('copied',MR.REQUEST,MR.W.canon(R)+b'\n',['story','plan'],draft=False);self.assertEqual(MR.gate(bad)[0]['verdict'],'FAIL')

    def test_stale_or_invented_geometry_refused(self):
        for wrong in ('height','material'):
            m,p,put,stage,ids,people=self.setup_fixture(wrong=wrong)
            ctx=stage(MR.REQUEST,'request',['story','plan']);self.assertEqual(MR.gate(ctx)[0]['verdict'],'PASS')
            with self.assertRaisesRegex(ValueError,'contradicts exact source'):stage(MR.CANDIDATE,'candidate',['request',*ids])
            self.assertNotIn('candidate',m.d['artifacts'])
        m,p,put,stage,ids,people=self.setup_fixture()
        ctx=stage(MR.REQUEST,'request',['story','plan']);data=MR.CEL.read(ctx.file);data['work_order']['roles'].pop()
        put('request',MR.REQUEST,data,['story','plan']);ctx=Ctx(ROOT,p,m.file('request'),m=m,id='request')
        self.assertEqual(MR.gate(ctx)[0]['verdict'],'FAIL')
        with self.assertRaisesRegex(ValueError,'forged'):stage(MR.CANDIDATE,'candidate',['request',*ids])
        self.assertNotIn('candidate',m.d['artifacts'])
        with self.assertRaisesRegex(ValueError,'source authority|draft'):stage(MR.REQUEST,'not-authorized',['story','plan'],diagnostic=False)
        # Current owner grant changes when source roots change. An old exact
        # request cannot be adopted under a new unrelated aggregate scope.
        m,p,put,stage,ids,people=self.setup_fixture();ctx=stage(MR.REQUEST,'request',['story','plan']);old=MR.CEL.read(ctx.file)['source_event']
        put('new-document','data',{'format':'synthetic-new-root'});m.source(p['source']['origin'],True,people['owner']);self.assertNotEqual(old,m.d['source']['event'])
        self.assertEqual(MR.gate(Ctx(ROOT,p,m.file('request'),m=m,id='request'))[0]['verdict'],'FAIL')
        self.assertRaisesRegex(ValueError,'stale or forged',stage,MR.CANDIDATE,'candidate',['request',*ids])
        # A selected source cannot be smuggled as a guard-only role.
        live,c,rec=MR.TREE.selected_tree(m,ROOT,p,['plan'],['story'])
        self.assertRaisesRegex(ValueError,'guard cannot stand in',MR.derive,live,c,rec,['plan'],['story'],MR.REQUEST,True)
    def test_code_only_no_output(self):
        self.assertEqual(MR.stage_metadata(None,None,None,None,None,None,None,mode=MR.REQUEST,code_only=True)['authority'],'CODE_ONLY_NO_OUTPUT')
        self.assertRaisesRegex(ValueError,'no output',MR.stage_metadata,None,None,None,None,None,'anything',None,mode=MR.REQUEST,code_only=True)
if __name__=='__main__':unittest.main(verbosity=2)
