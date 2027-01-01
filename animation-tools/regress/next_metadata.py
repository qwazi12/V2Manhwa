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
    def test_foreign_or_changed_source_refused(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();p,s,f=self.setup(h,'A guard waits.')
            s['bindings']['reader-first']=['src']
            with self.assertRaises(ValueError):self.go(p,s,h)
            del s['bindings']['reader-first'];f.write_text('different')
            with self.assertRaises(ValueError):self.go(p,s,h)
if __name__=='__main__':unittest.main(verbosity=2)
