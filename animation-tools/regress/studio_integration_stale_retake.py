"""Stale, failed and retake behaviour of the actual runner, in two unrelated story contexts.

Tiny text/JSON fixtures pushed through the real studio/run.py and the real
manifest release guard. No pictures, sound, video, renderer, provider, keys or
signatures. Nothing here is a production approval: every fixture stays
unauthorised, and the release guard is expected to refuse throughout.

Contexts (neither is a sample story):
  kitchen   wordless, two people: one unit per person
  mountain  spoken, one person: one unit per shot plus a narration branch

What is proved at this level: stage-level blocking, staleness and minimal
re-run for ordinary command stages and one gated given file (a model sheet).
What is NOT proved here: the coordinator (in-process) workers, the DAG
scheduler path, and any gate that needs real media or a signature.
"""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'gates')]
# Pin the actual studio/run.py; regress/run.py is an unrelated historical script of the same name.
_spec=importlib.util.spec_from_file_location('run',R/'studio/run.py');RUN=sys.modules.get('run') if getattr(sys.modules.get('run'),'__file__','')==str(R/'studio/run.py') else None
if RUN is None:RUN=importlib.util.module_from_spec(_spec);sys.modules['run']=RUN;_spec.loader.exec_module(RUN)
from manifest import Manifest,Blocked,guard,sha
import policy as PL,rigcontract as RC

# Joins its inputs; exits 7 when an input carries the word BROKEN.
WORK='import sys,pathlib; a=sys.argv; t="".join(pathlib.Path(x).read_text() for x in a[2:]); sys.exit(7) if "BROKEN" in t else pathlib.Path(a[1]).write_text(t+"|"+pathlib.Path(a[1]).name)'
CONTEXTS=dict(
    kitchen=dict(story='In a kitchen a cook stirs a pot while a guest waits at the table.',units=dict(cook='cook stirs',guest='guest waits'),narration=None,sheet_for='cook'),
    mountain=dict(story='A climber crosses a ridge and says the summit is close.',units=dict(ascent='climber on the ridge',summit='climber at the cairn'),narration='the summit is close',sheet_for='ascent'))

class Case:
    def __init__(s,test,name,valid_sheet=True,diagnostic_fitting=False):
        c=CONTEXTS[name];s.t=test;s.name=name;s.c=c;s.tmp=tempfile.TemporaryDirectory();test.addCleanup(s.tmp.cleanup);s.home=Path(s.tmp.name).resolve();s.out=s.home/'out';s.p=s.home/'project.json'
        s.files=dict(story=s.home/'story.txt',**{u:s.home/(u+'.txt') for u in c['units']})
        s.files['story'].write_text(c['story'])
        for u,text in c['units'].items():s.files[u].write_text(text)
        if c['narration']:s.files['narration']=s.home/'narration.txt';s.files['narration'].write_text(c['narration'])
        rest={k:.3 for k in RC.HUMANOID}
        if not valid_sheet:rest.pop(sorted(rest)[-1])
        s.sheet=s.home/'sheet.json';s.sheet.write_text(json.dumps(dict(format='model-sheet-1',id='sheet',version=1,character=c['sheet_for'],fixture=False,skeleton='humanoid',unit='m',rest=rest)))
        s.diagnostic_fitting=diagnostic_fitting;s.units=list(c['units']);s.write()
    def raw(s,i,p,kind='data'):return dict(id=i,kind=kind,files=[str(p)],assets={str(p):dict(sha256=sha(p),**{'is':'synthetic text fixture'})})
    def work(s,i,needs,ins,**k):return dict(id=i,needs=needs,run=['{py}','-c',WORK,'{stage}/'+i+'.txt',*ins],makes=[dict(id=i,kind='data',path=i+'.txt')],retries=0,**k)
    def write(s):
        f=s.files;st=[s.raw('src-story',f['story'])]+[s.raw('src-'+u,f[u]) for u in s.units]
        if 'narration' in f:st.append(s.raw('src-narration',f['narration']))
        st.append(s.raw('sheet',s.sheet,'design'))
        st.append(s.work('plan',['src-story'],[str(f['story'])]))
        for u in s.units:st.append(s.work('unit-'+u,['plan','src-'+u],['{out}/plan.txt',str(f[u])]))
        first='unit-'+s.units[0]
        st.append(s.work('fitting',[first,'sheet'],['{out}/'+first+'.txt'],**({'diagnostic':True} if s.diagnostic_fitting else {})))
        st.append(s.work('fitting-check',['fitting'],['{out}/fitting.txt']))
        st.append(s.work('comp',['unit-'+u for u in s.units],['{out}/unit-'+u+'.txt' for u in s.units]))
        if 'narration' in f:
            st.append(s.work('voice',['plan','src-narration'],['{out}/plan.txt',str(f['narration'])]))
            st.append(s.work('final',['comp','voice'],['{out}/comp.txt','{out}/voice.txt']))
        else:st.append(s.work('final',['comp'],['{out}/comp.txt']))
        s.p.write_text(json.dumps(dict(name='integration-'+s.name,source=dict(origin='synthetic test only'),stages=st)))
    def run(s):
        # In process: building the rule registry costs about twenty seconds per fresh interpreter.
        # The runner invalidates its own gate witnesses on every run; project code does not change here.
        rep,code=RUN.run(s.p,s.out,quiet=True);f=s.out/'gate-report.json';s.t.assertTrue(f.is_file(),rep);r=json.loads(f.read_text())
        s.t.assertEqual([x['stage'] for x in r['stages']],[x['stage'] for x in rep['stages']]);s.t.assertIsNone(rep.get('released'))
        return code,r,{x['stage']:x for x in r['stages']}
    def edit(s,key,text):s.files[key].write_text(text);s.write()
    def manifest(s):return Manifest(s.out/'manifest.json')
    def pins(s,ids):
        A=s.manifest().d['artifacts'];return {i:(A[i]['version'],A[i]['sha256'],A[i]['fp']) for i in ids}
    def release_codes(s,i='final'):
        """The real release guard. It must refuse; return the codes it gave."""
        try:guard(s.manifest(),[i],PL.POLICY,'release')
        except Blocked as b:return [x['code'] for x in b.problems]
        s.t.fail('release guard allowed an unsigned synthetic fixture')

