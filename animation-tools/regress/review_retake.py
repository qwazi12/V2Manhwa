"""Data-only exact graph retake tests; no media, real approval or workers."""
import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'gates')]
import run
from studio import review_retake as Q,repair
from manifest import Manifest
from finish import production_cels as PC
from regress.f_ordinary_prop_playback import fixture,answers
from types import SimpleNamespace
class Graph:
    below=repair.Project.below
    def __init__(self):self.need={};self.stages={};self.made={};self.kids={}
    def put(self,i,k,parents,guards=(),draws=None,shot=None,frames=None,fps=None,stage=None):
        sid=stage or 'stage-'+i;o=dict(id=i,kind=k,path=i+'.json')
        for n,v in [('draws',draws),('shot',shot),('frames',frames),('fps',fps)]:
            if v is not None:o[n]=v
        self.stages.setdefault(sid,dict(id=sid,run=['{py}','fixture.py'],department='sound' if 'sound' in k else 'drawing',makes=[]))['makes'].append(o);self.made.setdefault(sid,[]).append(i)
        self.need[i]=dict(stage=sid,kind=k,inputs=set(parents),guards=set(guards))
        for p in (*parents,*guards):self.kids.setdefault(p,set()).add(i)
def setup(tmp):
    m=Manifest(Path(tmp)/'manifest.json',project='inert');G=Graph()
    def add(i,k,parents=(),guards=(),draws=None,shot=None,frames=None,fps=None,stage=None):
        p=m.root/(i+'.json');p.write_text('{}');m.register(i,k,p.name,parents=parents,guard_parents=guards,draws=draws,shot=shot,frames=frames)
        G.put(i,k,parents,guards,draws,shot,frames,fps,stage)
    for actor,shot in [('clerk','s0'),('guest','s0'),('porter','s1')]:
        d=dict(actor=actor,side='L',part='hand',item=PC.digest(actor))
        add(actor+'-cel','production-cel',shot=shot,frames=[0,1],draws=d)
        add(actor+'-raster','bloodshot-raster',(actor+'-cel',),shot=shot,frames=[10,11],fps=24,draws=d)
    add('sound-report','sound-worker-report',stage='sound-worker')
    add('sound-mix','sound-worker-pcm',stage='sound-worker')
    add('guard-cel','production-cel',shot='s0',frames=[10,11],draws=dict(actor='guard',side='L',part='hand',item='c'*64))
    add('visual','ordinary-prop-rendered',('clerk-raster','guest-raster','porter-raster'),('guard-cel',))
    a=fixture();j=Q.AV.build_job(*a)
    for role,p in list(j['inputs'].items()):
        if role=='visual':i='visual'
        else:
            i=p['id']
            if role=='sound_master':add(i,p['kind'],('sound-report','sound-mix'))
            elif role=='master':add(i,p['kind'],('visual','sound-report','sound-mix'))
            else:add(i,p['kind'])
        j['inputs'][role]=PC.pin(m.d['artifacts'][i])
    add('review-job',Q.AV.JOB,tuple(p['id'] for p in j['inputs'].values()))
    add('later-owner','ordinary-prop-owner-review-work-order',('review-job',))
    add('unrelated','production-cel')
    return m,G,j
def failed(job,category='identity-anatomy-attachments'):
    a=answers(job);o=next(x for x in a if x['id'].startswith('playback:s0:'))
    o['verdict']='FAIL';o['defects']=[dict(frame=1,sample=2000,category=category,observed='Detached hand or audible fixture defect.')];return a
