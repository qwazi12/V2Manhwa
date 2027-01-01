"""Actual fixed graph declaration from unrelated partial raw story scopes."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import next_metadata as N,production_contract as PC,department_graph as DG,run as RUN
class Tests(unittest.TestCase):
    def setup(self,h,text):
        f=h/'source.txt';f.write_text(text);sha=PC.sha(f.read_bytes())
        p=dict(name='fixture',fps=[24,48,60],render_mode='bloodshot',stages=[dict(id='src',department='intake',files=[str(f)],kind='data',assets={str(f):dict(sha256=sha,is_='source')})])
        p['stages'][0]['assets'][str(f)]['is']='exact raw story';p['stages'][0]['assets'][str(f)].pop('is_')
        s=dict(format=PC.FORMAT,project='fixture',project_sha256=PC.sha(PC.canon(p)),source_mode='typed-text',source_sha256=sha,audio_mode='wordless',cast=['guard'],rates=[24,48,60],bindings={'source':['src']},auxiliary=[],render_mode='bloodshot')
        return p,s,f
    def go(self,p,s,h):
        s['project_sha256']=PC.sha(PC.canon(p));raw=PC.canon(s);return N.propose(PC.canon(p),raw,PC.sha(raw),h)
    def test_source_to_closed_normalized_job(self):
        for text in ('In a station, a guard waits.','In a yard, a guard looks around.'):
            with tempfile.TemporaryDirectory() as d:
                h=Path(d).resolve();p,s,f=self.setup(h,text);v=self.go(p,s,h);r={x['role']:x for x in v['roles']}
                self.assertEqual(r['source-normalized']['status'],'DECLARATION_READY_NOT_APPROVED',r['source-normalized'])
                self.assertEqual(r['reading-comparison']['status'],'WAIT_DEPENDENCIES');self.assertIn('reader-attestations',r['reading-comparison']['missing'])
                self.assertFalse(v['execution_authorized'])
                p=DG.extend(p,[r['source-normalized']['proposal']],h)['project'];s['bindings']['source-normalized']=['auto-source-normalized']
                self.assertEqual(RUN.coordinator_mode(p['stages'][-1]),'normalize-source')
                # Register all independently supplied *declarations* only, no authority.
                for role in ('reader-first','reader-second','reader-register','reader-review','reader-attestations'):
                    q=h/(role+'.json');q.write_text('{}');p['stages'].append(dict(id=role,department='intake',kind='data',files=[str(q)]));s['bindings'][role]=[role]
                rr={x['role']:x for x in self.go(p,s,h)['roles']}
                self.assertEqual(rr['reading-comparison']['status'],'DECLARATION_READY_NOT_APPROVED',rr['reading-comparison'])
                p=DG.extend(p,[rr['reading-comparison']['proposal']],h)['project'];s['bindings']['reading-comparison']=['auto-reading-comparison']
                pp={x['role']:x for x in self.go(p,s,h)['roles']}
                self.assertEqual(pp['plan']['status'],'DECLARATION_READY_NOT_APPROVED',pp['plan'])
                self.assertFalse(N.propose(PC.canon(p),PC.canon(s),PC.sha(PC.canon(s)),h)['release_authorized'])
    def test_multi_role_closure_stops_at_unsupplied_and_repin(self):
        for text in ('In a factory, a guard waits.','In a garden, a guard waits.'):
            with tempfile.TemporaryDirectory() as d:
                h=Path(d).resolve();p,s,f=self.setup(h,text)
                for role in ('reader-first','reader-second','reader-register','reader-review','reader-attestations'):
                    q=h/(role+'.json');q.write_text('{}');p['stages'].append(dict(id=role,department='intake',kind='data',files=[str(q)]));s['bindings'][role]=[role]
                s['project_sha256']=PC.sha(PC.canon(p));raw=PC.canon(s);pin=PC.sha(raw)
                one=N.compose_ready(PC.canon(p),raw,pin,h,limit=1);self.assertEqual([x['role'] for x in one['added']],['source-normalized']);self.assertTrue(one['limit_reached'])
                z=N.compose_ready(PC.canon(p),raw,pin,h)
                self.assertEqual([x['role'] for x in z['added']][:3],['source-normalized','reading-comparison','plan'])
                self.assertEqual(z['project_sha256'],PC.sha(PC.canon(z['project'])));self.assertEqual(z['scope_sha256'],PC.sha(PC.canon(z['scope'])))
                self.assertEqual(z['prior_scope_sha256'],pin);self.assertFalse(z['execution_authorized']);self.assertFalse(z['media_authorized']);self.assertFalse(z['release_authorized'])
                self.assertEqual(z,N.compose_ready(PC.canon(p),raw,pin,h))
                self.assertFalse(any(x['status']=='DECLARATION_READY_NOT_APPROVED' for x in z['remaining']))
                self.assertTrue(any(x['status']=='SOURCE_OR_REVIEW_REQUIRED' for x in z['remaining']))
                self.assertFalse(any(RUN.media_stage(k) for k in z['project']['stages'] if 'run' in k))
                with self.assertRaises(ValueError):N.compose_ready(PC.canon(z['project']),raw,pin,h)
                with self.assertRaises(ValueError):N.compose_ready(PC.canon(p),raw,pin,h,limit=0)
    def test_noncanonical_original_successor_is_reproducibly_pinned(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();p,s,f=self.setup(h,'In a yard, a guard waits.')
            praw=json.dumps(p,indent=2).encode();s['project_sha256']=PC.sha(praw);sraw=json.dumps(s,indent=3).encode();pin=PC.sha(sraw)
            z=N.compose_ready(praw,sraw,pin,h)
            self.assertEqual(z['prior_project_sha256'],PC.sha(praw));self.assertEqual(z['prior_scope_sha256'],pin)
            self.assertEqual(z['project_sha256'],PC.sha(PC.canon(z['project'])));self.assertEqual(z['scope_sha256'],PC.sha(PC.canon(z['scope'])))
            self.assertEqual(z['scope']['project_sha256'],z['project_sha256'])
            self.assertFalse(z['execution_authorized'])
    def test_foreign_or_changed_source_refused(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();p,s,f=self.setup(h,'A guard waits.')
            s['bindings']['reader-first']=['src']
            with self.assertRaises(ValueError):self.go(p,s,h)
            del s['bindings']['reader-first'];f.write_text('different')
            with self.assertRaises(ValueError):self.go(p,s,h)
if __name__=='__main__':unittest.main(verbosity=2)
