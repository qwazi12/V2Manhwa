"""Provider-shaped synthetic responses only; no model command or live auth."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(R),str(R/'regress')]
from plan import reader_provider as P,reader_launch as L,readings as A
import f5_chapter_reader_bridge as F

B=dict(currency='USD',additional_spend_microusd=0,subscription_only=True,max_attempts_per_reader=1)

def reading(q,name,prefix):
    if 'chapter_context' in q:
        c=q['chapter_context'];rows=[dict(kind=r['kind'],id=r['id'],sha256=r['sha256'],status='context-only' if 'context-only' in r['allowed'] else 'credit-only' if 'credit-only' in r['allowed'] else 'unresolved') for r in c['response_contract']['required']]
        records=[dict(id=prefix+str(n),type='unresolved',unit=u['id'],quote=u['text'],reason='unsupported',why='synthetic fixture; no reader model invoked') for n,u in enumerate(q['units'])]
        extra=dict(request_sha256=q['request_sha256'],chapter_context_sha256=c['context_sha256'],chapter_coverage=rows)
    else:
        unit=q['units'][0];words=unit['text'].rstrip('.').split();verb={'sits':'sit','walks':'walk'}[words[-1]]
        records=[dict(id=prefix+'entity',type='entity',unit=unit['id'],quote=' '.join(words[:-1]),what='person',name=words[1].lower()),
                 dict(id=prefix+'event',type='event',unit=unit['id'],quote=words[-1],verb=verb,actor=prefix+'entity')]
        extra={}
    return dict(format='story-reading-1',reader=name,kind='model',recorded_as='fixture',made_at='1970-01-01T00:00:00Z',source_sha256=q['source_sha256'],records=records,**extra)

def envelope(provider,a):
    if provider=='claude-code':return L.canon(dict(type='result',subtype='success',is_error=False,structured_output=a))
    return b''.join(L.canon(r) for r in [dict(type='thread.started',thread_id='mock'),dict(type='turn.started'),
        dict(type='item.completed',item=dict(type='agent_message',id='mock',text=L.canon(a).decode())),
        dict(type='turn.completed',usage=dict(input_tokens=12,output_tokens=20))])

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve();self.addCleanup(self.temp.cleanup)
    def fixtures(self,q,mod=None):
        refs=[]
        for provider,name,prefix in [('claude-code','Claude mock','alpha'),('codex','Codex mock','beta')]:
            a=reading(q,name,prefix);raw=envelope(provider,a)
            if mod:raw=mod(provider,a,raw)
            p=self.root/(provider+'.json');p.write_bytes(raw)
            refs.append(dict(provider=provider,reader=name,path=str(p),sha256=L.sha(raw)))
        return refs
    def run_pair(self,q,job='job',mod=None,budget=B):
        raw=L.canon(q);s=q['text'].encode()
        return P.run_mock_pair(s,L.sha(s),raw,L.sha(raw),self.fixtures(q,mod),budget,self.root,job)
    def test_01_two_unrelated_typed_stories(self):
        for i,t in enumerate(('A cook sits.','A sailor walks.')):
            q=A.request(t);r,p=self.run_pair(q,'job'+str(i))
            self.assertEqual(r['launch_status'],'NEEDS REVIEW',r)
            self.assertTrue(r['production_blocking']);self.assertEqual(r['provider_charges'],'NOT_INVOKED')
            self.assertTrue(all(not x['actual_provider_invoked'] for x in r['providers']))
            reg=json.loads((p/'register.json').read_bytes());self.assertEqual([x['did'] for x in reg['entries']],['registered','registered','opened','opened'])
            self.assertEqual(r['request_sha256'],L.sha((p/'request.json').read_bytes()))
            self.assertEqual({x['request_sha256'] for x in r['attempts']},{r['request_sha256']})
    def test_02_whole_chapter_context_exact(self):
        f=F.Controls();f.setUp();self.addCleanup(f.tearDown)
        m,r,s,_,_=f.fixture();q=f.build(m,r,s)['request']
        receipt,p=self.run_pair(q)
        self.assertEqual(receipt['launch_status'],'BLOCKED',receipt)
        self.assertEqual((p/'request.json').read_bytes(),L.canon(q))
        self.assertEqual(receipt['chapter_context_sha256'],q['chapter_context']['context_sha256'])
        compare=json.loads((p/'comparison.json').read_bytes());self.assertTrue(compare['chapter_context_findings'])
    def test_03_cap_and_auth_handoff_no_partial_response_no_retry(self):
        for n,(provider,env,code) in enumerate([
            ('claude-code',L.canon(dict(type='result',subtype='error_rate_limit',is_error=True)),P.CAP),
            ('codex',L.canon(dict(type='turn.failed',error=dict(code='subscription_required'))),P.AUTH),
            ('codex',L.canon(dict(type='turn.failed',error=dict(code='billing_required'))),P.BUDGET),
            ('claude-code',L.canon(dict(type='result',subtype='success',is_error=False,total_cost_usd=.05)),P.BUDGET)]):
            q=A.request('A cook sits.');r,p=self.run_pair(q,'fault'+str(n),lambda k,a,b:env if k==provider else b)
            self.assertEqual(r['launch_status'],'BLOCKED')
            self.assertEqual({x.name for x in p.iterdir()},{'status.json','provider-receipt.json'})
            self.assertEqual(len(r['attempts']),2)
            self.assertIn(P.EXIT_REASON[code],[x.get('handoff') for x in r['attempts']])
    def test_04_refused_missing_structure_source_and_live_mock_claim(self):
        q=A.request('A cook sits.')
        mods=[
            lambda k,a,b:L.canon(dict(type='result',subtype='success',is_error=False,result='not structured')) if k=='claude-code' else b,
            lambda k,a,b:envelope(k,dict(a,source_sha256='0'*64)) if k=='codex' else b,
            lambda k,a,b:envelope(k,dict(a,recorded_as='live')) if k=='claude-code' else b,
            lambda k,a,b:L.canon(dict(type='result',subtype='error',is_error=True)) if k=='claude-code' else b,
            lambda k,a,b:b+L.canon(dict(type='turn.completed')) if k=='codex' else b]
        for n,mod in enumerate(mods):
            r,p=self.run_pair(q,'bad'+str(n),mod)
            self.assertEqual(r['launch_status'],'BLOCKED')
            self.assertEqual({x.name for x in p.iterdir()},{'status.json','provider-receipt.json'})
    def test_05_paid_scope_and_unsupported_provider_blocked(self):
        q=A.request('A cook sits.')
        with self.assertRaises(P.ProviderError):self.run_pair(q,budget=dict(B,additional_spend_microusd=1))
        with self.assertRaises(P.ProviderError):P.parse_provider('third-party',b'{}',q,'Reader')
        with self.assertRaises(P.Blocked):P.parse_provider('claude-code',b'{}',q,'Reader',mock=False)
        self.assertFalse((self.root/'job').exists())
    def test_06_stale_request_and_fixture_pin(self):
        q=A.request('A cook sits.');raw=L.canon(q);s=q['text'].encode();refs=self.fixtures(q)
        with self.assertRaises(P.ProviderError):P.run_mock_pair(s,L.sha(s),raw,'0'*64,refs,B,self.root,'stale')
        Path(refs[0]['path']).write_bytes(b'changed')
        with self.assertRaises(P.ProviderError):P.run_mock_pair(s,L.sha(s),raw,L.sha(raw),refs,B,self.root,'stale')
    def test_07_live_prepare_never_executes_untrusted_cli(self):
        q=A.request('A cook sits.');raw=L.canon(q)
        with self.assertRaises(P.ProviderError):P.prepare_live(raw,L.sha(raw),B,{'codex':{'status':'UNAVAILABLE'},'claude-code':{'status':'UNAVAILABLE'}})
        with self.assertRaises(P.ProviderError):P.command_recipe('codex',dict(status='CLI_FOUND_NOT_AUTHORIZED',executable=str(Path(sys.executable).resolve()),executable_sha256='1'*64,version='mock'))
        # This test only parses mock wrapper config: no provider process.
        fake=self.root/'live.json';fake.write_bytes(L.canon(dict(format='reader-provider-wrapper-1',mode='live',provider='claude-code',reader='x',request_sha256='0'*64,fixture='x',fixture_sha256='0'*64,budget=B)))
        with self.assertRaises(P.ProviderError):P.wrapper(fake)
    def test_08_chapter_context_omission_blocks(self):
        f=F.Controls();f.setUp();self.addCleanup(f.tearDown)
        m,r,s,_,_=f.fixture();q=f.build(m,r,s)['request']
        mod=lambda k,a,b:envelope(k,dict(a,chapter_coverage=a['chapter_coverage'][:-1])) if k=='claude-code' else b
        r,p=self.run_pair(q,mod=mod);self.assertEqual(r['launch_status'],'BLOCKED')
        self.assertEqual({x.name for x in p.iterdir()},{'status.json','provider-receipt.json'})
if __name__=='__main__':unittest.main(verbosity=2)
