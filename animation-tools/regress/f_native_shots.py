"""Code/data-only tests, no audio/image/video files created."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'finish'),str(R/'regress')]
import shot_plan as S
import policy as P,gateset as G
from manifest import Manifest
from f6_motion import fixture
class Tests(unittest.TestCase):
    def docs(self,k=0):
        p,_,s=fixture(k);m=dict(format='motion-3',hz=240,samples_n=s['samples_n'],samples=[dict(i=i) for i in range(s['samples_n'])],parents=dict(stage=S.W.sha(S.canon(s))))
        a=dict(format='audio-intent-1',narration='wordless',effects=True,reason='explicit wordless data-only control')
        return p,s,m,a
    def test_wordless_registered(self):
        with tempfile.TemporaryDirectory(prefix='native-shots-regression-') as d:
            h=Path(d);m=Manifest(h/'manifest.json',project='native-shots')
            def put(i,k,v,parents=()):
                p=h/(i+'.json');p.write_bytes(S.canon(v));m.register(i,k,p.name,parents);return p
            docs=self.docs()
            for (role,(kind,_)),v in zip(S.ROLES.items(),docs):put(role,kind,v)
            E={}
            for i,a in m.d['artifacts'].items():E[i]=dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draws=a.get('draws'),draft=bool(a.get('draft')),parents=a['parents'])
            x,al=S.compile_entries(E,{k:k for k in S.ROLES});self.assertIsNone(al);self.assertEqual(x['shots'],[dict(id='01',i=[0,720])]);self.assertFalse(x['narration'])
            p=put('shot-plan','shot-plan',x,list(S.ROLES));g=G.run_gates(m,'shot-plan',P.POLICY,G.Ctx(R,{},p,m=m,id='shot-plan'));self.assertEqual(g['shots'],'PASS')
            x['shots'][0]['i'][1]-=10;p=put('shot-plan','shot-plan',x,list(S.ROLES));g=G.run_gates(m,'shot-plan',P.POLICY,G.Ctx(R,{},p,m=m,id='shot-plan'));self.assertEqual(g['shots'],'FAIL')
    def test_faults(self):
        for k in ('seal','stage','native_clock','intent','spoken_missing','dialogue','motion_parent'):
            p,s,m,a=self.docs()
            if k=='seal':p['actions'][0]['verb']='wait'
            elif k=='stage':s['shots'][0]['i'][1]-=10;m['parents']['stage']=S.W.sha(S.canon(s))
            elif k=='native_clock':m['samples'][40]['i']=41
            elif k=='intent':a['effects']=False
            elif k=='spoken_missing':a['narration']='spoken'
            elif k=='dialogue':p['reader']['events'][0]['words']='Help';p['plan_sha256']=S.semantic_plan(p);s['source']['plan_sha256']=p['plan_sha256'];m['parents']['stage']=S.W.sha(S.canon(s))
            else:m['parents']['stage']='0'*64
            with self.subTest(k=k),self.assertRaises(ValueError):S.derive(p,s,m,a)
    def test_spoken_exact_metadata_adapter_no_voice_creation(self):
        p,s,m,a=self.docs();a['narration']='spoken';q=p['shots'][0]
        al=dict(format='narration-aligned-timing-1',hz=[240,1],samples_n=721,duration=[3,1],shots=[dict(id=q['id'],native_range=[0,720],source_ids=q['units'],word_range=[0,2])],words=[dict(i=0,text='A',shot_id=q['id']),dict(i=1,text='guard',shot_id=q['id'])])
        # Pure adapter only. compile_entries never trusts this mock; it must
        # replay registered narration-set source bytes through align().
        x=S.derive(p,s,m,a,aligned=al);self.assertEqual(x['narration'],[dict(id='narration:01',i=[0,720],text='A guard')])
        al['shots'][0]['source_ids']=['foreign']
        with self.assertRaises(ValueError):S.derive(p,s,m,a,aligned=al)
if __name__=='__main__':unittest.main(verbosity=2)
