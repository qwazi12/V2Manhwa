"""Paired accepted/refused source data through the studio front door, two unrelated stories.

Metadata only: typed story text, pinned JSON, the real entry, factory, runner
loader, production contract and automatic composer. No runner execution, no
media, provider, keys or signatures.

Contexts (neither is a sample story):
  kitchen   wordless, two people
  mountain  spoken, one person

Each positive has a negative built from the same bytes with one thing wrong.
A passing test here says the front door binds to the source it was given. It
says nothing about whether the source is approved: every entry stays BLOCKED
with its owed readers and owner permission listed.
"""
import collections,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import studio_app as A,chapter_project_entry as E,project_factory as F,next_metadata as NM,production_contract as PC,run as RUN,integration_audit as IA

CONTEXTS=dict(
    kitchen=dict(text='In a kitchen, a cook waits. A guest waits. The cook looks at the guest.',audio='wordless',cast=['cook','guest']),
    mountain=dict(text='On a mountain, a climber walks along a ridge.',audio='spoken',cast=['climber']))

class Entry:
    def __init__(s,test,name):
        s.c=CONTEXTS[name];s.name=name;s.tmp=tempfile.TemporaryDirectory();test.addCleanup(s.tmp.cleanup);s.home=Path(s.tmp.name).resolve()
        s.story=s.home/'story.txt';s.story.write_text(s.c['text']);s.spec=s.home/'entry.json'
        s.spec.write_bytes(F.canon(dict(format=E.FORMAT,name=name+'-entry',mode='typed-text',source={'ref':{'path':str(s.story),'sha256':A.sha(s.story.read_bytes())}},seconds='natural',factory={'fps':[24,48,60]})))
        s.sha=A.sha(s.spec.read_bytes());s.report=E.entry(s.spec.read_bytes(),s.sha,s.home);s.rp=s.home/(name+'-entry-entry-report.json');s.rh=A.sha(s.rp.read_bytes())
        s.pf=Path(s.report['project']['path']);s.raw=s.pf.read_bytes();s.project=json.loads(s.raw)
    def scope(s,character_mode=None):
        """Bind each factory stage to the one contract role whose output kinds it makes; the rest are auxiliary."""
        Q=PC.requirements('typed-text',s.c['audio'],s.c['cast'],[24,48,60]);b={'source':[s.project['stages'][0]['id']]};aux=[]
        for st in s.project['stages'][1:]:
            k=collections.Counter(o['kind'] for o in st['makes']);m=[r for r,v in Q.items() if collections.Counter(dict(v.kinds))==k]
            if len(m)==1:b[m[0]]=[st['id']]
            else:aux.append(st['id'])
        d=dict(format=PC.FORMAT,project=s.project['name'],project_sha256=PC.sha(s.raw),source_mode='typed-text',source_sha256=A.sha(s.story.read_bytes()),audio_mode=s.c['audio'],cast=s.c['cast'],rates=[24,48,60],bindings=b,auxiliary=aux)
        if character_mode:d['character_mode']=character_mode
        raw=PC.canon(d);return raw,PC.sha(raw)