def states(by,ids):return {i:by[i]['state'] for i in ids}

class Tests(unittest.TestCase):
    def test_changed_unit_source_is_stale_blocks_release_and_reruns_only_its_dependents(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                c=Case(self,name);code,r,by=c.run();self.assertEqual(code,1,r['release'])   # the unsigned sheet blocks its consumer: never a clean run
                work=['plan']+['unit-'+u for u in c.units]+['comp','final']+(['voice'] if c.c['narration'] else [])
                self.assertEqual(set(states(by,work).values()),{'RAN'},by)
                _,_,again=c.run();self.assertEqual(set(states(again,work).values()),{'CURRENT'},again)
                # control: before any change the guard refuses for authority only, not for staleness
                before=c.release_codes();self.assertIn('NOT AUTHORISED',before);self.assertFalse({'STALE INPUT','CHANGED'}&set(before),before)
                changed,kept=c.units[-1],c.units[0];keep=['plan','unit-'+kept]+(['voice'] if c.c['narration'] else []);pinned=c.pins(keep)
                c.edit(changed,c.c['units'][changed]+' (second take)')
                m=c.manifest();self.assertIn('STALE INPUT',[x['code'] for x in m.own('unit-'+changed,PL.POLICY)])
                self.assertFalse(m.own('unit-'+kept,PL.POLICY));stale=c.release_codes();self.assertIn('STALE INPUT',stale)
                _,_,by=c.run()
                self.assertEqual(states(by,['unit-'+changed,'comp','final']),{'unit-'+changed:'RAN','comp':'RAN','final':'RAN'},by)
                self.assertEqual(set(states(by,keep).values()),{'CURRENT'},by);self.assertEqual(c.pins(keep),pinned)
                self.assertIn('(second take)',(c.out/'final.txt').read_text());after=c.release_codes();self.assertFalse({'STALE INPUT','CHANGED'}&set(after),after);self.assertIn('NOT AUTHORISED',after)
    def test_changed_story_makes_every_dependent_stage_run_again(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                c=Case(self,name);c.run();work=['plan']+['unit-'+u for u in c.units]+['comp','final']+(['voice'] if c.c['narration'] else [])
                c.edit('story',c.c['story']+' Then it rains.');m=c.manifest()
                self.assertIn('STALE INPUT',[x['code'] for x in m.own('plan',PL.POLICY)]);self.assertIn('STALE INPUT',c.release_codes())
                _,_,by=c.run();self.assertEqual(set(states(by,work).values()),{'RAN'},by);self.assertIn('Then it rains.',(c.out/'final.txt').read_text())
    def test_failed_stage_blocks_downstream_and_retake_repeats_only_the_failed_branch(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                c=Case(self,name);c.run();bad,kept=c.units[-1],c.units[0];keep=['plan','unit-'+kept]+(['voice'] if c.c['narration'] else []);pinned=c.pins(keep);old_final=c.pins(['final'])
                c.edit(bad,'BROKEN');code,r,by=c.run();self.assertEqual(code,1)
                self.assertEqual(by['unit-'+bad]['state'],'FAILED',by['unit-'+bad]);self.assertEqual(states(by,['comp','final']),{'comp':'BLOCKED','final':'BLOCKED'},by)
                self.assertIn('did not complete',' '.join(by['comp']['why']));self.assertEqual(set(states(by,keep).values()),{'CURRENT'},by)
                # nothing new was published over the old film, and the old one cannot be released: its input moved
                self.assertEqual(c.pins(['final']),old_final);self.assertNotIn('BROKEN',(c.out/'final.txt').read_text());self.assertIn('STALE INPUT',c.release_codes())
                self.assertTrue(r['release']['blocked'])
                c.edit(bad,c.c['units'][bad]+' (retake)');_,_,by=c.run()
                self.assertEqual(states(by,['unit-'+bad,'comp','final']),{'unit-'+bad:'RAN','comp':'RAN','final':'RAN'},by)
                self.assertEqual(set(states(by,keep).values()),{'CURRENT'},by);self.assertEqual(c.pins(keep),pinned);self.assertIn('(retake)',(c.out/'final.txt').read_text())
    def test_failed_gate_blocks_its_consumers_and_an_unsigned_pass_is_still_not_approval(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                bad=Case(self,name,valid_sheet=False);code,r,by=bad.run();self.assertEqual(code,1)
                self.assertEqual(states(by,['fitting','fitting-check']),{'fitting':'BLOCKED','fitting-check':'BLOCKED'},by)
                self.assertTrue(any('FAIL design:sheet [sheetdata]' in w for w in by['fitting']['why']),by['fitting'])
                self.assertEqual(states(by,['comp','final']),{'comp':'RAN','final':'RAN'},by)     # the branch that never needed the sheet is untouched
                self.assertIn(('FAIL','sheetdata'),[(x['code'],x['gate']) for x in r['release']['problems']])
                self.assertFalse((bad.out/'fitting.txt').exists())
                # paired control: a well-formed sheet passes the machine gate, and the consumer is STILL blocked,
                # because only the owner's signature answers the design gate. A machine PASS is not an approval.
                good=Case(self,name,valid_sheet=True);_,r,by=good.run();self.assertEqual(by['fitting']['state'],'BLOCKED',by['fitting'])
                self.assertFalse(any('sheetdata' in w for w in by['fitting']['why']),by['fitting']);self.assertTrue(any('[design]' in w for w in by['fitting']['why']),by['fitting'])
                self.assertEqual(good.manifest().verdict('design:sheet','sheetdata')['verdict'],'PASS');self.assertTrue(r['release']['blocked'])
    def test_diagnostic_consumer_of_a_failed_input_runs_only_as_a_draft(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                c=Case(self,name,valid_sheet=False,diagnostic_fitting=True);_,r,by=c.run()
                self.assertEqual(by['fitting']['state'],'RAN',by['fitting']);self.assertTrue(by['fitting']['draft']);self.assertTrue(c.manifest().d['artifacts']['fitting']['draft'])
                self.assertEqual(by['fitting-check']['state'],'BLOCKED',by['fitting-check'])              # a draft blocks the ordinary stage after it
                self.assertIn('DRAFT',[x['code'] for x in c.manifest().problems(['fitting'],PL.POLICY)]);self.assertTrue(r['release']['blocked'])
if __name__=='__main__':unittest.main(verbosity=2)
