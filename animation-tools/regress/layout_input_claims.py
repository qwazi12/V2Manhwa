"""Exact generated claims consumed by the existing real metric candidate.
Disposable independently signed source metadata; no actual calibrated
geometry, source approval outside fixture, media, provider or spend.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import regress.department_resolver as RR
from regress.department_work_roster import pair
from regress.layout_requirements import fixture
from studio import run as RUN,department_graph as DG,production_contract as CONTRACT,reader_commit_reveal as RC,reader_work_orders as RO,reader_attestation as RA,source_normalization as SN,plan_compilation as AP
from plan import readings as RD,planner as PP
from motion import layout_input_claims as IC,layout_approved as A,layout_requirements_record as MR,worker as W
from finish import production_cels as PC
from gateset import Ctx

class Tests(unittest.TestCase):
    def setup_case(self,prop=False):
        f=RR.Tests();self.addCleanup(f.doCleanups);f.setup();m=f.m;text,S,_,files,_=pair(prop)
        sr=f.source('source',text.encode());f.raw_stage('source',[sr])
        ro=f.source('reader-roster',dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')]));f.raw_stage('reader-roster',[ro]);f.grant()
        S=SN.derive_source(SN._rows(m,[sr]),sr);n=f.artifact('story-source','story-source',S,[sr],'normalize-source','studio/source_normalization.py','intake')
        order=RO.derive(f.ctx(n),m,SN._rows(m,[sr,n,ro]),diagnostic=False);o=f.artifact(RO.KIND,RO.KIND,order,[sr,n,ro],RO.KIND,'studio/source_normalization.py','intake')
        raws={};commits=[]
        for raw,j in zip(files,order['jobs']):
            r=W.exact_json(raw,'exact independent synthetic source response');r['reader']=j['reader'];r['kind']=j['kind'];r['made_at']=RC.now();raw=W.canon(r)
            raws[j['id']]=raw;commits.append(RC.sign_for_test_or_explicit_reader(RC.signing_commitment(f.ctx(o),m,o,j['id'],W.sha(raw)),f.people[j['reader']],'commitment'))
        ci=[f.source('commit-'+str(i),v) for i,v in enumerate(commits)];f.raw_stage('reader-commitment-documents',ci);f.grant()
        d=RC.commitment_set(f.ctx(o),m,o,ci,accepted_at=RC.now(),checked_at=RC.now(),ledger=dict(m.ledger()));pi=f.artifact(RC.COMMIT_SET,RC.COMMIT_SET,d,[o,*ci],RC.COMMIT_SET,'studio/reader_commit_reveal.py','intake');f.witness(pi);m.keep_events()
        reveals=[RC.sign_for_test_or_explicit_reader(RC.signing_reveal(f.ctx(pi),m,pi,j['id']),f.people[j['reader']],'reveal') for j in order['jobs']]
        ri=[f.source('reveal-'+str(i),v) for i,v in enumerate(reveals)];f.raw_stage('reader-reveal-documents',ri)
        ai=[f.source('response-'+str(i),raws[j['id']]) for i,j in enumerate(order['jobs'])]
        f.raw_stage('reader-first',[ai[0]]);f.raw_stage('reader-second',[ai[1]]);f.grant()
        d,reg,C=RC.revealed_pair(f.ctx(pi),m,pi,ri,ai,accepted_at=RC.now(),checked_at=RC.now(),ledger=dict(m.ledger()));rv=f.artifact(RC.REVEAL_SET,RC.REVEAL_SET,d,[pi,*ri,*ai],RC.REVEAL_SET,'studio/reader_commit_reveal.py','intake');f.witness(rv);m.keep_events()
        rg=f.artifact(RC.REGISTER_KIND,RC.REGISTER_KIND,reg,[rv],RC.REGISTER_KIND,'studio/reader_commit_reveal.py','intake');cp=f.artifact(RC.COMPARISON_KIND,RC.COMPARISON_KIND,C,[rv],RC.COMPARISON_KIND,'studio/reader_commit_reveal.py','intake')
        P=PP.make(S,reading=C['reading'],delivery_rates=(24,48,60));review=RD.review(P,f.people['reader'],'disposable independently reviewed geometry input source');rr=f.source('review',review);f.raw_stage('reader-review',[rr]);f.grant()
        binding=RC.binding(f.ctx(o),m,o,rv,rg,cp,ai);att=RA.create(m,sr,rg,ai,rr,[f.people['reader-a'],f.people['reader-b']],f.people['reader'],work_order=o,protocol=binding,ctx=f.ctx(o));at=f.source('attest',att);f.raw_stage('reader-attestations',[at]);f.grant()
        ids=[sr,n,o,*ai,rr,at,rv,rg,cp];_,r=SN._reading_proof(f.ctx(n),m,SN._rows(m,ids),diagnostic=False);r=f.artifact('story-reading','story-reading',r,ids,'normalize-reading','studio/source_normalization.py','planning')
        P=AP.derive(f.ctx(r),m,SN._rows(m,[*ids,r]),diagnostic=False);p=f.artifact('plan','plan-2',P,[*ids,r],'compile-plan','studio/source_normalization.py','planning')
        K,B,Pr,ss=fixture(P,f.home);geo=[]
        for k,v in [('kit',K),('bindings',B),('props',Pr)]:
            i=f.source(k,v);f.raw_stage(k,[i]);geo.append(i)
        # Explicit documented role/path field keys, independently supplied as
        # separate inert fixture source documents. No exact value inferred.
        cals={};unit=S['units'][0]
        for role,doc in [('kit',K),('bindings',B),('props',Pr)]:
            values={role+path:v for path,v in A.leaves(doc)}
            cal=dict(format=A.CAL,origin='independent disposable geometry calibration fixture '+role,basis='rh-yup-m',units=W.UNITS,source_unit=unit['id'],quote=unit['text'],span=[0,len(unit['text'])],method='surveyed-metric',values=values)
            i=f.source('cal-'+role,cal);f.raw_stage('cal-'+role,[i]);cals[i]=cal
        rigs=[]
        for k,b in ss.items():
            # Existing Numeric layout candidate expects registered skeleton
            # bytes; keep it a draft, not an actual approved character asset.
            i='rig-'+k;x=f.out/(i+'.json');x.write_bytes(b);m.register(i,'skeleton',x.name,draft=True)
            f.p['stages'].append(dict(id=i,department='character-design',needs=[],run=['{py}','fixture-numeric-rig.py'],diagnostic=True,makes=[dict(id=i,kind='skeleton',path=x.name)]));f.owner[i]=i;rigs.append(i)
        f.grant()
        for i in (n,o,pi,rv,rg,cp,r,p):f.witness(i)
        return f,S,P,K,B,Pr,cals,[p,n,*geo,*cals],rigs
    def run_claim(self,f,ids):
        m=f.m;made=IC.declaration('auto-claims')
        q=dict(id='auto-claims',mode=IC.MODE,needs=[f.owner[j] for j in ids],inputs=ids,params={'output_id':'auto-claims'});f.p=DG.extend(f.p,[q],f.home)['project'];st=f.p['stages'][-1];self.assertEqual(RUN.coordinator_mode(st),IC.MODE);self.assertFalse(RUN.media_stage(st))
        folder=f.out/'.staging'/('fixture-'+str(os.getpid()))/'claim-1';folder.mkdir(parents=True)
        RUN.coordinator_call(IC.MODE,m,f.p,ids,[],folder,declared=made)
        out=f.out/made['path'];out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes((folder/made['path']).read_bytes());m.register(made['id'],made['kind'],made['path'],parents=ids,draft=False);f.owner[made['id']]='auto-claims'
        c=f.ctx(made['id']);self.assertEqual(IC.gate(c)[0]['verdict'],'PASS',IC.gate(c));return c
    def test_actual_two_source_geometry_inputs(self):
        for prop in (False,True):
            f,S,P,K,B,Pr,cal,ids,rigs=self.setup_case(prop);m=f.m;c=self.run_claim(f,ids)
            d=W.exact_json(c.file.read_bytes(),'actual claim input')
            self.assertEqual(d,IC.compile(S,K,B,Pr,cal));self.assertEqual(len(d['fields']),sum(len(list(A.leaves(v))) for v in (K,B,Pr)))
            # Exercise actual metric work order and downstream numerical
            # optimizer consuming the generated claim artifact (draft only).
            req=MR.declaration(MR.REQUEST,'metric-source-request')
            f.p['stages'].append(dict(id=req['id'],department='layout',needs=['plan','story-source'],inputs=ids[:2],run=['{py}',MR.WORKER,MR.REQUEST],makes=[req],diagnostic=True))
            out=f.out/'.staging'/('fixture-'+str(os.getpid()))/'request-1';out.mkdir(parents=True)
            MR.stage_metadata(m,ROOT,f.p,ids[:2],[],out,req,mode=MR.REQUEST,diagnostic=True,code_only=False);dst=f.out/req['path'];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((out/req['path']).read_bytes());m.register(req['id'],req['kind'],req['path'],parents=ids[:2],draft=True);f.owner[req['id']]=req['id']
            sel=[req['id'],*ids,c.id,*rigs];live,ctx,rec=MR.TREE.selected_tree(m,ROOT,f.p,sel,[])
            q=MR.candidate(live,ctx,rec,sel,[],True)
            self.assertFalse(q['production_eligible']);self.assertTrue(q['documentary_claim_scope_sha256'])
            by={m.d['artifacts'][i]['sha256']:m.file(i).read_bytes() for i in rigs};ss={k:by[h] for k,h in B['rig_sha256'].items()}
            pb=m.file(ids[0]).read_bytes();kb=m.file(ids[2]).read_bytes()
            constraints,layout,_=A.LA.compile(pb,kb,pins={'plan':W.sha(pb),'kit':W.sha(kb)},skeletons=ss,rig_bindings=A.LR.bindings(W.canon(B),ss),prop_assets=Pr['props'])
            self.assertEqual(q['numerical']['constraints_sha256'],A.sha(constraints));self.assertEqual(q['numerical']['layout_sha256'],A.sha(layout))
            self.assertEqual(set(layout['layout']['people']),{x['id'] for x in P['characters']})
    def test_missing_duplicate_foreign_and_wrong_value_hold(self):
        _,S,_,_,_=pair(True)
        with tempfile.TemporaryDirectory() as td:
            _,_,R,*_=pair(True);P=AP.compile_semantics(S,R,{'fps':[24,48,60]});K,B,Pr,_=fixture(P,Path(td));u=S['units'][0];values={role+p:v for role,x in [('kit',K),('bindings',B),('props',Pr)] for p,v in A.leaves(x)}
            cal=dict(format=A.CAL,origin='synthetic independent calibration fixture',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values);key=next(iter(values))
            bad=copy.deepcopy(cal);bad['values'].pop(key)
            with self.assertRaises(PC.Hold):IC.compile(S,K,B,Pr,{'c':bad})
            bad=copy.deepcopy(cal);bad['values']['foreign/path']=values[key]
            with self.assertRaises(ValueError):IC.compile(S,K,B,Pr,{'c':bad})
            with self.assertRaises(ValueError):IC.compile(S,K,B,Pr,{'c':cal,'dupe':cal})
            bad=copy.deepcopy(cal);bad['values'][key]='not actual value'
            with self.assertRaises(ValueError):IC.compile(S,K,B,Pr,{'c':bad})
            bad=copy.deepcopy(cal);bad['quote']='foreign'
            with self.assertRaises(ValueError):IC.compile(S,K,B,Pr,{'c':bad})
            bad=copy.deepcopy(cal);bad['method']='source-bound-design-intent'
            with self.assertRaises(ValueError):IC.compile(S,K,B,Pr,{'c':bad})
    def test_consumer_exact_registered_scope(self):
        f,S,P,K,B,Pr,cal,ids,rigs=self.setup_case(True);c=self.run_claim(f,ids);m=f.m
        live,ctx,rec=MR.TREE.selected_tree(m,ROOT,f.p,[c.id,*ids],[])
        IC.verify_consumer(live,ctx,rec,c.id,set(ids))
        with self.assertRaises(ValueError):IC.verify_consumer(live,ctx,rec,c.id,set(ids[:-1]))
        bad=W.exact_json(c.file.read_bytes(),'actual claim');bad['fields'].pop();c.file.write_bytes(W.canon(bad)+b'\n')
        self.assertEqual(IC.gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
