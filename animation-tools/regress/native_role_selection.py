"""Pure registered-data role routing; mocked gate witness only, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from studio import native_role_selection as S,obligations as O
from manifest import Manifest
from keys import make
from motion import worker as W
class Tests(unittest.TestCase):
    def fixture(self,profile,retime,projection):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);base=Path(td.name).resolve();h=base/'project';h.mkdir();trust,sign=make(base/'disposable-keys',{'fixture-owner':'owner'});m=Manifest(h/'manifest.json',project='role-fixture',trust=trust)
        p=dict(name=m.project,fps=[24,48,60],render_mode=profile,stages=[]);live=set()
        def source(i,k,v):
            f=h/(i+'.json');f.write_bytes(W.canon(v));m.register(i,k,str(f))
        def out(i,k,path,worker,parents=(),v=None,fps=None):
            sid='worker-'+i;o=dict(id=i,kind=k,path=path)
            if fps is not None:o['fps']=fps
            p['stages'].append(dict(id=sid,run=list(worker),makes=[o],inputs=list(parents),diagnostic=False))
            q=h/'.store'/sid/'generation1'/path;q.parent.mkdir(parents=True);q.write_bytes(W.canon(v or {'fixture':'metadata-not-media','role':i}))
            m.register(i,k,str(q.relative_to(h)),parents=list(parents));return i
        source('story','story-source',{'fixture':'source'});source('reading','story-reading',{'fixture':'source reader'})
        original='base-plan' if retime else 'final-plan';final='final-plan'
        live.update({('story','normalize-source'),('reading','normalize-reading')})
        P=dict(format='plan-2',unresolved=[],fixture='not actual source approval')
        out(original,'plan-2','plan.json',S.PLAN_WORKERS[0],('story','reading'),P);live.add((original,'plan'))
        if retime:
            Q=dict(P,retime='fixture')
            ns={};refs=dict(nset='nset',original_plan=original,source='story',reader='reading')
            for r in ('text','audio','words','scope','plan'):
                i='narration-source-'+r;source(i,'narration-source-audio' if r=='audio' else 'data',{'fixture':'not actual media','role':r});refs[r]=i;ns[r]=m.d['artifacts'][i]['sha256']
            out('nset','narration','narration-set.json',('{py}','narration/reviewed_coordinator.py','narration-set'),tuple(refs[r] for r in ns),dict(format='narration-set-1',**ns));live.update({('nset','narration'),('nset','narration-witness'),(refs['audio'],'source-audio')})
            A=m.d['artifacts'];t=dict(format='reviewed-narration-timing-1',inputs={k:dict(id=i,version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256']) for k,i in refs.items()},plan=Q)
            out('timing','reviewed-narration-timing','reviewed-narration-timing.json',S.TIMING_WORKER,tuple(refs.values()),t);live.add(('timing','reviewed-timing'))
            out(final,'plan-2','reviewed-narration-plan.json',S.PLAN_WORKERS[1],('story','reading','timing'),Q);live.add((final,'plan'))
        out('motion','motion','motion.json',('fixture',),(final,));out('exposure','xsheet','xsheet.json',('fixture',),('motion',));out('picture','picture-plan','picture.json',('fixture',),('exposure','motion'));out('sound','sound-plan','sound-plan.json',('fixture',),('motion',))
        n=dict(format='native-obligation-intent-1',roles={k:S.pin(m.d['artifacts'][i]) for k,i in dict(plan=final,motion='motion',exposure='exposure',picture='picture',sound='sound').items()},rates={str(r):dict(fps=r,frames=2*r,clock_sha256='a'*64) for r in p['fps']},coverage=dict(export=dict(fps=projection,frames=2*projection),exposures=[],layers=[],sound=[]),authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False)
        out('noi','native-obligation-intent','native-obligation-intent.json',S.NOI_WORKER,(final,'motion','exposure','picture','sound'),n);live.add(('noi','native-obligations'))
        if profile=='bloodshot':
            for r in p['fps']:
                i='visual-'+str(r);out(i,'video',f'visual-{r}.mov',S.VIDEO_WORKER,('motion',),fps=r);live.add((i,'delivered'))
        for r in p['fps']:
            i='master-'+str(r);path=f'masters/{r}/master.mov' if profile=='bloodshot' else f'optical-masters/{r}/master.mov'
            out(i,'film',path,S.FILM_WORKER[profile],('motion','sound'),fps=r);live.update({(i,'timeline'),(i,'final-decoded')})
        out('soundtrack','soundtrack','soundtrack.json',('{py}','finish/sound_coordinator.py','sound-worker'),('motion','sound'));live.add(('soundtrack','soundtrack'))
        m.source('disposable metadata fixture; no actual production authorization',True,sign['fixture-owner'])
        def select(project=p,**kw):return S.select(m,project,O.files_now(m),witness=lambda i,g:(i,g) in live,**kw)
        return m,p,live,select
    def test_two_explicit_profiles_and_all_rate_rosters(self):
        # Mocked witness only; deliberately non-lowest projection proves
        # selection uses the witnessed explicit field, not arbitrary min.
        for profile,retime,rate in [('bloodshot',True,48),('optical',False,60)]:
            m,p,live,select=self.fixture(profile,retime,rate);q=select()
            self.assertEqual(q['roles']['plan'],'final-plan',q);self.assertEqual(q['roles']['film'],f'master-{rate}',q);self.assertEqual(q['projection_rate'],rate);self.assertEqual(q['roles']['soundtrack'],'soundtrack');self.assertEqual(q['source_roles']['sound'],'sound')
            self.assertEqual(set(q['rates']),{'24','48','60'});self.assertTrue(all(x['film']['witnessed'] for x in q['rates'].values()))
            if profile=='bloodshot':self.assertTrue(all(x['video']['witnessed'] for x in q['rates'].values()))
            self.assertFalse(q['problems'],q)
            # Other requested rate missing witness remains explicit defect,
            # not silently cleared by chosen rate's proof.
            other=24 if rate!=24 else 60;live.remove((f'master-{other}','final-decoded'));q=select()
            self.assertEqual(q['roles']['film'],f'master-{rate}');self.assertFalse(q['rates'][str(other)]['film']['witnessed']);self.assertTrue(q['problems'])
            live.remove((f'master-{rate}','timeline'));q=select();self.assertNotIn('film',q['roles']);self.assertTrue(q['problems'])
    def test_source_and_projection_refuse_stale_missing_foreign(self):
        m,p,live,select=self.fixture('bloodshot',True,48)
        live.remove(('timing','reviewed-timing'));q=select();self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles'])
        live.add(('timing','reviewed-timing'));live.remove(('noi','native-obligations'));q=select();self.assertEqual(q['roles']['plan'],'final-plan');self.assertIsNone(q['projection_rate']);self.assertNotIn('film',q['roles'])
        live.add(('noi','native-obligations'));wrong=copy.deepcopy(p);x=next(s for s in wrong['stages'] if s['id']=='worker-master-48');x['makes'][0]['fps']=24;q=select(wrong);self.assertNotIn('film',q['roles']);self.assertTrue(q['problems'])
        # Exact generated path is not interchangeable with raw supplied bytes.
        m.file('final-plan').write_bytes(b'{}');q=select();self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles'])
    def test_legacy_and_pending_final_not_replaced_by_original(self):
        m,p,live,select=self.fixture('bloodshot',True,24)
        # Pending final registration; no fallback to original or visual-only video.
        m.file('final-plan').unlink();q=select();self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles']);self.assertIn('plan',q['pending_roles'])
        self.assertFalse(select({'name':'legacy','stages':[]})['applicable'])
    def test_revoked_source_ignores_previous_witness(self):
        m,p,live,select=self.fixture('bloodshot',True,24);self.assertEqual(select()['roles']['plan'],'final-plan')
        m.source('disposable source revoked',False)
        q=select();self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles']);self.assertTrue(q['problems'])
    def test_exact_pre_retime_both_constructors_only(self):
        for profile,projection in [('bloodshot',48),('optical',60)]:
            m,p,live,select=self.fixture(profile,True,projection)
            timing=next(s for s in p['stages'] if s['id']=='worker-timing')['inputs'];final=next(s for s in p['stages'] if s['id']=='worker-final-plan')['inputs']
            # Current final may not be replaced on any downstream request.
            q=select(inputs=final,construction='reviewed-narration-plan');self.assertNotIn('plan',q['roles'])
            # Fresh exact constructor scope: simulate unpublished timing/final,
            # not any real audio read or actual signed reviewer claim.
            saved=m.file('timing').read_bytes();m.file('timing').unlink();m.file('final-plan').unlink()
            q=select(inputs=timing,construction='reviewed-narration-timing');self.assertEqual(q['roles'],{'plan':'base-plan'},q);self.assertEqual(q['pre_retime']['authority'],'PRE_RETIME_CONSTRUCTION_ONLY_NOT_FINAL');self.assertIsNone(q['projection_rate'])
            for bad in (timing[:-1],timing+['motion'],timing+timing[:1]):
                self.assertNotIn('plan',select(inputs=bad,construction='reviewed-narration-timing')['roles'])
            self.assertNotIn('plan',select(inputs=timing,construction='master')['roles'])
            live.remove(('nset','narration'));self.assertNotIn('plan',select(inputs=timing,construction='reviewed-narration-timing')['roles']);live.add(('nset','narration'))
            m.file('timing').write_bytes(saved)
            q=select(inputs=final,construction='reviewed-narration-plan');self.assertEqual(q['roles'],{'plan':'base-plan'},q);self.assertIsNone(q['projection_rate'])
            self.assertNotIn('plan',select(inputs=final,construction='native-obligation-intent')['roles'])
            live.remove(('timing','reviewed-timing'));self.assertNotIn('plan',select(inputs=final,construction='reviewed-narration-plan')['roles']);live.add(('timing','reviewed-timing'))
            m.source('revoked',False);self.assertNotIn('plan',select(inputs=final,construction='reviewed-narration-plan')['roles'])
    def test_pack_actual_registered_projection_and_pending_rate(self):
        from unittest.mock import patch
        for profile,rate in [('bloodshot',48),('optical',60)]:
            m,p,live,_=self.fixture(profile,True,rate)
            with patch.object(S,'witness_default',side_effect=lambda m,i,g:(i,g) in live):
                pack=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live)
                self.assertEqual(pack['artifacts']['plan'],'final-plan');self.assertEqual(pack['artifacts']['film'],f'master-{rate}');self.assertEqual(pack['export']['fps'],rate)
                self.assertFalse(any(x['code']=='MORE THAN ONE' and x['role'] in ('plan','film') for x in pack['found']))
                # Missing other rate must still block aggregate coverage.
                m.file('master-24').unlink();pack=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live)
                self.assertEqual(pack['artifacts']['film'],f'master-{rate}');self.assertTrue(any(x['about']=='film@24' and x['role']=='film' for x in pack['found']))
                # Same stage while constructing current output: later pending
                # rates are not artificially due, but an already failed
                # current rate remains an explicit independent defect.
                q=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live,direct_inputs=['motion','sound'],construction='master')
                self.assertFalse(any(x['about']=='film@24' and 'still pending' in x['detail'] for x in q['found']))
                m.file(f'master-{rate}').write_bytes(b'bad');q=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live)
                self.assertNotIn('film',q['artifacts']);self.assertTrue(any(x['about']==f'film@{rate}' for x in q['found']))
    def test_pack_pre_retime_only_and_explicit_picture_clock(self):
        from unittest.mock import patch
        m,p,live,_=self.fixture('bloodshot',True,48)
        with patch.object(S,'witness_default',side_effect=lambda m,i,g:(i,g) in live):
            ids=next(x for x in p['stages'] if x['id']=='worker-final-plan')['inputs'];m.file('final-plan').unlink()
            pack=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live,direct_inputs=ids,construction='reviewed-narration-plan')
            self.assertEqual(pack['artifacts']['plan'],'base-plan');self.assertNotIn('film',pack['artifacts']);self.assertNotIn('export',pack)
            q=O.pack_from_run(m,p,R,role_witness=lambda i,g:(i,g) in live);self.assertNotIn('plan',q['artifacts']);self.assertNotIn('film',q['artifacts'])
        rows={'rates':{'24':{'frames':[dict(format='parts-2',id='low')]},'48':{'frames':[dict(format='parts-2',id='target')]}}}
        self.assertEqual(O.picture_records(rows,48)[0]['id'],'target');self.assertEqual(O.picture_records(rows,60),[]);self.assertEqual(O.picture_records(rows)[0]['id'],'low')
    def test_pre_retime_defers_only_missing_known_original_timing(self):
        pre=dict(original_plan='base-plan');row=dict(state=O.MISSING,role='plan',artifact='base-plan',kind='shot',unit='item',rule='TL-03',gaps=[])
        self.assertTrue(O.pre_retime_missing_timing(row,pre));self.assertTrue(O.pre_retime_missing_timing(dict(row,rule='timeline/TL-03'),pre))
        for change in (dict(state=O.REVIEW),dict(state=O.FAILED),dict(rule=None),dict(rule='UNKNOWN'),dict(rule='COV-01'),dict(gaps=['NO CHECKER']),dict(artifact='another-plan'),dict(role='asset'),dict(kind='beat'),dict(unit='sample')):
            self.assertFalse(O.pre_retime_missing_timing(dict(row,**change),pre),change)
        self.assertFalse(O.pre_retime_missing_timing(row,None))
    def test_foreign_declarations_never_restore_generic_projection(self):
        m,p,live,select=self.fixture('bloodshot',False,48)
        bad=copy.deepcopy(p);bad['stages'].append(dict(id='foreign',run=['untrusted'],makes=[dict(id='other-plan',kind='plan-2',path='other.json')],diagnostic=False))
        q=select(bad);self.assertTrue(q['applicable']);self.assertNotIn('plan',q['roles']);self.assertTrue(q['problems'])
        bad=copy.deepcopy(p);bad['stages'].append(copy.deepcopy(bad['stages'][0]));q=select(bad);self.assertTrue(q['applicable']);self.assertNotIn('plan',q['roles']);self.assertTrue(q['problems'])
        bad=copy.deepcopy(p);bad['stages']=[x for x in bad['stages'] if x['id']=='worker-final-plan'];bad['stages'][0]['run']=['untrusted'];q=select(bad);self.assertTrue(q['applicable']);self.assertNotIn('plan',q['roles'])
    def test_standalone_source_plan_has_no_native_delivery_collision(self):
        m,p,live,select=self.fixture('bloodshot',False,48)
        simple=dict(name=p['name'],fps=24,stages=[x for x in p['stages'] if x['id']=='worker-final-plan'])
        self.assertFalse(select(simple)['applicable'])
        malformed=dict(simple,render_mode='bloodshot');q=select(malformed);self.assertTrue(q['applicable']);self.assertTrue(q['problems'])
        # Even mocked live gate lookup cannot stand in for sealed receipt in
        # ordinary selection without explicit test witness injection.
        from unittest.mock import patch
        with patch.object(S,'witness_default',return_value=True):
            q=S.select(m,p,O.files_now(m));self.assertNotIn('plan',q['roles']);self.assertTrue(q['problems'])
    def test_current_actual_witness_required_not_mocked_by_default(self):
        m,p,live,_=self.fixture('bloodshot',False,24);q=S.select(m,p,O.files_now(m));self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles'])
if __name__=='__main__':unittest.main(verbosity=2)