class T(unittest.TestCase):
    def test_actual_recorded_held_art_and_guard_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,j=setup(tmp);A=m.d['artifacts'];z=Q.draft_orders(A,G,'review-job',j,failed(j))[0];ids={x['target']['id'] for x in z['candidates']}
            self.assertIn('clerk-raster',ids);self.assertIn('clerk-cel',ids);self.assertIn('guest-cel',ids)
            self.assertNotIn('porter-cel',ids);self.assertNotIn('guard-cel',ids);self.assertNotIn('unrelated',ids)
            self.assertFalse(z['actionable']);self.assertEqual(z['status'],'NEEDS REVIEW')
            target=next(x for x in z['candidates'] if x['target']['id']=='clerk-cel');im=Q.impact(A,G,target,'review-job')
            self.assertTrue({'clerk-raster','visual','master','review-job','later-owner'}<=set(im['invalidates']))
            self.assertFalse({'guest-cel','sound-report','unrelated'}&set(im['invalidates']))
    def test_sound_atomic_and_no_visual_retake(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,j=setup(tmp);z=Q.draft_orders(m.d['artifacts'],G,'review-job',j,failed(j,'audibility-quality-levels'))[0]
            target=next(x for x in z['candidates'] if x['target']['id']=='sound-report')
            im=Q.impact(m.d['artifacts'],G,target,'review-job')
            self.assertEqual(set(im['atomic_output_ids']),{'sound-report','sound-mix'})
            self.assertFalse({'visual','clerk-raster','guest-cel'}&set(im['invalidates']))
            self.assertIn('review-job',im['invalidates']);self.assertIn('later-owner',im['invalidates'])
    def test_stale_scope_and_wrong_cause(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,j=setup(tmp);A=m.d['artifacts']
            bad=copy.deepcopy(j);bad['inputs']['master']['sha256']='9'*64
            with self.assertRaises(PC.Invalid):Q.draft_orders(A,G,'review-job',bad,failed(bad))
            # Stale dependency pin after exact bytes re-registration; no media.
            (m.root/'clerk-cel.json').write_text('{"changed":true}');m.register('clerk-cel','production-cel','clerk-cel.json',shot='first',frames=[0,1],draws=G.stages['stage-clerk-cel']['makes'][0]['draws'])
            with self.assertRaises(PC.Invalid):Q.draft_orders(m.d['artifacts'],G,'review-job',j,failed(j))
    def test_visual_only_actual_frame_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,_=setup(tmp)
            for i,k,parents in [('clip','ordinary-prop-visual-video',('visual',)),('visual-job',Q.VS.JOB,('clip','visual'))]:
                (m.root/(i+'.json')).write_text('{}');m.register(i,k,i+'.json',parents=parents);G.put(i,k,parents)
            clip=PC.pin(m.d['artifacts']['clip']);u=dict(id='first/1',scope_sha256='a'*64,visual_clip=clip,rate=24,shot='s0',frame_ids=[1,2],frame_roster_sha256='b'*64,kind='actual-composite')
            job=dict(kind=Q.VS.JOB,scope=dict(units=[u]))
            answer={k:u[k] for k in ('id','scope_sha256','visual_clip','rate','shot','frame_ids','frame_roster_sha256')}
            answer.update(method=Q.VS.METHOD,verdict='FAIL',observed='Synthetic detached hand source scope only.',defects=[dict(frame=1,category='anatomy',observed='Detached hand')])
            order=Q.draft_orders(m.d['artifacts'],G,'visual-job',job,[answer])[0]
            self.assertEqual(order['defect']['native_i'],10);self.assertIn('clerk-cel',{x['target']['id'] for x in order['candidates']})
            self.assertNotIn('porter-cel',{x['target']['id'] for x in order['candidates']})
            bad=copy.deepcopy(answer);bad['defects'][0]['frame']=3
            with self.assertRaises(PC.Invalid):Q.draft_orders(m.d['artifacts'],G,'visual-job',job,[bad])
    def test_every_reviewable_fault_has_a_producer_route(self):
        import policy as PL
        owed={c for v in Q.AV.CONTINUITY.values() for c in v}
        self.assertFalse((owed|set(Q.AV.CHECKS))-set(Q.CATS))
        for c in owed:self.assertFalse(Q.CATS[c]-set(PL.POLICY['gates'])-set(PL.POLICY['raw']),c)
    def test_continuity_fault_stays_in_its_own_shot(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,j=setup(tmp);a=answers(j);o=next(x for x in a if x['id'].startswith('finished-state:s0:'))
            o['verdict']='FAIL';o['defects']=[dict(frame=1,sample=2000,category='planned-state-held',observed='The costume changes colour inside the shot.')]
            z=Q.draft_orders(m.d['artifacts'],G,'review-job',j,a)[0];ids={x['target']['id'] for x in z['candidates']}
            self.assertEqual(z['defect']['shot'],'s0');self.assertIn('clerk-cel',ids);self.assertNotIn('porter-cel',ids);self.assertFalse(z['actionable'])
    def test_no_diagnosis_or_private_scope(self):
        self.assertFalse(Q.DIAGNOSERS)
        with tempfile.TemporaryDirectory() as tmp:
            m,G,j=setup(tmp);row=Q.draft_orders(m.d['artifacts'],G,'review-job',j,failed(j))[0]
            with self.assertRaises(PC.Invalid):Q.selected_order(m.d['artifacts'],G,m,row,dict(target={'id':'foreign'},reason='Foreign producer target.',signature={}),[])
            with self.assertRaises(Exception):Q.plan_current(G,m,'review-job') # no signed active media scope
if __name__=='__main__':unittest.main()
