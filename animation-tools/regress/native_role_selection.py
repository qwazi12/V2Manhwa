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
            p['stages'].append(dict(id=sid,run=list(worker),makes=[o],diagnostic=False))
            q=h/'.store'/sid/'generation1'/path;q.parent.mkdir(parents=True);q.write_bytes(W.canon(v or {'fixture':'metadata-not-media','role':i}))
            m.register(i,k,str(q.relative_to(h)),parents=list(parents));return i
        source('story','story-source',{'fixture':'source'});source('reading','story-reading',{'fixture':'source reader'})
        original='base-plan' if retime else 'final-plan';final='final-plan'
        P=dict(format='plan-2',unresolved=[],fixture='not actual source approval')
        out(original,'plan-2','plan.json',S.PLAN_WORKERS[0],('story','reading'),P);live.add((original,'plan'))
        if retime:
            Q=dict(P,retime='fixture')
            a=m.d['artifacts'][original];t=dict(format='reviewed-narration-timing-1',inputs=dict(original_plan=dict(id=original,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])),plan=Q)
            out('timing','reviewed-narration-timing','reviewed-narration-timing.json',('{py}','narration/reviewed_coordinator.py','reviewed-narration-timing'),(original,),t);live.add(('timing','reviewed-timing'))
            out(final,'plan-2','reviewed-narration-plan.json',S.PLAN_WORKERS[1],('story','reading','timing'),Q);live.add((final,'plan'))
        out('motion','motion','motion.json',('fixture',),(final,));out('exposure','xsheet','xsheet.json',('fixture',),('motion',));out('picture','picture-plan','picture.json',('fixture',),('exposure','motion'));out('sound','sound-plan','sound-plan.json',('fixture',),('motion',))
        n=dict(format='native-obligation-intent-1',roles={k:S.pin(m.d['artifacts'][i]) for k,i in dict(plan=final,motion='motion',exposure='exposure',picture='picture',sound='sound').items()},rates={str(r):dict(fps=r,frames=2*r,clock_sha256='a'*64) for r in p['fps']},coverage={'export':dict(fps=projection,frames=2*projection)},authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False)
        out('noi','native-obligation-intent','native-obligation-intent.json',S.NOI_WORKER,(final,'motion','exposure','picture','sound'),n);live.add(('noi','native-obligations'))
        if profile=='bloodshot':
            for r in p['fps']:
                i='visual-'+str(r);out(i,'video',f'visual-{r}.mov',S.VIDEO_WORKER,('motion',),fps=r);live.add((i,'delivered'))
        for r in p['fps']:
            i='master-'+str(r);path=f'masters/{r}/master.mov' if profile=='bloodshot' else f'optical-masters/{r}/master.mov'
            out(i,'film',path,S.FILM_WORKER[profile],('motion','sound'),fps=r);live.update({(i,'timeline'),(i,'final-decoded')})
        out('soundtrack','soundtrack','soundtrack.json',('{py}','finish/sound_coordinator.py','sound-worker'),('motion','sound'));live.add(('soundtrack','soundtrack'))
        m.source('disposable metadata fixture; no actual production authorization',True,sign['fixture-owner'])
        def select(project=p):return S.select(m,project,O.files_now(m),witness=lambda i,g:(i,g) in live)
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
    def test_current_actual_witness_required_not_mocked_by_default(self):
        m,p,live,_=self.fixture('bloodshot',False,24);q=S.select(m,p,O.files_now(m));self.assertNotIn('plan',q['roles']);self.assertNotIn('film',q['roles'])
if __name__=='__main__':unittest.main(verbosity=2)
