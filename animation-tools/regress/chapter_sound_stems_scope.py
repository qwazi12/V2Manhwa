"""Multiple exact scene-local stem declarations/receipts; no staged media."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import run as RUN,department_graph as DG,lineage as L
from finish import sound_coordinator as SC,procedural_sound_source as PS,local_audio_scope as LA
from regress.preview_visual_receipt_scope import h,pin
class Tests(unittest.TestCase):
    def test_two_scene_packages_and_receipts(self):
        seen=set()
        for label,local in [('station',LA.CHAPTER_KIND),('orchard',LA.KIND)]:
            outids={p:label+'-stem-'+str(i) for i,p in enumerate(SC.STEMS)}
            O=DG.declaration('sound-stems',label,{'output_ids':outids,'scoped':True})[2]
            paths={o['path'] for o in O};self.assertFalse(paths&seen);seen|=paths;self.assertEqual(len({str(Path(p).parent) for p in paths}),1)
            ks=[k if k!='audio-intent' else local for k in SC.BASE.values()]+list(PS.EXTRA)+['wind-source','wind-contract','wind-pin','wind-field','skeleton',LA.runtime_kind(local)]
            S=[pin(label+str(i),k) for i,k in enumerate(ks)];G=[pin('code'+label,'code')]
            st=dict(id=label,run=['{py}',SC.COMMAND,'sound-stems'],inputs=[q['id'] for q in S],makes=O)
            self.assertEqual(RUN.coordinator_mode(st),'sound-stems')
            F={o['path']:dict(sha256=h(o['id']),bytes=1) for o in O}
            w=dict(format=SC.RULES,mode='sound-stems',selected=S,guards=G,provider_authorized=False,release=False,production_approved=False,outputs={o['id']:dict(kind=o['kind'],path=o['path'],**F[o['path']]) for o in O},authority='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY',requires_independent_listening=True,tools={k:dict(path='/inert/'+k,sha256=h(k)) for k in ('ffmpeg','ffprobe')},samples_per_channel=200,report_sha256=F[next(o['path'] for o in O if o['kind']=='sound-worker-report')]['sha256'],unresolved=[],codec_supervision='exact pinned executable before/after each invocation; shared monotonic child-process deadline')
            self.assertTrue(L.sound_proof_matches(st,w,F,S,G))
            for f in ('split','foreign-anchor','wrong-role','legacy-path','foreign-voice'):
                ss,ww,ff,s0=copy.deepcopy((st,w,F,S))
                if f=='split':ss['makes'][0]['path']='foreign/effects.wav'
                elif f=='foreign-anchor':ss['makes'][-1]['id']='foreign'
                elif f=='wrong-role':s0[-1]['kind']='data';ww['selected'][-1]['kind']='data'
                elif f=='legacy-path':ss['makes'][0]['path']='sound/worker/effects.wav'
                else:
                    s0.extend(pin('voice'+str(i),k) for i,k in enumerate(['narration','narration-source-audio','data','data','data','data']));ww['selected']=s0;ss['inputs']=[q['id'] for q in s0]
                self.assertFalse(L.sound_proof_matches(ss,ww,ff,s0,G),f)
            legacy=SC.stem_declarations(outids);SC.declaration('sound-stems',{'stages':[dict(st,makes=legacy)]},legacy)
if __name__=='__main__':unittest.main(verbosity=2)
