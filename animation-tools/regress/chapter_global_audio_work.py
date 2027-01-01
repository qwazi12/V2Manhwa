"""Actual unrelated canonical chapter numeric source scopes. No audio/media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import chapter_global_audio_work as A
from regress.chapter_global_source_scope import numeric,pin,G,W

def document_pin(i,k,d):return dict(pin(i,k),sha256=W.sha(W.canon(d)+b'\n'))
class Tests(unittest.TestCase):
    def test_exact_canonical_source_and_clock(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);s=G.scope(*args);sp=document_pin('global-chapter',G.KIND,s);plans=[dict(pin=x['plan_pin'],doc=x['plan']) for x in args[-1]]
                for mode in ('wordless','spoken'):
                    intent=dict(format='audio-intent-1',narration=mode,reason='Explicit synthetic original source intent',effects=True);ip=document_pin('intent','audio-intent',intent)
                    q=[s,sp,intent,ip,plans];d=A.scope(*q)
                    self.assertEqual(d['global_samples'],s['global_samples']);self.assertEqual([z['scene'] for z in d['scenes']],[z['scene'] for z in s['scenes']]);self.assertEqual(d['canonical_panels'],s['canonical_panels'])
                    self.assertEqual(d['narrator']['copy_once_when_approved'],mode=='spoken');self.assertIsNone(d['narrator']['measured_clock']);self.assertIsNone(d['narrator']['actual_original_audio'])
                    self.assertFalse(d['actual_global_audio_verified']);self.assertFalse(d['production_release']);self.assertTrue(all(z['actual_local_effects_master'] is None and z['local_narrator_copy_authorized'] is False for z in d['scenes']))
                    for f in ('source-hash','typed-alias','missing-scene','wrong-plan','cut','credit','natural-clock','fake-measured','intent-mix','no-effects','duplicate-events'):
                        bad=copy.deepcopy(q);a,b,c,e,p=bad
                        if f=='source-hash':b['sha256']='f'*64
                        elif f=='typed-alias':a['origin']='typed-original'
                        elif f=='missing-scene':p.pop()
                        elif f=='wrong-plan':p[0]['pin']=dict(p[0]['pin'],id='foreign')
                        elif f=='cut':
                            if not a['cuts']:continue
                            a['cuts'][0]['global_sample']+=1
                        elif f=='credit':a['canonical_panels']+=a['credit_only_panels'] or ['invented-credit']
                        elif f=='natural-clock':a['global_samples'][1]+=1
                        elif f=='fake-measured':a['narration_timing_verified']=True
                        elif f=='intent-mix':c['mix_requirements']=['unreviewed']
                        elif f=='no-effects':c['effects']=False
                        else:a['scenes'][0]['source_events']+=a['scenes'][0]['source_events']
                        if f!='source-hash':
                            a['scope_sha256']=G.X.sha({k:v for k,v in a.items() if k!='scope_sha256'});b['sha256']=W.sha(W.canon(a)+b'\n')
                        e['sha256']=W.sha(W.canon(c)+b'\n')
                        with self.subTest(source=label,mode=mode,fault=f):self.assertRaises(ValueError,A.scope,*bad)
    def test_measured_clock_compatibility_requires_refit(self):
        # Planner core is a separate independently developed predecessor.
        # Absence is a real HOLD, not a fabricated timing fixture.
        try:
            from narration import chapter_scene_timing as T
            from regress.chapter_scene_timing import aligned
        except ImportError:self.skipTest('chapter timing core not yet integrated')
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);q,S,R=args[:3];s=G.scope(*args);sp=document_pin('global-chapter',G.KIND,s);plans=[dict(pin=x['plan_pin'],doc=x['plan']) for x in args[-1]]
                intent=dict(format='audio-intent-1',narration='spoken',reason='Explicit original narrator fixture',effects=True);w=A.scope(s,sp,intent,document_pin('intent','audio-intent',intent),plans)
                text,alignment=aligned(q,S,R,width=96);timing=T.fit(q,S,R,text,alignment)
                x=A.measured_timing_compatibility(s,sp,w,q,S,R,text,alignment,timing)
                self.assertFalse(x['actual_pcm_verified']);self.assertFalse(x['actual_audio_admission']);self.assertTrue(x['requires_source_local_metric_runtime_motion_sound_visual_refit'])
                for f in ('wrong-clock','foreign','fake-review','missing-word','wrong-work'):
                    w0=copy.deepcopy(w);v=copy.deepcopy(timing)
                    if f=='wrong-clock':v['global_pcm_samples'][1]+=1
                    elif f=='foreign':v['source_schedule_sha256']='f'*64
                    elif f=='fake-review':v['actual_pcm_verified']=True
                    elif f=='missing-word':v['scenes'][0]['fragments'].pop()
                    else:w0['global_narration']='wordless'
                    self.assertRaises(ValueError,A.measured_timing_compatibility,s,sp,w0,q,S,R,text,alignment,v)
    def test_no_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no separate current private scope')),patch.object(A.PC,'exact') as read,patch.object(A.TREE,'selected_tree') as tree:
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(A.roles([G.KIND,'audio-intent']));self.assertFalse(A.roles([G.KIND,'audio-intent','narration-source-audio']));self.assertFalse(A.roles(['typed-scene-local-metric-work-orders','audio-intent']))
if __name__=='__main__':unittest.main(verbosity=2)
