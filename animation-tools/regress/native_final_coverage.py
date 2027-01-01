"""Inert registered final file and exact mocked decoder witness only.
No codecs or media created. Real source fixtures and disposable source key.
"""
import sys,tempfile,unittest,copy,json
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'film'),str(R),str(R/'regress')]
import semantic_on_record
import keys,gateset as GS,policy as PL,registry as REG,obligations as O
from manifest import Manifest
from f6_motion import fixture,numeric_skeleton
from motion import solve as SOL
sys.path.insert(0,str(R/'studio'))
from studio import native_final_coverage as NFC,native_role_selection as NR,lineage as LN
import final_on_record as FIN,bodies,timeline
from film import visual_video as VV
from grey3d.motion3_clock import MotionClock

class Tests(unittest.TestCase):
    def setup(self,root,k):
        rate=24 if k==0 else 48;profile='bloodshot' if k==0 else 'optical'
        p,_,stage=fixture(k);rigs={n:numeric_skeleton(root,n) for n in ('tall','small')};M,Cam,errors=SOL.solve_bundle(stage,rigs);self.assertIsNotNone(M,errors);s=dict(format='shots-1',shots=[dict(id=x['id'],i=x['i']) for x in stage['shots']]);P=root/'project';P.mkdir();trust,people=keys.make(root/'keys',{'owner':'owner'});m=Manifest(P/'manifest.json','inert technical control',trust=trust)
        for i,kind,d in [('plan','plan-2',p),('shots','shot-plan',s),('motion','motion',M),('sound','sound-plan',{'format':'sound-plan-2','source':'inert test'})]:
            path=P/(i+'.json');path.write_text(json.dumps(d));m.register(i,kind,path.name)
        m.source('disposable exact source fixture',True,people['owner'])
        C=MotionClock.from_motion(M);N=len(C.full_export(rate));B=(int(C.duration*48000)+959)//960
        sources=['plan','shots','motion','sound'];project=dict(name=m.project,fps=[rate,60],render_mode=profile,stages=[]);records={}
        def register(i,kind,output,worker,parents):
            declaration=dict(id=i,kind=kind,path=output,fps=rate);st=dict(id=i,run=list(worker),inputs=parents,makes=[declaration]);project['stages'].append(st)
            path=P/'.store'/i/'g1'/output;path.parent.mkdir(parents=True);path.write_text('inert text only '+i)
            m.register(i,kind,str(path.relative_to(P)),parents=parents);a=m.d['artifacts'][i]
            return a
        def shape(i,gate,raw):
            a=m.d['artifacts'][i];r=GS.routed(a['kind'],gate);rv=PL.POLICY['gates'][a['kind']][gate]
            records[i,gate]=GS.shaped(raw,dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),r[1][0],rv,allowed_checkers=r[1])
        film=register('film','film',f'masters/{rate}/master.mov' if k==0 else f'optical-masters/{rate}/master.mov',NR.FILM_WORKER[profile],sources)
        a=('film',film['sha256'],film['version'],film['fp'])
        def f(rule,v,unit,units,**extra):
            return FIN.R.finding(rule,v,'inert mocked measured decoder metadata only',entity='film',unit=unit,units=units,artifact=a,checker=FIN.CHECKER,at=str(rate) if rule!='FIN-06' else '',**extra)
        closure=sorted(m._all_upstream('film'));d={j:dict(record=m.d['artifacts'][j],path=str(m.file(j))) for j in sorted(['film',*closure])}
        params={'guard_security_sha256':FIN.digest(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode())} if k==0 else {}
        F=[f(rule,'PASS','frames',range(N)) for rule in ('FIN-01','FIN-02','FIN-03')]+[f('FIN-04','PASS','audio blocks',range(B)),f('FIN-06','PASS','source policy',closure,**params),f('FIN-05','NEEDS REVIEW','frames',range(N),kind='proxy')]
        shape('film','final-decoded',F)
        # Actual exact integer timing numerics, mocked decoded bytes only.
        ticks=list(range(N));T=timeline.check_decoded_ticks(ticks,Fraction(1,rate),N,rate)
        ctx=GS.Ctx(P,project,m.file('film'),m=m,id='film');shape('film','timeline',[bodies.timed(ctx,dict(x,source_sha256=film['sha256']),rate,N,'the decoded file') for x in T])
        if k==0:
            v=register('video','video',f'visual-{rate}.mov',NR.VIDEO_WORKER,['plan','motion'])
            shape('video','delivered',[FIN.R.finding('VV-01','PASS','inert visual-only decoder control',entity='video',unit='frames',units=range(N),artifact=('video',v['sha256'],v['version'],v['fp']),checker=('film/visual_video.py',VV.RULES))])
        files=O.files_now(m);sel=dict(applicable=True,projection_rate=rate,source_roles={'plan':'plan','motion':'motion','sound':'sound'},rates={str(rate):dict(expected_frames=N,film=dict(id='film',current=True,witnessed=False),video=dict(id='video',current=True) if k==0 else None),'60':dict(expected_frames=len(C.full_export(60)),film=None,video=None)})
        return m,project,files,sel,records,N,B,rate
    def test_two_rate_exact_decoded_technical_and_holds(self):
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
                m,P,files,sel,records,N,B,rate=self.setup(Path(t),k)
                reg=REG.Registry();rules=set(NFC.FIN_RULES+NFC.TL_RULES+('VV-01',));base=dict(name=m.project,entities=[],obligations=[],problems=[],waivers=[],files={},seen={})
                def run():
                    found=[dict(f,gate=g,not_run='') for (i,g),rows in records.items() for f in rows]
                    with patch.object(GS,'witness_rows',side_effect=lambda m,i,v,fp,g,rv:records.get((i,g))):
                        p,a,c=NFC.current(m,P,m.root,dict(native_role_selection=sel,files=files),base,reg,PL.POLICY,found)
                        result=O.reconcile(p,found,reg,m.trust,m.ledger(),native_final=(a,c));result['native_final_nonobligations']=p['native_final_nonobligations'];return result,a
                out,a=run();self.assertEqual(len(a),8 if k==0 else 7);self.assertTrue(any(q['state']==O.MISSING and q['native_final_scope']['rate']==60 for q in out['obligations']))
                self.assertFalse(any(q['native_final_scope']['rate']==rate and q['rule']=='FIN-00' for q in out['obligations']));self.assertEqual(len(out['native_final_nonobligations']),1)
                self.assertEqual(next(q['required'] for q in out['obligations'] if q['rule']=='FIN-04' and q['native_final_scope']['rate']==rate),B)
                self.assertEqual(out['counts'][O.MET],sum(not reg.gaps.get(q['rule']) for q in out['obligations'] if q['native_final_scope']['rate']==rate and q['rule'] in rules))
                self.assertNotEqual(out['verdict'],'PASS') # FIN05 independent and 60 absent
                # Isolate coverage from actual missing test receipts: this
                # temporary map is not a test receipt or production witness.
                for rule in rules:reg.gaps[rule]=[]
                out,a=run();self.assertEqual(out['counts'][O.MET],len(a))
                prior=copy.deepcopy(records)
                faults=[('final-decoded','FIN-04',lambda f:f['units'][0].__setitem__(1,B)),('timeline','TL-04',lambda f:f['units'][0].__setitem__(1,N-1)),('final-decoded','FIN-06',lambda f:f['units'].pop()),('timeline','TL-07',lambda f:f.__setitem__('rate','60'))]
                for g,rule,plant in faults:
                    records.clear();records.update(copy.deepcopy(prior));plant(next(f for f in records['film',g] if f['rule']==rule));out,a=run()
                    self.assertFalse(any(x[0]==rule for x in a));self.assertNotEqual(out['verdict'],'PASS')
                records.clear();records.update(copy.deepcopy(prior));bad=copy.deepcopy(records['film','final-decoded'][0]);bad.update(rule='FIN-00',verdict='FAIL',key='planted failure');records['film','final-decoded'].append(bad)
                out,a=run();self.assertTrue(any(q['rule']=='FIN-00' and q['state']!=O.MET for q in out['obligations']));self.assertEqual(out['verdict'],'FAIL');self.assertEqual(out['native_final_nonobligations'],[])
                records.clear();records.update(copy.deepcopy(prior));sel['source_roles']['motion']='plan';out,a=run();self.assertFalse(a);self.assertNotEqual(out['verdict'],'PASS')
if __name__=='__main__':unittest.main(verbosity=2)
