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
    def test_scoped_department_shots_two_current_numeric_inputs(self):
        from studio import department_graph as D,role_output as RO
        from unittest.mock import patch
        import run as RUN
        from motion import grounded_turn_force_authority as GTRF
        with tempfile.TemporaryDirectory(prefix='scoped-shots-') as d:
            h=Path(d).resolve();m=Manifest(h/'manifest.json',project='scoped-shots');project=dict(name=m.project,fps=[24,48,60],stages=[])
            requests=[]
            for n in (0,1):
                E={};ids=[]
                for (role,(k,_)),v in zip(S.ROLES.items(),self.docs(n)):
                    i=f'{role}-{n}';ids.append(i);f=h/(i+'.json');f.write_bytes(S.canon(v));m.register(i,k,f.name)
                    a=m.d['artifacts'][i];E[i]=dict(path=str(f),kind=k,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draws=a.get('draws'),draft=False,parents=a['parents'])
                    project['stages'].append(dict(id=i,department='planning',run=['{py}','fixture.py'],needs=[],makes=[dict(id=i,kind=k,path=i+'.json')]))
                q=dict(id=f'shot-stage-{n}',mode='shot-plan',needs=ids,inputs=ids,params=dict(output_id=f'shots-{n}',scoped=True));requests.append(q)
                sp=h/('snapshot-'+str(n)+'.json');sp.write_bytes(S.canon(E));out=h/('attempt-'+str(n));out.mkdir()
                # Actual existing CLI body and independent registered gate
                # on two unrelated numeric inputs, no media or fake source grant.
                with patch.object(sys,'argv',['shot_plan.py','--inputs',str(sp),'--output',str(out),'--output-id',q['params']['output_id']]):self.assertEqual(S.main(),0)
                path=RO.scoped(q['params']['output_id'],'shots.json');f=out/path;self.assertTrue(f.is_file());self.assertEqual([x for x in out.rglob('*') if x.is_file()],[f])
                i=q['params']['output_id'];m.register(i,'shot-plan',str(f.relative_to(h)),parents=ids)
                self.assertEqual(G.run_gates(m,i,P.POLICY,G.Ctx(R,{},f,m=m,id=i))['shots'],'PASS')
            p=D.extend(project,requests,h)['project'];a,b=p['stages'][-2:]
            for st in (a,b):
                self.assertIsNone(RUN.coordinator_mode(st));self.assertEqual(st['run'],['{py}','finish/shot_plan.py','--inputs','{inputs}','--output','{stage}','--output-id',st['makes'][0]['id']])
                self.assertEqual(st['makes'][0]['path'],RO.scoped(st['makes'][0]['id'],'shots.json'))
            self.assertNotEqual(a['makes'][0]['path'],b['makes'][0]['path'])
            for bad in (dict(requests[0],inputs=requests[0]['inputs'][:-1]),dict(requests[0],params={'output_id':'x','path':'arbitrary'}),dict(requests[0],inputs=[*requests[0]['inputs'][:-1],'intent-1'])):
                with self.assertRaises(ValueError):D.extend(project,[bad],h)
    def test_unrelated_turn_authority_guard_cannot_supply_native_shots(self):
        from motion import grounded_turn_force_authority as GTRF
        for k in (0,1):
            with tempfile.TemporaryDirectory(prefix='shot-authority-scope-') as d:
                h=Path(d);m=Manifest(h/'manifest.json',project='native-shots-scope-'+str(k))
                for (role,(kind,_)),v in zip(S.ROLES.items(),self.docs(k)):
                    p=h/(role+'.json');p.write_bytes(S.canon(v));m.register(role,kind,p.name)
                p=h/'shot.json';E={i:dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draws=a.get('draws'),draft=bool(a.get('draft')),parents=a['parents']) for i,a in m.d['artifacts'].items()}
                x,_=S.compile_entries(E,{k:k for k in S.ROLES});p.write_bytes(S.canon(x));m.register('shots','shot-plan',p.name,parents=list(S.ROLES))
                self.assertEqual(G.run_gates(m,'shots',P.POLICY,G.Ctx(R,{},p,m=m,id='shots'))['shots'],'PASS')
                f=h/'foreign.json';f.write_bytes(S.canon({'motion':{'id':'foreign'},'format':GTRF.KIND+'-3'}));m.register('foreign',GTRF.KIND,f.name,draft=True)
                m.register('shots','shot-plan',p.name,parents=list(S.ROLES),guard_parents=['foreign'])
                self.assertEqual(G.run_gates(m,'shots',P.POLICY,G.Ctx(R,{},p,m=m,id='shots'))['shots'],'FAIL')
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
        al=dict(format='narration-aligned-timing-1',hz=[240,1],samples_n=721,duration=[3,1],shots=[dict(id=q['id'],native_range=[0,720],source_ids=q['units'],word_range=[0,2])],words=[dict(i=0,text='A',shot_id=q['id'],time=[[0,1],[1,2]]),dict(i=1,text='guard',shot_id=q['id'],time=[[1,2],[1,1]])])
        # Pure adapter only. compile_entries never trusts this mock; it must
        # replay registered narration-set source bytes through align().
        x=S.derive(p,s,m,a,aligned=al);self.assertEqual(x['narration'],[dict(id='narration:01',i=[0,720],text='A guard')])
        al['shots'][0]['source_ids']=['foreign']
        with self.assertRaises(ValueError):S.derive(p,s,m,a,aligned=al)
    def test_spoken_cross_cut_rejected(self):
        C=S.MotionClock(240,481)
        aligned=dict(format='narration-aligned-timing-1',hz=[240,1],samples_n=481,duration=[2,1],
          shots=[dict(id='a',native_range=[0,240],word_range=[0,1],source_ids=['source-a']),dict(id='b',native_range=[240,480],word_range=[1,2],source_ids=['source-b'])],
          words=[dict(i=0,text='open',shot_id='a',time=[[1,4],[1,2]]),dict(i=1,text='close',shot_id='b',time=[[5,4],[3,2]])])
        shots=dict(format=S.FORMAT,version=S.VERSION,shots=[dict(id='a',i=[0,240]),dict(id='b',i=[240,480])],dialogue=[],narration_timing_sha256=S.W.sha(S.canon(aligned)))
        shots['narration']=S.aligned_slots(shots['shots'],aligned,C)
        sound=dict(slots=[dict(x,kind='narration') for x in shots['narration']])
        self.assertEqual(S.verify_sound_narration(shots,sound,aligned,C),shots['narration'])
        for f in ('narrow','merge','wrong-cut','foreign-word','duration','digest','crossing-word','wrong-slot-id'):
            h=copy.deepcopy(shots);p=copy.deepcopy(sound);al=copy.deepcopy(aligned)
            if f=='narrow':h['narration'][0]['i']=[60,240];p['slots'][0]['i']=[60,240]
            elif f=='merge':h['narration']=[dict(id='narration:a',text='open close',i=[0,480])];p['slots']=[dict(h['narration'][0],kind='narration')]
            elif f=='wrong-cut':h['shots'][0]['i'][1]=250;h['shots'][1]['i'][0]=250
            elif f=='foreign-word':al['words'][0]['shot_id']='b'
            elif f=='duration':al['duration']=[199,100]
            elif f=='digest':h['narration_timing_sha256']='a'*64
            elif f=='crossing-word':al['words'][0]['time'][1]=[5,4]
            else:h['narration'][0]['id']='narration:foreign';p['slots'][0]['id']='narration:foreign'
            if f in ('foreign-word','duration','crossing-word'):h['narration_timing_sha256']=S.W.sha(S.canon(al))
            with self.subTest(f=f),self.assertRaises(ValueError):S.verify_sound_narration(h,p,al,C)

if __name__=='__main__':unittest.main(verbosity=2)
