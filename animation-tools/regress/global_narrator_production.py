"""Standalone source-bound original narrator request/proof metadata controls.
No media, real enrolled reviewer or source authority is fabricated.
"""
import copy,sys,unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from narration import global_narrator_production as G
from regress.scene_narration_projection import source,alignment,review
from regress.scene_intrinsic_binding import pin
def fixture(k):
    src,rd=source(k);a=G.SA.compile(src,rd);j=G.J.compile(src,rd,a);join=G.JOIN.compile(src,rd,a,j);text,al=alignment(src,join)
    md=dict(format=G.R.SOURCE+'-1',text=text,alignment=al);intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='Synthetic metadata scope')
    req=G.source_scope(src,rd,intent,md,pin('source','story-source'),pin('reading','story-reading'),pin('intent','audio-intent'),pin('metadata',G.R.SOURCE),'source-event','e'*64)
    Q=req['review_scope'];rp=pin('request',G.REQUEST);ap=pin('audio',G.AUDIO,Q['input_sha256']['audio']);N=Q['total_samples'];d=Fraction(N,48000)
    pcm=dict(raw_sha256=ap['sha256'],pcm_sha256='c'*64,channels=1,rate=48000,width=2,samples_per_channel=N,duration=[d.numerator,d.denominator])
    rev=review(Q,text)['review'];speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Inert exact speaker metadata test, not listening.')
    w=G.reviewer_row(req,rp,ap,text,pcm,rev,speaker)
    identity=dict(event='test-only',by='test-only',key_id='test-only',evidence_sha256=G.W.sha(G.W.canon(w)))
    return [req,rp,ap,src,rd,intent,md,pcm,rev,speaker,identity]
class Tests(unittest.TestCase):
    def test_two_source_requests(self):
        for k in (0,1):
            args=fixture(k);q=args[0];self.assertFalse(q['independent_review_verified']);self.assertFalse(q['actual_original_pcm_verified'])
            d=G.proof(*args)
            self.assertEqual(d['global_samples'],q['global_samples']);self.assertEqual(d['projection']['join_sha256'],q['join_sha256']);self.assertEqual(d['original_audio'],args[2]);self.assertFalse(d['retimed']);self.assertFalse(d['production_release'])
            for f in ('source','grant','audio','clock','stale-request','foreign-meaning','word','gap','speaker','old-signature','draft-alias','projection'):
                x=copy.deepcopy(args)
                if f=='source':x[3]['sha256']='f'*64
                elif f=='grant':x[0]['source_event']='other'
                elif f=='audio':x[2]['sha256']='f'*64
                elif f=='clock':x[7]['samples_per_channel']-=1
                elif f=='stale-request':x[1]['version']+=1
                elif f=='foreign-meaning':x[8]['claims'][0]['text']='changed'
                elif f=='word':x[8]['word_observations'].pop()
                elif f=='gap':x[8]['gap_observations'].pop()
                elif f=='speaker':x[9]['decision']='DIEGETIC'
                elif f=='old-signature':x[10]['evidence_sha256']='f'*64
                elif f=='draft-alias':x[1]['kind']=G.G.KIND
                else:x[0]['scenes'].reverse()
                with self.subTest(f=f):self.assertRaises((ValueError,KeyError,AssertionError),G.proof,*x)
    def test_no_scope(self):
        for mode in G.MODES:
            with patch.object(G.TREE,'selected_tree',side_effect=AssertionError('private source access')) as tree,patch.object(G.PC,'exact',side_effect=AssertionError('private source access')) as exact,patch.object(G.SM,'read',side_effect=AssertionError('private media read')) as media:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64,parents=[],guard_parents=[])}}),id='x',project={})
                self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,G.stage_metadata,c.m,None,{},[],[],None,G.declaration(mode,'x'),mode=mode,approved_media=True)
                tree.assert_not_called();exact.assert_not_called();media.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
