"""Actual registered typed source and disposable independent signatures only.
The plan/stage/motion approval witness is substituted for the bounded
fixture; actual normalized source/reader/accountability and WSP signatures
are replayed. No real owner key, source permission, media or renderer.
"""
import copy,os,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import source_proof as SP,plan_world as PW,wind_adapter as W
from studio import source_normalization as SN
from plan import readings as RD,planner as PP,story
from motion import worker as MW
from finish import production_cels as PC
from character.common import signed
from manifest import Manifest
from gateset import Ctx
import importlib.util
_spec=importlib.util.spec_from_file_location('reader_fixture_test',R/'regress'/'reader_attestation.py')
_f=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_f)
class Tests(unittest.TestCase):
    def setUp(self):
        f=_f.Tests('test_current_exact_accountability_and_replay');f.setUp();self.addCleanup(f.doCleanups)
        self.f=f;self.m=f.m;self.h=f.home
        self.put('attest','data',f.bundle())
        src=story.text_source(f.text,'typed story')
        self.put('norm','story-source',src,['source'])
        reader_ids=['source','norm','first','second','register','review','attest']
        E=SN._rows(self.m,reader_ids)
        read=SN.derive_reading(E,'source','norm',['first','second'],'register','review')
        self.put('reading','story-reading',read,reader_ids)
        p=PP.make(src,reading=read,delivery_rates=(24,48,60))
        self.put('plan','plan-2',p,['norm','reading',*['source','first','second','register','review','attest']])
        from fractions import Fraction
        per=int(Fraction(240)/Fraction(*p['timing']['hz']));end=p['timing']['frames']*per
        s=dict(format='stage-1',hz=240,samples_n=end+1,source={'plan_sha256':p['plan_sha256']},shots=[dict(id=x['id'],i=[v*per for v in x['f']]) for x in p['shots']],people=[dict(id=x['id']) for x in p['characters']],things=[],objects=[])
        self.put('stage','stage',s,['plan'])
        from motion.solve import stage_sha
        m=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=end+1,parents={'stage':stage_sha(s)},samples=[{'i':i} for i in range(end+1)])
        self.put('motion','motion',m,['stage'])
        a=dict(format='wind-authoring-1',source='explicit original fixture calm assumption',commit='a'*40,motion_sha256=W.digest(m),field_sha256='b'*64,events=[],gusts=[],ramps=[])
        self.put('raw-wind','data',a)
        fields,_=SP.slots(a,end,{})
        self.ctxrefs={k:self.pin(i) for k,i in [('story','norm'),('plan','plan'),('stage','stage'),('motion','motion')]}
        u=src['units'][0]
        assumptions=[dict(id='assume-'+SP.digest(k)[:16],path=k,scope=v['scope'],value=SP.pointer(a,k),method='author-choice',units=SP.field_units(k,SP.pointer(a,k)),reason='Disposable original author assumption only, no measured wind',unit=u['id'],span=[0,len(u['text'])],quote=u['text']) for k,v in sorted(fields.items())]
        self.put('assumption','data',dict(format=SP.ASSUMPTION,story=self.pin('norm'),author='fixture-author',claims=assumptions))
        claims=[dict(v,relation='engineering-assumption',evidence={'artifact':self.pin('assumption'),'unit':u['id'],'claim':next(q['id'] for q in assumptions if q['path']==k)}) for k,v in sorted(fields.items())]
        self.packet=dict(format=SP.NATIVE_FORMAT,raw=self.pin('raw-wind'),context=self.ctxrefs,reading=self.pin('reading'),project_identity=self.m.source_scope()['identity'],author='fixture-author',claims=claims,approval=None)
        self.selected=['packet','raw-wind','norm','reading','plan','stage','motion','assumption']
        self.save_packet()
    def put(self,i,k,d,parents=(),guards=(),raw=None,draft=False):
        p=self.h/(i+'.json');p.write_bytes(raw if raw is not None else PW.canon(d));self.m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return p
    def pin(self,i):return SP.pin(self.m.d['artifacts'][i])
    def reload(self):self.m=Manifest(self.m.path,self.m.project,trust=self.m.trust)
    def save_packet(self):
        self.packet['approval']=None
        self.packet['approval']=signed(SP.approval_facts(self.packet),self.f.signers['owner'],'2026-12-31T00:00:00Z','TEST-'+uuid.uuid4().hex)
        self.put('packet','data',self.packet)
        self.m.source('disposable fixture',True,by=self.f.signers['owner'],note='temporary source test only')
    def project(self):
        return dict(name=self.m.project,stages=[dict(id='wsp',run=['{py}',SP.WORKER,SP.MODE],inputs=self.selected,makes=[SP.declaration(SP.MODE,'ledger')])])
    def ctx(self,i):return Ctx(R,self.project(),self.m.file(i),m=self.m,id=i)
    def adopt(self):
        p=self.h/'.staging'/('fixture-'+str(os.getpid()))/'wsp-1';p.mkdir(parents=True)
        r=SP.stage_metadata(self.m,R,self.project(),self.selected,[],p,SP.declaration(SP.MODE,'ledger'),mode=SP.MODE,code_only=False)
        self.reload();self.m.register('ledger',SP.KIND,str((p/SP.PATH).relative_to(self.h)),parents=self.selected)
        return r
    def test_actual_wind_ledger_adoption(self):
        # Substituted only whole native plan/stage/motion machine standing.
        # Actual raw reader signatures and WSP role signatures are verified.
        with patch.object(PC,'approved'):
            r=self.adopt();self.assertEqual(r['output']['sha256'],self.pin('packet')['sha256'])
            out=SP.ledger_inspect(self.ctx('ledger'));self.assertFalse(out['missing'])
            self.assertEqual(SP.ledger_gate(self.ctx('ledger'))[0]['verdict'],'PASS')
            self.assertEqual(self.m.file('ledger').read_bytes(),self.m.file('packet').read_bytes())
    def test_wrong_source_alias_and_guard(self):
        # Even byte-identical normalized raw data is not the typed story.
        self.put('alias','data',SP.CEL.read(self.m.file('norm')))
        self.packet['context']['story']=self.pin('alias')
        self.selected[self.selected.index('norm')]='alias';self.save_packet()
        self.put('ledger',SP.KIND,self.packet,self.selected)
        with patch.object(PC,'approved'):
            self.assertEqual(SP.ledger_gate(self.ctx('ledger'))[0]['verdict'],'FAIL')
        self.packet['context']['story']=self.pin('norm');self.selected[self.selected.index('alias')]='norm';self.save_packet()
        self.put('ledger',SP.KIND,self.packet,[i for i in self.selected if i!='reading'],['reading'])
        with patch.object(PC,'approved'):
            self.assertEqual(SP.ledger_gate(self.ctx('ledger'))[0]['verdict'],'FAIL')
    def test_legacy_raw_alias_cannot_certify_typed_plan(self):
        self.put('alias','data',SP.CEL.read(self.m.file('norm')))
        old=copy.deepcopy(self.packet);old['format']=SP.FORMAT;old.pop('reading');old.pop('project_identity');old['context']['story']=self.pin('alias');old['approval']=signed(SP.approval_facts(old),self.f.signers['owner'],'2026-12-31T00:00:00Z','TEST-'+uuid.uuid4().hex)
        self.put('legacy-ledger',SP.KIND,old,['raw-wind','alias','plan','stage','motion','assumption'])
        with patch.object(PC,'approved'):
            result=SP.ledger_gate(self.ctx('legacy-ledger'))[0]
            self.assertEqual(result['verdict'],'FAIL');self.assertIn('legacy data alias refused',result['observed'])
    def test_stale_packet_and_source_grant(self):
        self.put('ledger',SP.KIND,self.packet,self.selected)
        self.m.file('packet').write_bytes(self.m.file('packet').read_bytes()+b' ')
        with patch.object(PC,'approved'):
            self.assertEqual(SP.ledger_gate(self.ctx('ledger'))[0]['verdict'],'FAIL')
        self.save_packet();self.put('ledger',SP.KIND,self.packet,self.selected)
        self.m.source('fixture revoked',False,note='revoked')
        with patch.object(PC,'approved'):
            self.assertEqual(SP.ledger_gate(self.ctx('ledger'))[0]['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main()
