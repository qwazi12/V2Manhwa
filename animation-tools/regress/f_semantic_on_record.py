"""Pure metadata semantic scope tests, no film/video or provider invocation."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import semantic_on_record as G
from f6_motion import fixture
from manifest import Manifest
import gateset as GS
def case(k,rate=24):
    p,_,s=fixture(k); M=dict(format='motion-3',hz=s['hz'],samples_n=s['samples_n'],skeletons={x['id']:{} for x in s['people']},things={x['id']:{} for x in s['things']},samples=[])
    shots=dict(format='shots-1',shots=[dict(id=x['id'],i=x['i']) for x in s['shots']])
    step=240//rate; frames=[]
    for q in shots['shots']:
        frames.extend(dict(n=i//step,i=i,shot=q['id']) for i in range(*q['i'],step))
    req=dict(format='render-1',rates={str(rate):dict(fps=[rate,1],frames_n=len(frames),frames=frames)})
    return p,shots,req,M,rate
class Tests(unittest.TestCase):
    def test_scope_two_unrelated_stories(self):
        for k in (0,1):
            for r in (24,48,60):
                E=G.scope(*case(k,r));self.assertTrue(E);self.assertEqual(len(set(x['id'] for x in E)),len(E));self.assertTrue(all(x['rate']==r for x in E));self.assertTrue(any(x['kind']=='actor-continuity' for x in E))
    def test_exact_persistent_state_and_reaction_intervals_all_rates(self):
        from plan import continuity_obligations as CO
        for k in (0,1):
            for r in (24,48,60):
                p,s,q,m,rate=case(k,r);E=G.scope(p,s,q,m,rate);L=CO.derive(p)
                for kind,roster in [('actor-state-interval',L['actors']),('prop-state-interval',L['props'])]:
                    for who,rows in roster.items():
                        got=[x for x in E if x['kind']==kind and x['entity']==who]
                        self.assertEqual([x['source_scope'] for x in got],rows)
                        native=[i for x in got for i in range(*x['native'])]
                        self.assertEqual(native,list(range(m['samples_n']-1)))
                        for x in got:
                            self.assertEqual(x['source_scope_sha256'],G.sha(x['source_scope']))
                            self.assertTrue(all(x['native'][0]<=i<x['native'][1] for i in range(x['frames'][0]*(240//r),x['frames'][1]*(240//r),240//r)))
                for x in [x for x in E if x['kind']=='source-reaction']:
                    self.assertIn(x['source_scope'],L['reactions']);self.assertIn('no invented response',x['why'])
                self.assertTrue(any(x['kind']=='actor-state-interval' for x in E))
                e=next(x for x in E if x['kind']=='actor-state-interval');bad=copy.deepcopy(e);bad['source_scope']['present']=not bad['source_scope']['present']
                with self.assertRaises(ValueError):G.observation_scope(E,[dict(id=e['id'],scope_sha256=G.sha(bad),verdict='PASS',observed='stale source interval',defects=[])])
    def test_missing_actor(self):
        p,s,r,m,f=case(0);m['skeletons']={}
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
    def test_missing_prop(self):
        p,s,r,m,f=case(1);m['things']={}
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
    def test_wrong_rate_or_duplicate_observation(self):
        p,s,r,m,f=case(0);r['rates']['24']['frames'][0]['n']=True
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
        E=G.scope(*case(0));e=E[0];row=dict(id=e['id'],scope_sha256=G.sha(e),verdict='PASS',observed='mock observed only',defects=[])
        with self.assertRaises(ValueError):G.observation_scope(E,[row,row])
        row['scope_sha256']='f'*64
        with self.assertRaises(ValueError):G.observation_scope(E,[row])
    def test_partial_observation_never_complete(self):
        E=G.scope(*case(0));e=E[0];row=dict(id=e['id'],scope_sha256=G.sha(e),verdict='PASS',observed='mock observed only',defects=[])
        missing,seen=G.observation_scope(E,[row]);self.assertEqual(len(missing),len(E)-1)
        row['defects']=['identity wrong']
        with self.assertRaises(ValueError):G.observation_scope(E,[row])
    def test_exact_decoded_technical_coverage(self):
        for k in (0,1):
            for rate in (24,48,60):
                _,_,_,m,_=case(k,rate)
                from grey3d.motion3_clock import MotionClock
                C=MotionClock(m['hz'],m['samples_n']);N=len(list(C.full_export(rate)))
                B=(int(C.duration*48000)+959)//960
                rows=[dict(rule=r,verdict='PASS',unit=u,unit_id=str(rate),units=[[0,n-1]],missing_units=[],
                           evidence=dict(kind='measured',checker='film/final_on_record.py'))
                      for r,u,n in [('FIN-01','frames',N),('FIN-02','frames',N),('FIN-03','frames',N),('FIN-04','audio blocks',B)]]
                self.assertTrue(G.technical_complete(rows,m,rate))
                for idx in range(4):
                    for change in ('short','hole','missing','extra','proxy','wrong-rate','wrong-unit','duplicate','absent'):
                        rr=copy.deepcopy(rows);q=rr[idx]
                        if change=='short':q['units'][0][1]-=1
                        elif change=='hole':q['units']=[[0,0],[2,q['units'][0][1]]]
                        elif change=='missing':q['missing_units']=[[1,1]]
                        elif change=='extra':q['units'][0][1]+=1
                        elif change=='proxy':q['evidence']['kind']='proxy'
                        elif change=='wrong-rate':q['unit_id']='23'
                        elif change=='wrong-unit':q['unit']='file'
                        elif change=='duplicate':rr.append(copy.deepcopy(q))
                        elif change=='absent':rr.pop(idx)
                        self.assertFalse(G.technical_complete(rr,m,rate),(idx,change,rate))
    def test_actual_mocked_decoder_row_contract(self):
        # Real final decoder checker with every media I/O seam mocked:
        # verifies the semantic checker accepts its exact output shape.
        import runpy
        T=runpy.run_path(str(R/'regress'/'final_on_record.py'))['Tests']
        for rate in (24,48,60):
            t=T();t.fixture(rate);rows=t.judge(registered=True)
            self.assertTrue(G.technical_complete(rows,t.motion,rate),rows)
            from studio.findings import shaped
            rows=shaped(rows,dict(artifact='film',version='v',fingerprint='f',sha256='s'),
                        'film/final_on_record.py','final-decoded-2')
            self.assertTrue(G.technical_complete(rows,t.motion,rate),rows)
    def test_missing_technical_witness(self):
        p,s,r,m,f=case(0)
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder);man=Manifest(d/'manifest.json',project='data-only semantic fixture')
            for i,k,o in (('plan','plan-2',p),('shots','shot-plan',s),('render','renderrequest',r),('motion','motion',m)):
                q=d/(i+'.json');q.write_text(json.dumps(o));man.register(i,k,q.name,draft=True)
            q=d/'candidate.txt';q.write_text('synthetic metadata ONLY; no video file')
            man.register('candidate','film',q.name,parents=['plan','shots','render','motion'],draft=True)
            ctx=GS.Ctx(d,{'stages':[{'makes':[{'id':'candidate','fps':24}]}]},q,m=man,id='candidate')
            for f in (G.sequence,G.shot):
                F=f(ctx);self.assertTrue(F);self.assertTrue(all(x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='declared' for x in F),F)
if __name__=='__main__':unittest.main(verbosity=2)
