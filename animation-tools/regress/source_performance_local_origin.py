"""Exact current source-local projected reader/plan boundary, chapter data
fixtures only, no actual media, real approval or signatures."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import source_performance as SP,chapter_scene_runtime as CT,worker as W
from studio import chapter_scene_ordinary as COP
from regress.chapter_global_source_scope import numeric
from regress import chapter_scene_local_metric as CM
from regress.scene_global_visual_admission import docpin
class Tests(unittest.TestCase):
    def test_actual_chapter_projected_performer_and_source_scope(self):
        orig=CM.Fixture.fixture
        def nod(self,h,series,actor,_,locations,props,**kw):return orig(self,h,series,actor,'nods',locations,props,**kw)
        with tempfile.TemporaryDirectory() as t:
            for label,who,place,prop in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station'],['cup'])]:
                h=Path(t).resolve()/label;h.mkdir()
                with patch.object(CM.Fixture,'fixture',nod):x=numeric(h,label,who,place,prop)
                a=x[-1][0];d=a['runtime'];r=d['scope'];P=a['plan'];rp=a['runtime_pin'];sp=r['normalized'];rr=r['reading'];intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='inert test no actual narrator')
                source,reading,scope=SP.projection_identity(P,d,rp,sp,rr,r['source_event']);self.assertEqual(scope['origin'],'canonical-chapter-panels');self.assertEqual(scope['source_panels'],r['source_panels']);self.assertEqual(scope['reader_authority'],'EXACT_INDEPENDENTLY_APPROVED_SOURCE_RUNTIME_PROJECTION_NOT_NEW_BLIND_READ')
                req=SP.obligations(P,source,reading,intent);self.assertEqual(len(req['events']),1);self.assertEqual(req['events'][0]['verb'],'nod');self.assertEqual(req['events'][0]['event'],scope['source_events'][0])
                for f in ('stale-runtime','foreign-original-source','wrong-reader','forged-local-read','wrong-panel','wrong-source-event','changed-projected-event','changed-source-actor','wrong-clock'):
                    q,p,s0,r0=copy.deepcopy((d,rp,sp,rr));q0=copy.deepcopy(P);ev=r['source_event']
                    if f=='stale-runtime':p['sha256']='f'*64
                    elif f=='foreign-original-source':s0['id']='foreign'
                    elif f=='wrong-reader':r0['id']='foreign'
                    elif f=='forged-local-read':q['scope']['projected_reader']['recorded_as']='live'
                    elif f=='wrong-panel':q['scope']['source_panels']=[]
                    elif f=='wrong-source-event':ev='foreign'
                    elif f=='changed-projected-event':q['scope']['projected_reader']['events']=[]
                    elif f=='changed-source-actor':q0['actions'][0]['actor']='foreign'
                    elif f=='wrong-clock':q['scope']['global_frames'][1]+=1
                    if f in ('forged-local-read','wrong-panel','changed-projected-event','wrong-clock'):p['sha256']=W.sha(W.canon(q)+b'\n')
                    with self.subTest(f=f):self.assertRaises(ValueError,SP.projection_identity,q0,q,p,s0,r0,ev)
                # Actual selected source_inputs path. Explicit mock upstream
                # replay boundary stands in for unavailable real reviewer,
                # never signs or records any local or source approval.
                pp=a['plan_pin'];ip=docpin('intent','audio-intent',intent);docs={pp['id']:P,rp['id']:d,sp['id']:x[1],rr['id']:x[2],ip['id']:intent}
                rec={p0['id']:(None,dict(p0,draft=False,parents=[])) for p0 in (pp,rp,sp,rr,ip)}
                rec[pp['id']][1]['parents']=[{'id':rp['id']}];rec[rr['id']][1]['parents']=[{'id':sp['id']}]
                R={'plan-2':pp['id'],'story-source':sp['id'],'story-reading':rr['id'],'audio-intent':ip['id']}
                st=dict(run=['{py}',COP.WORKER,COP.PLAN],makes=[COP.declaration(COP.PLAN,pp['id'])],inputs=[rp['id']])
                c=NS(project={'stages':[st]});m=NS(d={'source':{'event':r['source_event']}},source_ok=lambda:True,_upstream=lambda _: {sp['id'],rr['id']})
                with patch.object(SP,'data',side_effect=lambda _,i:docs[i]),patch.object(SP.PC,'approved'),patch.object(CT,'prior_gate') as gate,patch.object(COP,'prior') as ordinary:
                    z=SP.selected_requirements(m,c,rec,list(R.values()),[]);gate.assert_called_once();ordinary.assert_called_once();self.assertEqual(z['local_source_scope'],scope);self.assertEqual(z['obligations'],req)
                    st['inputs']=['wrong'];self.assertRaises(ValueError,SP.selected_requirements,m,c,rec,list(R.values()),[])
if __name__=='__main__':unittest.main(verbosity=2)
