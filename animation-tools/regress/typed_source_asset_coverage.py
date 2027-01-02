"""Original typed text metadata. Inert facts and an unsigned runner refusal only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import native_asset_coverage as N,obligations as OB,policy as P,run as RUN
from studio.manifest import Manifest
from series import original_source_record as OS
from motion import worker as W
import registry

ID='text-context'
IDS=['src:text','normalized','reading','plan']

def stages():
    def one(mode,inputs,i,kind,name):
        worker=RUN.ORIGINAL_SOURCE_WORKER if mode=='original-source' else RUN.NORMALIZATION_WORKER
        return dict(id=mode,inputs=list(inputs),run=['{py}',worker,mode],
                    makes=[dict(id=i,kind=kind,path=name)])
    reading=IDS[:2]+['src:first','src:second','src:register','src:review','src:attestation']
    return [one('normalize-source',IDS[:1],IDS[1],'story-source','story-source.json'),
            one('normalize-reading',reading,IDS[2],'story-reading','story-reading.json'),
            one('compile-plan',reading+[IDS[2]],IDS[3],'plan-2','plan.json'),
            one('original-source',IDS,ID,OS.KIND,'original-source-record.json')]

def facts():
    """Structural binding only. No signature, registration, receipt or actual witness."""
    A={};files={}
    grant=dict(origin=OS.ORIGIN,authorised=True,scope=dict(inputs=[dict(id=IDS[0])]))
    d=dict(format=OS.FORMAT,authority='ORIGINAL_TYPED_TEXT_SOURCE_ONLY',
           permission_sha256=W.sha(W.canon(grant)),source_artwork=False,art_approved=False,
           provider_authorized=False,production_release=False)
    for i,k,role in zip(IDS,('data','story-source','story-reading','plan-2'),
                        ('source','normalized','reading','plan')):
        h=W.sha(i.encode())
        A[i]=dict(id=i,kind=k,sha256=h,version=1,fp=h,draft=False)
        files[i]=dict(kind=k,sha256=h,version=1,fingerprint=h,stale='')
        d[role]=dict(id=i,kind=k,sha256=h,version=1,fingerprint=h)
    A[ID]=dict(parents=[dict(id=i) for i in IDS])
    return SimpleNamespace(d=dict(artifacts=A,source=grant)),files,ID,stages()[-1],d

class Tests(unittest.TestCase):
    def test_exact_text_only_contract(self):
        q=facts()
        N._original_contract(*q)
        for field,value in [('format','wrong'),('authority','drawing'),('permission_sha256','0'*64),
                            ('source_artwork',True),('art_approved',True),('provider_authorized',True),
                            ('production_release',0)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                N._original_contract(*q[:-1],dict(q[-1],**{field:value}))
        for field in ('source','normalized','reading','plan'):
            z=copy.deepcopy(q)
            z[-1][field]['version']=2
            with self.subTest(field=field),self.assertRaises(ValueError):N._original_contract(*z)
        for attack in ('origin','roster','revoked','order','missing','foreign','guard','draft','stale'):
            z=copy.deepcopy(q);m,files,i,st,d=z;grant=m.d['source']
            if attack=='origin':grant['origin']='chapter'
            if attack=='roster':grant['scope']['inputs']=[]
            if attack=='revoked':grant['authorised']=False
            if attack=='order':st['inputs'].reverse()
            if attack=='missing':st['inputs'].pop()
            if attack=='foreign':m.d['artifacts'][i]['parents'][0]['id']='other'
            if attack=='guard':st['guard_inputs']=['other']
            if attack=='draft':m.d['artifacts'][IDS[1]]['draft']=True
            if attack=='stale':files[IDS[2]]['stale']='changed'
            d['permission_sha256']=W.sha(W.canon(grant))
            with self.subTest(attack=attack),self.assertRaises(ValueError):N._original_contract(*z)

    def test_raw_finding_must_be_the_unique_exact_live_measurement(self):
        raw=dict(rule='OSR-01',key='example',entity=ID,unit='item',units=[ID],verdict='PASS',
                 evidence=dict(kind='measured',artifact=ID))
        f=dict(raw,gate='source-context',not_run='')
        N._original_finding(ID,[f],[raw])
        for rows,seen in [([], [raw]),([f],None),([f],[]),([f,f],[raw]),
                          ([f],[dict(raw,key='changed')]),([dict(f,not_run='old')],[raw]),
                          ([f,dict(f,key='another',verdict='FAIL')],[raw])]:
            with self.assertRaises(ValueError):N._original_finding(ID,rows,seen)
        for edit in (dict(verdict='NEEDS REVIEW'),dict(verdict='FAIL'),dict(units=[]),
                     dict(evidence=dict(kind='proxy',artifact=ID)),dict(rule='other')):
            with self.assertRaises(ValueError):N._original_finding(ID,[dict(f,**edit)],[dict(raw,**edit)])

    def test_only_single_implicit_row_with_reconciled_measurement_is_removed(self):
        assets=[dict(id=ID),dict(id='art'),dict(id='unknown')]
        pack=dict(assets=assets)
        owned={ID:dict(kind=OS.KIND)}
        row=dict(rule='OSR-01',entity=ID,gate='source-context',verdict='PASS')
        self.assertEqual(N._asset_rows(pack,owned,[row]),assets[1:])
        self.assertEqual(N._asset_rows(pack,{},[row]),assets)
        for rows in ([],[dict(row,entity='other')],[dict(row,verdict='FAIL')],[dict(row,gate='other')]):
            self.assertEqual(N._asset_rows(pack,owned,rows),assets)
        for extra in (dict(id=ID),dict(id=ID,kind='asset')):
            explicit=assets+[extra]
            self.assertEqual(N._asset_rows(dict(assets=explicit),owned,[row]),explicit)

    def test_wrong_mode_format_or_unproven_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve();m=Manifest(home/'manifest.json',project='coverage')
            p=dict(name='coverage',source=dict(origin=OS.ORIGIN),stages=stages())
            st=p['stages'][-1];name=st['makes'][0]['path']
            for j,k in zip(IDS,('data','story-source','story-reading','plan-2')):
                path=j.replace(':','-')+'.json'
                (home/path).write_bytes(b'{}')
                m.register(j,k,path)
            for attack in ('mode','format','unproven','draft','stale'):
                project=copy.deepcopy(p);doc=facts()[-1]
                if attack=='mode':project['stages'][-1]['run']=['{py}','untrusted.py','original-source']
                if attack=='format':doc['format']='other'
                (home/name).write_bytes(W.canon(doc)+b'\n')
                m.register(ID,OS.KIND,name,parents=IDS,draft=attack=='draft')
                if attack=='stale':(home/name).write_bytes(b'{}')
                with self.subTest(attack=attack),self.assertRaises(ValueError):
                    N.declared(m,project,OB.files_now(m),P.POLICY,ID)

    def test_unsigned_runner_keeps_artwork_and_unknown_records_owed(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve()
            p=dict(name='coverage',source=dict(origin=OS.ORIGIN),stages=stages())
            self.assertEqual([RUN.coordinator_mode(s) for s in p['stages']],
                             ['normalize-source','normalize-reading','compile-plan','original-source'])
            m=Manifest(home/'manifest.json',project=p['name'])
            # Identical JSON, no source grant, no art bytes and no current receipt.
            for i,kind in [(ID,OS.KIND),('unknown','unregistered-metadata'),('art','component-materialized')]:
                name=i+'.json'
                (home/name).write_bytes(W.canon(facts()[-1])+b'\n')
                m.register(i,kind,name)
            reg=registry.Registry()
            rule=reg.qualify('OSR-01','source-context')
            self.assertIsNotNone(rule)
            self.assertEqual(reg.by_id[rule]['checker'],RUN.ORIGINAL_SOURCE_WORKER+':gate')
            self.assertEqual(P.POLICY['gates'][OS.KIND],{'source-context':OS.RULES})
            for draft in (False,True):
                if draft:m.register(ID,OS.KIND,ID+'.json',draft=True)
                issues,result=OB.run_problems(m,p,ROOT,P.POLICY,inputs=list(m.d['artifacts']),
                    construction=RUN.ORIGINAL_INTENT_MODE,registry=reg)
                self.assertIsNotNone(result,issues)
                self.assertTrue(any(r['artifact']==ID and r['code']=='NATIVE RECORD SCOPE HOLD'
                                    for r in result['native_policy_blockers']),issues)
                for i in m.d['artifacts']:
                    self.assertTrue(any(o['kind']=='asset' and o['artifact']==i
                                        and o['state'] not in (OB.MET,OB.EXCUSED) for o in result['obligations']),i)
                    self.assertTrue(any(r['artifact']==i for r in issues),i)
                self.assertFalse(result['native_policy_evidence'])

if __name__=='__main__':unittest.main()
