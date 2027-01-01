"""Actual static whole-source release boundaries; inert metadata only."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import run as RUN,scene_global_publication as PUB,department_graph as DG,policy as PL
from film import scene_global_final_review as R,scene_global_mux as M
from manifest import promote,Blocked
def graph(n):
    S=[]
    def mk(kind,i,rate=None,prev=(),dummy=0):
        params={'output_id':i}
        if rate:params['fps']=rate
        worker,dept,o=DG.declaration(kind,i,params)
        s=dict(id=i,run=['{py}',worker,kind],department=dept,makes=o,needs=list(prev),inputs=list(prev) if not dummy else [f'data{z}' for z in range(dummy)])
        S.append(s);return i
    # Static valid coordinator declarations only, deliberately no artifact or
    # media registration. No gate beneath this fixture is assumed passed.
    va=mk(M.V_ADMISSION,'visual',dummy=1+9*n)
    aa=mk(M.BASE["audio_admission"],'audio',dummy=5+n)
    state=mk(M.STATE,'state',dummy=1+n)
    pcm=mk(M.BASE["audio_pcm"],'pcm',dummy=2)
    am=mk(M.BASE["audio_master"],'audio-master',dummy=2)
    reviews=[]
    for r in (24,48,60):
        c=mk(M.V_CLIP,'clip'+str(r),r,dummy=1+n);vm=mk(M.V_MASTER,'vm'+str(r),r,[va,c]);vr=mk(M.V_REVIEW,'vr'+str(r),r,[va,c,vm])
        b=[va,vm,c,vr,state,aa,am,pcm]
        a=mk(M.ADMISSION,'mux'+str(r),r,b);o=mk(M.OUTPUT,'mix'+str(r),r,[*b,a]);d=mk(M.DECODED,'decode'+str(r),r,[*b,a,o])
        reviews.append(mk(R.REVIEW,'review'+str(r),r,[a,o,d]))
    mk(R.COMPLETE,'final',prev=reviews)
    S.append(dict(id='local',run=['{py}','legacy.py'],makes=[dict(id='local-film',kind='film',path='local.mov')]))
    return dict(name='fixture-'+str(n),stages=S,render_mode='bloodshot')
class Test(unittest.TestCase):
    def test_exact_two_structural_graphs_and_no_release(self):
        self.assertNotIn('aggregate-final-playback',PL.POLICY['gates'][M.DECODED]);self.assertEqual(PL.POLICY['gates'][R.COMPLETE]['global-final-playback-complete'],R.rules(R.COMPLETE))
        for n in (1,2):
            p=graph(n);s=PUB.declaration_scope(p);self.assertEqual(set(s['rates']),{24,48,60});self.assertFalse(s['production_release'])
            self.assertIn('separate current owner',RUN.release_target(p,('local-film','local.mov'),PL.POLICY)['detail'])
            self.assertIn('separate current owner',RUN.release_target(p,('final','final.mov'),PL.POLICY)['detail'])
            for fault in ('missing-complete','missing-review','foreign-review','draft-review','mixed-output','same-rate','wrong-common'):
                q=copy.deepcopy(p);by={x['id']:x for x in q['stages']}
                if fault=='missing-complete':q['stages'].remove(by['final'])
                elif fault=='missing-review':by['final']['inputs'].pop()
                elif fault=='foreign-review':by['review24']['run']=['{py}','other.py']
                elif fault=='draft-review':by['review24']['diagnostic']=True
                elif fault=='mixed-output':by['decode24']['inputs'][-1]='mix48'
                elif fault=='same-rate':by['review48']['makes']=[R.declaration(R.REVIEW,'review48',24)]
                elif fault=='wrong-common':
                    a=copy.deepcopy(by['audio']);a['id']='other-audio';a['makes'][0]=dict(a['makes'][0],id='other-audio');q['stages'].append(a)
                    for mode in ('mux','mix','decode'):
                        z=by[mode+'60'];z['inputs']=[('other-audio' if x=='audio' else x) for x in z['inputs']];z['needs']=list(z['inputs'])
                with self.subTest(f=fault):self.assertRaises((ValueError,KeyError),PUB.declaration_scope,q);self.assertIn('COMPLETE',RUN.release_target(q,('local-film','local.mov'),PL.POLICY)['detail'])
    def test_manifest_generic_low_level_refusal_before_bytes(self):
        from contextlib import nullcontext
        for k in PUB.LOCAL_SOURCE|{R.COMPLETE,M.DECODED}:
            m=NS(d={'artifacts':{'film':dict(kind='film',draft=False),'scope':dict(kind=k,draft=False)}},_tx=nullcontext)
            with patch.object(m,'file',create=True,side_effect=AssertionError('media read forbidden')) as read:
                self.assertRaises(Blocked,promote,m,'film',PL.POLICY,'not-created.mov')
                self.assertIn('generic promotion forbidden',RUN.release_registered(m,'film',PL.POLICY,'not-created.mov')['detail']);read.assert_not_called()
        p=dict(stages=[dict(id='legacy',makes=[dict(id='film',kind='film',path='legacy.mov')])])
        self.assertIsNone(RUN.release_target(p,('film','legacy.mov'),PL.POLICY));self.assertIsNone(PUB.manifest_decision(NS(d={'artifacts':{'film':dict(kind='film')}}),'film'))
    def test_current_scope_no_private_authority(self):
        from studio import media_authority as MA
        with patch.object(MA,'active',side_effect=MA.Refused('private scope required')),patch.object(PUB,'declaration_scope',side_effect=AssertionError('must not read current scope')) as read:
            self.assertRaises(MA.Refused,PUB.current_scope,None,None,None,None);read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
