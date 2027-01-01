"""Exact canonical chapter multi-unit timing controls, no actual audio/ASR.
Original chapter fixture envelopes and signer keys are disposable. Aligned
word windows are explicit numerical metadata, never a timing witness.
"""
import copy,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import f5_chapter_intent as F
from regress.f5_narration_plan_timing import rat,span,compile
from plan import story,planner as P,readings as RD,schema as X
from studio import plan_compilation as AP
from narration import plan_timing as N
from series import chapter_coverage_record as CC
from motion import worker as W
import keys,signer

def metadata(p):
    B=[];S=[];words=[];gaps=[];at=Fraction(0)
    assert len(p['beats'])==len(p['shots'])
    for i,(b,old) in enumerate(zip(p['beats'],p['shots'])):
        assert old['beats']==[b['id']] and old['units']==b['units']
        frames=old['f'][1]-old['f'][0]
        d=Fraction(min(frames+4,P.SHOT_MAX),24);z=at+d
        u=b['units'];sid=old['id'];bid=b['id'];first=at+Fraction(1,4);last=first+Fraction(1,4)
        words.append(dict(i=i,shot_id=sid,beat_id=bid,time=span(first,last),text='word'))
        for a,e in ((at,first),(last,z)):
            if a<e:gaps.append(dict(id='gap-'+str(len(gaps)),shot_id=sid,beat_id=bid,time=span(a,e),source_ids=u,kind='hold',intent='Preserve exact canonical source context'))
        n=[int(at*240),int(z*240)]
        S.append(dict(id=sid,beat_id=bid,source_ids=u,word_range=[i,i+1],native_range=n,time=span(at,z),duration=rat(d),exposure_requests={str(r):dict(frame_range=[n[0]//(240//r),n[1]//(240//r)],frames=(n[1]-n[0])//(240//r),drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)}))
        B.append(dict(id=bid,shot_ids=[sid],source_ids=u,word_range=[i,i+1],native_range=n));at=z
    return dict(format='narration-aligned-timing-1',version=1,authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256={k:'1'*64 for k in ('text','audio','words','scope','plan')},duration=rat(at),hz=rat(240),samples_n=int(at*240)+1,common_cut_step_native=20,export_frames={str(r):int(at*r) for r in (24,48,60)},shots=S,beats=B,words=words,silence_obligations=gaps,verdict='PASS',blocking=False,findings=[],timing_witness=dict(status='NEEDS REVIEW',independent_word_time_witness_required=True,independent_verified_transcription_required=True),production_blocking=True)

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve()
        self.trust,self.people=keys.make(self.home/'keys',{'reviewer':'reviewer','reader-a':'reader','reader-b':'reader'})
    def plan(self,args):
        q=F.fixture(self.home,*args);docs,_=F.envelopes(q,*args[1:]);r=RD.new_register(q['text'],q);raws=[]
        for raw in docs:
            d=W.exact_json(raw,'disposable reader');d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(r,raw,q['text'],F.T,chapter_request=q);raws.append(raw)
        reading=RD.compare(q['text'],raws,r,chapter_request=q)['reading'];source=story.text_source(q['text'],'typed story')
        p=P.make(source,reading=reading,delivery_rates=(24,48,60));reading['review']=RD.review(p,self.people['reviewer'],'disposable exact canonical comprehension fixture')
        p=AP.compile_semantics(source,reading,{'fps':[24,48,60]},q)
        self.assertFalse([f for f in X.check(p) if f['verdict'] in ('FAIL','NEEDS REVIEW')])
        self.assertTrue(all(len(b['units'])==4 for b in p['beats']))
        return q,p
    def test_two_actual_source_cohorts_and_exact_crosswalk(self):
        with patch.object(signer,'TRUST',self.trust):
            for args in [('cedar','Mira','walks','garden',['cup','crate']),('elm','Niko','runs','orchard',['basket','lamp'])]:
                with self.subTest(chapter=args[0]):
                    request,p=self.plan(args);al=metadata(p);q,r=compile(p,al)
                    self.assertEqual(q['source'],p['source']);self.assertEqual(q['reader'],p['reader']);self.assertEqual(q['actions'],p['actions'])
                    self.assertEqual([s['units'] for s in q['shots']],[s['units'] for s in p['shots']]);self.assertEqual([s['id'] for s in q['shots']],[s['id'] for s in p['shots']])
                    self.assertEqual(CC.downstream(p,request),CC.downstream(q,request))
                    self.assertEqual(r['status'],'NEEDS REVIEW');self.assertTrue(r['production_blocking']);self.assertFalse([v for v in X.check(q) if v['verdict'] in ('FAIL','NEEDS REVIEW')])
                    self.assertNotEqual(q['timing']['frames'],p['timing']['frames'])
    def test_pure_approved_panel_crosswalk_successor_and_faults(self):
        # This tests the semantic crosswalk only; the independently current
        # registered approval and signed narration timing are separate gates.
        from studio import native_chapter_coverage as NC
        with patch.object(signer,'TRUST',self.trust):
            request,p=self.plan(('bay','Lina','walks','hall',['box','lamp']))
            q,_=compile(p,metadata(p))
            plan=self.home/'plan.json';package=self.home/'package.json'
            plan.write_bytes(W.canon(p));package.write_bytes(W.canon(dict(request=request)))
            class ExactRead:
                def file(self,i):return {'original':plan,'source':package}[i]
            proof=dict(roles=dict(plan=dict(id='original'),source=dict(id='source')),coverage=dict(downstream=CC.downstream(p,request)))
            self.assertEqual(NC.covered_retime(ExactRead(),proof,q),proof['coverage']['downstream'])
            for f in (lambda x:x['shots'][0].update(id='foreign'),lambda x:x['actions'][0].update(actor='foreign'),lambda x:x['beats'][0]['units'].pop()):
                bad=copy.deepcopy(q);f(bad)
                with self.assertRaises(ValueError):NC.covered_retime(ExactRead(),proof,bad)
    def test_missing_duplicate_reordered_context_and_foreign_shot_hold(self):
        with patch.object(signer,'TRUST',self.trust):
            _,p=self.plan(('ash','Tari','walks','room',['pail','box']))
            al=metadata(p)
            for mutate in ('missing','duplicate','reordered','shot'):
                bad=copy.deepcopy(al)
                if mutate=='shot':
                    bad['shots'][0]['id']='foreign-shot';bad['beats'][0]['shot_ids']=['foreign-shot'];bad['words'][0]['shot_id']='foreign-shot'
                    for g in bad['silence_obligations']:
                        if g['beat_id']==bad['beats'][0]['id']:g['shot_id']='foreign-shot'
                else:
                    u=bad['shots'][0]['source_ids']
                    if mutate=='missing':u=u[:-1]
                    if mutate=='duplicate':u=u+[u[-1]]
                    if mutate=='reordered':u=list(reversed(u))
                    bad['shots'][0]['source_ids']=bad['beats'][0]['source_ids']=u
                    for g in bad['silence_obligations']:
                        if g['beat_id']==bad['beats'][0]['id']:g['source_ids']=u
                with self.assertRaises(N.Refused):compile(p,bad)
if __name__=='__main__':unittest.main(verbosity=2)
