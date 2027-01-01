"""Pure structural future review controls and no-scope refusals.
No actual media bytes/files, decoder, signing keys or observer."""
import copy,sys,unittest
from pathlib import Path
from fractions import Fraction as F
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from scene_narration_projection import source,SA,J,JOIN,alignment,review
from narration import scene_narration_projection as P,scene_narration_review as R,scene_narration_record as SR

class Tests(unittest.TestCase):
    def test_two_exact_future_witness_contracts(self):
        for k in (0,1):
            src,r=source(k);a=SA.compile(src,r);j=J.compile(src,r,a);join=JOIN.compile(src,r,a,j);text,al=alignment(src,join)
            Q=P.request(src,r,a,j,join,al,text);w=review(Q,text)
            dialogue=R.SD.derive(src,r,assembly=a,roster=j,join=join)
            req=dict(format=SR.RULES,review_scope=Q,production_blocking=True,projection=dict(independent_review_verified=False),source_event='synthetic-event',source_scope_sha256='1'*64,original_metadata=dict(id='original-metadata'),source_dialogue_work=dialogue,source_dialogue_review_scope=R.SD.review_scope(dialogue))
            pins=[dict(id='requirements',kind=SR.KIND,version=2,fp='2'*64,sha256='3'*64),dict(id='narration-source-audio:original',kind=R.AUDIO,version=1,fp='4'*64,sha256=Q['input_sha256']['audio'])]
            n=Q['total_samples'];d=F(n,48000)
            pcm=dict(raw_sha256=pins[1]['sha256'],pcm_sha256='5'*64,channels=1,rate=48000,width=2,samples_per_channel=n,duration=[d.numerator,d.denominator])
            speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Synthetic structural test only, not actual listening')
            out=R.reviewer_row(req,*pins,text,pcm,w['review'],speaker)
            self.assertEqual(out['witness']['requirements'],pins[0]);self.assertEqual(out['witness']['original_audio'],pins[1]);self.assertEqual(out['witness']['word_gap_source_meaning']['scope']['join_sha256'],join['join_sha256'])
            # Unsigned template explicitly never becomes review proof.
            m=SimpleNamespace(verdict=lambda *_:None)
            with self.assertRaisesRegex(ValueError,'missing or wrong exact current independently signed'):R.independent(m,'requirements',out)
            for f in ('audio','samples','rate','duration','pcm','role','source','gap','word','speaker','promotion','text'):
                c=copy.deepcopy(req);ps=copy.deepcopy(pins);p=copy.deepcopy(pcm);q=copy.deepcopy(w['review']);s=copy.deepcopy(speaker);t=text
                if f=='audio':p['raw_sha256']='6'*64
                elif f=='samples':p['samples_per_channel']+=1
                elif f=='rate':p['rate']=44100
                elif f=='duration':p['duration']=[d.numerator+1,d.denominator]
                elif f=='pcm':p['pcm_sha256']='not-a-digest'
                elif f=='role':ps[1]['kind']='data'
                elif f=='source':q['claims'][0]['task_ids'].append(q['claims'][1]['task_ids'][0])
                elif f=='gap':q['gap_observations'].pop()
                elif f=='word':q['word_observations'][0]['scope']['samples'][1]+=1
                elif f=='speaker':s['decision']='CHARACTER_DIALOGUE'
                elif f=='promotion':c['projection']['independent_review_verified']=True
                elif f=='text':t+=' foreign'
                with self.subTest(source=k,fault=f),self.assertRaises(ValueError):R.reviewer_row(c,*ps,t,p,q,s)
    def test_no_scope_before_access(self):
        # All path, manifest tree and PCM reads are poisoned. Code-only
        # preview is harmless and every live entry refuses before access.
        def forbidden(*a,**kw):raise AssertionError('audio/manifest access occurred without scope')
        with patch.object(R.TREE,'selected_tree',side_effect=forbidden),patch.object(R.CW,'attempt_folder',side_effect=forbidden),patch.object(R.SM,'read',side_effect=forbidden),patch.object(R.SR,'pcm_proof',side_effect=forbidden),patch.object(R,'Manifest',side_effect=forbidden):
            self.assertEqual(R.stage_metadata(None,None,None,None,None,None,None)['authority'],'CODE_ONLY_NO_OUTPUT')
            for f,args in [(R.stage_metadata,(None,None,None,None,None,None,None)),(R.derive,(None,None,None,None,None,None)),(R.original_audio,(None,None,None,None,None,None))]:
                kw={'code_only':False} if f is R.stage_metadata else {}
                with self.assertRaises(R.MA.Refused):f(*args,**kw)
            ctx=SimpleNamespace(id='reviewed',m=SimpleNamespace(d={'artifacts':{'reviewed':dict(version=1,fp='a'*64,sha256='b'*64)}}))
            q=R.gate(ctx);self.assertEqual([(x['rule'],x['verdict']) for x in q],[('SNRG-01','NEEDS REVIEW')])
        self.assertTrue(R.roles([SR.KIND,R.AUDIO]));self.assertFalse(R.roles([R.AUDIO,SR.KIND]))
if __name__=='__main__':unittest.main(verbosity=2)
