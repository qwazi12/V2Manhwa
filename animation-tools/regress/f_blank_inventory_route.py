"""Pure metadata fixture controls of ordinary replay-only frontier and launch.

No production art, provider, decoder, media output, or live owner credentials.
"""
import copy,datetime,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run as RUN,gateset as GS,lineage,policy as PL
from manifest import Manifest
from studio import production_launch as L,production_contract as G,blank_cel_contract as B,media_authority as MA,signer as SG
from regress import keys

class Tests(unittest.TestCase):
    def setup_graph(self):
        from regress import production_contract as GF
        f=GF.Tests();f.setUp();self.addCleanup(f.tearDown);p=copy.deepcopy(f.project);s=copy.deepcopy(f.scope)
        removed={i for k in B.PAINT_ONLY for i in s['bindings'].pop(k,[])}
        outs={o['id'] for st in p['stages'] if st['id'] in removed for o in st.get('makes',[])}
        p['stages']=[st for st in p['stages'] if st['id'] not in removed]
        for st in p['stages']:
            if 'needs' in st:st['needs']=[i for i in st['needs'] if i not in removed]
            for k in ('inputs','guard_inputs'):
                if k in st:st[k]=[i for i in st[k] if i not in outs]
        p['render_mode']='bloodshot';s['render_mode']='bloodshot';raw=G.canon(p);s['project_sha256']=G.sha(raw);sr=G.canon(s)
        by={r['id']:r for r in p['stages']};allids=set()
        def visit(i):
            if i in allids:return
            allids.add(i)
            for d in by[i].get('needs',[]):visit(d)
        visit(s['bindings']['cel-sequence'][0])
        grant={'stages':[dict(id=i) for i in allids if 'run' in by[i] and RUN.coordinator_mode(by[i]) in RUN.MEDIA_MODES]}
        return f,p,s,raw,sr,grant,allids
    def test_closed_frontier_exact_scope_and_downstream_signed_excluded(self):
        f,p,s,raw,sr,grant,ids=self.setup_graph()
        def check(g=grant):return B.frontier(raw,sr,G.sha(sr),p,R,f.base,PL.POLICY,GS.ROUTES,g)
        self.assertEqual(check(),ids)
        with self.assertRaisesRegex(ValueError,'exact signed media stage roster'):check({'stages':grant['stages']+[dict(id=s['bindings']['render-candidate'][0])]})
        with self.assertRaisesRegex(ValueError,'exact signed media stage roster'):check({'stages':grant['stages'][1:]})
    def test_actual_ordinary_runner_replay_no_new_workers_or_source_mutation(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();root=h/'work';root.mkdir();out=root/'out';src=root/'seed.json';src.write_text('{}');script=root/'worker.py'
        script.write_text("from pathlib import Path\nimport sys\np=Path(sys.argv[1]);(p/'result.json').write_text('{}')\n")
        project=root/'project.json';stage=dict(id='first',department='drawing',needs=['source'],run=['{py}',str(script),'{stage}'],makes=[dict(id='proof',kind='replay-fixture',path='result.json')],retries=0)
        p=dict(name='inert blank replay test',fps=[24],source={'origin':'synthetic fixture'},stages=[dict(id='source',files=[str(src)],kind='data'),stage])
        project.write_bytes(G.canon(p));trust,people=keys.make(h/'keys',{'owner':'owner'})
        with patch.object(SG,'TRUST',trust),patch.object(SG,'PINNED',trust),patch.dict(PL.POLICY['gates'],{'replay-fixture':{'fixture-coverage':'fixture-1'}}),patch.dict(GS.ROUTES,{'replay-fixture':{'fixture-coverage':(GS.g_coverage,['studio/gateset.py'])}}):
            initial,_=RUN.run(project,out,quiet=True)
            self.assertIn(initial['stages'][-1]['state'],('CURRENT','RAN'),initial)
            m=Manifest(out/'manifest.json',project=p['name'],trust=trust);m.source('synthetic fixture',True,people['owner']);self.assertTrue(m.source_ok())
            # Add unrelated downstream stage with tripwire; no execution or
            # source registration is permitted for that stage in replay.
            badscript=root/'never.py';badscript.write_text("raise RuntimeError('downstream ran')")
            p['stages'].append(dict(id='downstream',department='drawing',needs=['first'],run=['{py}',str(badscript),'{stage}'],makes=[dict(id='never',kind='data',path='never.json')],retries=0))
            project.write_bytes(G.canon(p))
            original=copy.deepcopy(m.d['artifacts']);event=m.d['source']['event'];self.assertTrue(lineage.proven(m,'proof',stage));a=original['proof'];GS.reset_witness(m);self.assertIsNone(GS.witness_rows(m,'proof',a['version'],a['fp'],'fixture-coverage','fixture-1'))
            with patch.object(RUN,'coordinator_call',side_effect=AssertionError('producer invoked')),patch.object(GS,'run_gates',wraps=GS.run_gates) as gates:
                rep,code=RUN._run(project,out,True,blank_frontier=frozenset({'source','first'}))
                self.assertTrue(rep['frontier_complete'],rep);self.assertEqual(code,3);self.assertFalse(rep['producer_invoked'])
                self.assertEqual([z['stage'] for z in rep['stages']],['source','first']);self.assertTrue(any(x.args[1]=='proof' for x in gates.call_args_list))
            m=Manifest(out/'manifest.json',project=p['name'],trust=trust);self.assertEqual(original,m.d['artifacts']);self.assertEqual(event,m.d['source']['event']);self.assertTrue(GS.witness_rows(m,'proof',a['version'],a['fp'],'fixture-coverage','fixture-1'))
            # A stale published data output is never rebuilt by this route.
            f=m.file('proof');f.chmod(0o644);f.write_text('{"mutation":true}')
            rep,_=RUN._run(project,out,True,blank_frontier=frozenset({'source','first'}));self.assertFalse(rep.get('frontier_complete',False));self.assertIn('stale/missing output',rep['stages'][-1]['why'][0]);f.write_text('{}');f.chmod(0o444)
            # Changed source cannot be silently re-registered; no producer.
            src.write_text('{"changed":true}')
            rep,_=RUN._run(project,out,True,blank_frontier=frozenset({'source','first'}));self.assertFalse(rep.get('frontier_complete',False));self.assertIn('unchanged registered signed source',rep['release']['problems'][0]['detail'])
            self.assertEqual(original,Manifest(out/'manifest.json',project=p['name'],trust=trust).d['artifacts'])
    def test_no_mutable_authority_or_release_flag(self):
        for kw in ({},{'approved_media':True},{'approved_media':True,'release':('film','x')}):
            with patch.object(RUN,'_run',side_effect=AssertionError('unapproved replay')) as x:
                rep,_=RUN.run('/nonexistent',_blank_inventory_scope=(b'{}','0'*64),**kw);self.assertTrue(rep['release']['blocked']);x.assert_not_called()
    def test_launch_never_trusts_prior_saved_report_or_invalid_runner_result(self):
        f,p,s,raw,sr,grant,ids=self.setup_graph()
        h=f.base;pfile=h/'p.json';pfile.write_bytes(raw);sfile=h/'scope.json';sfile.write_bytes(sr);afile=h/'auth.json';afile.write_bytes(b'{}');out=h/'out';out.mkdir();(out/'manifest.json').write_text('{}')
        args=(pfile,G.sha(raw),sfile,G.sha(sr),out,afile,G.sha(b'{}'))
        with patch.object(L.R,'load',return_value=(p,h,out)),patch.object(L,'Manifest') as M,patch.object(MA,'verify',side_effect=MA.Refused('missing current signed permit')),patch.object(L.R,'run',side_effect=AssertionError('ran without permission')):
            with self.assertRaisesRegex(ValueError,'missing current signed permit'):L.blank_inventory(*args)
        with patch.object(L.R,'load',return_value=(p,h,out)),patch.object(L,'Manifest') as M,patch.object(MA,'verify',return_value=grant),patch.object(L.R,'run',return_value=({'stages':[],'frontier_complete':False},3)) as rr:
            M.return_value.source_scope.return_value={'root':'fixture'};M.return_value.d={'source':{'event':'fixture'}}
            with self.assertRaisesRegex(ValueError,'did not replay'):L.blank_inventory(*args)
            self.assertEqual(rr.call_args.kwargs['_blank_inventory_scope'],(sr,G.sha(sr)))
    def test_real_disposable_signature_and_same_process_scoped_second_phase(self):
        f,p,s,raw,sr,grant,ids=self.setup_graph();h=f.base
        pf=h/'p.json';pf.write_bytes(raw);sf=h/'scope.json';sf.write_bytes(sr);af=h/'auth.json';out=h/'out';out.mkdir()
        trust,people=keys.make(h/'fixture-keys',{'owner':'owner'});m=Manifest(out/'manifest.json',project=p['name'],trust=trust);q=out/'source.json';q.write_text('{}');m.register('inert','data','source.json');m.source('synthetic scope',True,people['owner'])
        now=datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0);i=now.strftime('%Y-%m-%dT%H:%M:%SZ');e=(now+datetime.timedelta(minutes=10)).strftime('%Y-%m-%dT%H:%M:%SZ')
        want=[x['id'] for x in grant['stages']];payload=MA.payload(m,p,raw,want,None,i,e,RUN.coordinator_mode,RUN.MEDIA_MODES);person=people['owner'];doc=dict(payload=payload,by=person.principal,key_id=person.id,event='blank-fixture-grant',time=i);doc['sig']=person.sign(SG.canon(MA.facts(payload,doc)));af.write_bytes(G.canon(doc))
        args=(pf,G.sha(raw),sf,G.sha(sr),out,af,G.sha(af.read_bytes()))
        seq=next(x for x in p['stages'] if x['id']==s['bindings']['cel-sequence'][0]);actual=G.examine;calls=[]
        def inspect(*a,**kwargs):
            current=kwargs.get('current_manifest')
            if current is None:return actual(*a,**kwargs)
            # Mock only the independent media-dependent proof, but check
            # actual current signed stage scope is active at this moment.
            MA.require(current,p,seq['run'][2],seq['makes'][0]);calls.append('live owner permit')
            return {'shape_complete':True,'contract':{'inert':True},'contract_sha256':'1'*64,'current_blank_cel_scope':{'fixture':'no pixel evidence'},'holds':['real media proof pending']}
        rep=dict(frontier_complete=True,producer_invoked=False,blank_inventory_replay=True,released=None,release={'blocked':True},stages=[{'stage':x,'state':'CURRENT'} for x in ids])
        with patch.object(SG,'PINNED',trust),patch.object(L.R,'load',return_value=(p,h,out)),patch.object(L.R,'run',return_value=(rep,3)),patch.object(G,'examine',side_effect=inspect):
            r=L.blank_inventory(*args);self.assertEqual(calls,['live owner permit']);self.assertFalse(r['release_authorized']);self.assertFalse(r['production_ready'])
        # A literal prior report does not bypass the now-altered exact grant.
        doc['payload']['source_event']='foreign-event';af.write_bytes(G.canon(doc));args=(*args[:-1],G.sha(af.read_bytes()))
        with patch.object(SG,'PINNED',trust),patch.object(L.R,'load',return_value=(p,h,out)),patch.object(L.R,'run',side_effect=AssertionError('forged permit')):
            with self.assertRaises(ValueError):L.blank_inventory(*args)
if __name__=='__main__':unittest.main(verbosity=2)