class Tests(unittest.TestCase):
    def test_entry_binds_the_exact_story_and_a_wrong_pin_is_refused(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);r=e.report
                self.assertEqual(r['status'],'BLOCKED');self.assertTrue(r['production_blocking']);self.assertEqual(r['source']['sha256'],A.sha(e.story.read_bytes()))
                self.assertTrue({h['stage'] for h in r['holds']}>={'source','readers'},r['holds'])              # owed, and said so
                P,home,_=RUN.load(e.pf,None,r['project']['sha256']);self.assertEqual(home,e.home);self.assertEqual(P['stages'][0]['files'],[str(e.story)])
                with self.assertRaises(ValueError):E.entry(e.spec.read_bytes(),'0'*64,e.home)                   # same bytes, wrong independent pin
                with self.assertRaises((ValueError,RUN.Invalid)):RUN.load(e.pf,None,'0'*64)
    def test_changed_story_after_preparation_is_refused(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);e.story.write_text(e.c['text']+' Someone else arrives.')
                with self.assertRaisesRegex(A.Held,'changed'):A.prepared(e.spec,e.sha,e.rp,e.rh)
    def test_tampered_prepared_graph_is_refused(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);p=json.loads(e.raw);p['stages'].append(dict(id='extra',department='final',needs=[p['stages'][0]['id']],run=['{py}','-c','pass'],makes=[dict(id='extra',kind='data',path='extra.txt')]))
                e.pf.chmod(0o644);e.pf.write_bytes(F.canon(p))
                with self.assertRaisesRegex(A.Held,'changed'):A.prepared(e.spec,e.sha,e.rp,e.rh)
    @unittest.expectedFailure
    def test_front_door_accepts_the_graph_its_own_factory_prepared(self):
        """KNOWN DEFECT (see studio/integration_PENDING_FIXES.md, F1). The factory emits the
        normalize-source stage as diagnostic for a source nobody has signed; studio_app.verify_data_graph
        refuses a diagnostic normalization coordinator, so `prepare` -> `run-data` stops for every
        unsigned story. The runner itself accepts the stage. This test passes once the two agree."""
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);r,p,cur=A.prepared(e.spec,e.sha,e.rp,e.rh);self.assertTrue(cur['production_blocking'])
    def test_defect_is_the_front_door_check_not_the_runner_or_factory(self):
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);st=next(x for x in e.project['stages'] if x['id']=='source-normalization')
                self.assertIs(st['diagnostic'],True);self.assertEqual(RUN.coordinator_mode(st),'normalize-source')   # factory emits, runner accepts
                with self.assertRaisesRegex(A.Held,'non-diagnostic'):A.verify_data_graph(e.project)                    # front door refuses
                self.assertTrue(IA.front_door(IA._mods())['factory_diagnostic_normalization']['conflict'])
    def test_graphs_carry_the_story_given_and_no_sample_story(self):
        seen={}
        for name in CONTEXTS:
            e=Entry(self,name);text=e.raw.decode();self.assertIsNone(IA.GENERIC_SAMPLE.search(text));self.assertIn(A.sha(e.story.read_bytes()),text)
            seen[name]=[(st['id'],st.get('department'),st.get('run')) for st in e.project['stages'][1:]]
        self.assertEqual(seen['kitchen'],seen['mountain'])     # same departments and workers for both stories; only the pinned source differs
    def test_contract_follows_cast_and_audio_and_refuses_an_unknown_profile(self):
        k=PC.requirements('typed-text','wordless',CONTEXTS['kitchen']['cast'],[24,48,60]);m=PC.requirements('typed-text','spoken',CONTEXTS['mountain']['cast'],[24,48,60])
        for actor in CONTEXTS['kitchen']['cast']:self.assertIn('skeleton@'+actor,k);self.assertNotIn('skeleton@'+actor,m)
        self.assertIn('skeleton@climber',m);self.assertEqual({r.split('@')[1] for r in m if '@' in r and not r.split('@')[1].isdigit()},{'climber'})
        spoken_only={r.split('@')[0] for r in m}-{r.split('@')[0] for r in k};self.assertTrue(any('narration' in r for r in spoken_only),spoken_only)
        self.assertFalse(any('narration' in r for r in k if not k[r].optional),'a wordless profile must not owe narration')
        for bad in (dict(source_mode='scanned-pdf'),dict(audio_mode='sung'),dict(cast=[]),dict(cast=['cook','cook'])):
            a=dict(source_mode='typed-text',audio_mode='wordless',cast=['cook'],rates=[24,48,60]);a.update(bad)
            with self.assertRaises(ValueError):PC.requirements(**a)
    def test_automatic_composition_reach_is_measured_not_assumed(self):
        """The composer must say exactly what it cannot declare. Today, from a bare story, it adds nothing:
        readers and the plan are owed first, and most roles need an exact work order."""
        for name in CONTEXTS:
            with self.subTest(context=name):
                e=Entry(self,name);raw,h=e.scope();r=NM.compose_ready(e.raw,raw,h,e.home);c=collections.Counter(x['status'] for x in r['remaining'])
                self.assertFalse(r['execution_authorized'] or r['media_authorized'] or r['release_authorized'])
                self.assertEqual(r['added'],[]);self.assertGreater(c['SOURCE_OR_REVIEW_REQUIRED'],0);self.assertGreater(c['EXACT_WORK_ORDER_OR_MANUAL_SCOPE_REQUIRED'],c['WAIT_DEPENDENCIES'])
                self.assertFalse(c['DECLARATION_READY_NOT_APPROVED']);waiting={x['role'] for x in r['remaining'] if x['status']=='WAIT_DEPENDENCIES'};self.assertIn('reading-comparison',waiting)
                # negative pair: a scope pinned to another project's bytes is refused outright
                other=json.loads(raw);other['project_sha256']='0'*64;bad=PC.canon(other)
                with self.assertRaises(ValueError):NM.propose(e.raw,bad,PC.sha(bad),e.home)
if __name__=='__main__':unittest.main(verbosity=2)
