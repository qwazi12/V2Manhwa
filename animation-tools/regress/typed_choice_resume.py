"""Unsigned advance-story choice handoff. Temporary text and JSON declarations only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F, typed_reader_roundtrip as R, typed_story_advance as S
from regress.single_source_fixture import one_source
from studio import typed_choice_resume as C

T,PC = S.T,C.PC


def snapshot(home):
    return {p:(p.stat().st_ino,p.stat().st_mtime_ns,PC.sha(p.read_bytes()))
            for p in home.iterdir() if p.is_file()}


def args(choices,prior):
    return ['--design-choices',choices['path'],'--design-choices-sha256',choices['sha256'],
            '--prior-setup-report-sha256',prior['sha256']]


class Tests(unittest.TestCase):
    command = S.Tests.command

    def held(self):
        home,spec = S.fixture(self)
        choices = spec['factory'].pop(C.FIELD)
        entry = F.ref(home,'no-choices.json',spec)
        first = self.command(entry)
        self.assertTrue(first['questions'])
        self.assertNotIn('character-dispatch.json',F.load(first['report'])['outputs'])
        return home,spec,entry,choices,first

    def test_public_answer_rebuild_and_replay(self):
        home,spec,entry,choices,first = self.held()
        frozen = snapshot(home)
        prior = first['report']
        sheet = first['design_choices_template']
        self.assertEqual(sheet['source_sha256'],spec['source']['ref']['sha256'])
        self.assertEqual({s['kind'] for s in sheet['subjects']},{'character','location'})
        self.assertEqual(sheet,C.worksheet(F.load(first['project']),F.load(prior)))
        self.assertEqual(snapshot(home),frozen)
        complete = deepcopy(sheet)
        authored = F.load(choices)
        for item,actual in zip(complete['subjects'],authored['subjects'],strict=True):
            self.assertEqual(item.keys(),actual.keys())
            for key in ('plan_subject','kind','canonical_entity'):
                self.assertEqual(item[key],actual[key])
            for key in ('metric','style','palette','state','costume','hair'):
                item[key] = actual[key]
        self.assertEqual(complete,authored)
        options = args(choices,prior)
        answered = self.command(entry,*options)
        self.assertIn('owner-signed',answered['reason'],answered)
        project,report = answered['project'],answered['report']
        self.assertNotEqual(project,first['project'])
        self.assertNotEqual(report,prior)
        self.assertTrue(project['requires_fresh_exact_scope'])
        self.assertTrue(T.TR.applies(F.load(project)))
        self.assertNotIn('source_inventory',answered)
        self.assertNotIn('design_choices_template',answered)
        row = F.load(report)
        expected = C.expected(home,spec,choices)
        saved = C.entry_ref(home,expected)
        self.assertEqual(F.load(saved),expected)
        self.assertEqual(row['entry_spec_sha256'],saved['sha256'])
        self.assertEqual(row['name'],spec['name'])
        self.assertEqual(row['source'],F.load(prior)['source'])
        self.assertEqual(F.load(row['outputs']['factory-spec.json'])[C.FIELD],choices)
        self.assertIn('character-dispatch.json',row['outputs'])
        setup = row['character_setup']
        self.assertFalse(setup['questions'] or setup['provider_authorized']
                         or setup['art_approved'] or setup['production_release'])
        replay = ['--report-sha256',report['sha256'],'--project',project['path'],
                  '--project-sha256',project['sha256']]
        again = self.command(entry,*options,*replay)
        self.assertEqual((again['project'],again['report']),(project,report))
        self.assertNotIn('project',self.command(saved,*replay))
        self.assertNotIn('project',self.command(entry,*options,'--report-sha256',report['sha256'],
                         '--project',first['project']['path'],'--project-sha256',first['project']['sha256']))
        self.assertNotIn('project',self.command(entry,*args(choices,report),*replay))
        current = snapshot(home)
        self.assertEqual({p:current[p] for p in frozen},frozen)

        # A validly shaped different proposal still cannot adopt this report.
        other = F.load(choices)
        other['subjects'][0]['style'] = 'different inert style'
        updated = F.ref(home,'alternate.json',other)
        self.assertNotIn('project',self.command(entry,*args(updated,prior),*replay))
        self.assertFalse(Path(C.entry_ref(home,C.expected(home,spec,updated))['path']).exists())
        Path(choices['path']).write_bytes(PC.canon(other))
        self.assertNotIn('project',self.command(entry,*options,*replay))
        self.assertFalse(list(home.rglob('manifest.json')))

    def test_invalid_or_occupied_choice_entry(self):
        home,spec,entry,choices,first = self.held()
        prior = first['report']
        valid = F.load(choices)
        project,row = F.load(first['project']),F.load(prior)
        changed = deepcopy(row)
        who, = changed['character_setup']['orders']
        changed['character_setup']['orders'][who]['order_sha256'] = '0'*64
        with self.assertRaises(ValueError):
            C.worksheet(project,changed)
        with self.assertRaises(ValueError):
            C.worksheet(dict(project,character_order_scope={}),row)
        for label,doc in (
            ('unanswered',first['design_choices_template']),
            ('foreign',dict(valid,source_sha256='0'*64)),
            ('missing',dict(valid,subjects=valid['subjects'][:-1])),
            ('duplicate',dict(valid,subjects=valid['subjects']*2)),
            ('approval',dict(valid,approved=True))):
            with self.subTest(label=label):
                candidate = F.ref(home,label+'.json',doc)
                refused = self.command(entry,*args(candidate,prior))
                self.assertNotIn('project',refused)
                self.assertFalse(Path(C.entry_ref(home,C.expected(home,spec,candidate))['path']).exists())
        with self.assertRaises(ValueError):
            C.expected(home,C.expected(home,spec,choices),choices)
        link = home/'linked.json'
        link.symlink_to(choices['path'])
        self.assertNotIn('project',self.command(entry,*args(dict(choices,path=str(link)),prior)))
        destination = Path(C.entry_ref(home,C.expected(home,spec,choices))['path'])
        self.assertFalse(destination.exists())
        destination.write_bytes(b'{"occupied":true}')
        self.assertNotIn('project',self.command(entry,*args(choices,prior)))
        self.assertEqual(destination.read_bytes(),b'{"occupied":true}')
        self.assertFalse(list(home.rglob('manifest.json')))

    def test_all_required_source_subjects_and_no_creative_defaults(self):
        text,source,reading,*_ = one_source('Ivo','conservatory','clock')
        digest = PC.sha(text.encode())
        template = C._blank_choices(source,reading,digest)
        self.assertEqual(set(template),{'format','source_sha256','subjects'})
        self.assertEqual(template['format'],F.SI.CHOICES)
        rows = template['subjects']
        self.assertCountEqual([s['kind'] for s in rows],['character','location','prop'])
        self.assertCountEqual([s['plan_subject'] for s in rows],[e['id'] for e in reading['entities']])
        for s in rows:
            self.assertEqual(s['canonical_entity'],F.SAS.OA.entity(digest,s['plan_subject']))
            for key in ('style','palette','state','costume'):
                self.assertIsNone(s[key])
            if s['kind']=='character':
                self.assertEqual(s['metric'],dict(height_m=None))
                self.assertEqual(s['hair'],dict(status=None,description=None))
            else:
                self.assertEqual(s['metric'],dict(width_m=None,height_m=None,depth_m=None))
                self.assertIsNone(s['hair'])

    def test_reviewed_declarations_keep_the_exact_reader_prefix(self):
        # Reader stamps are deliberately invalid. Exercise only the internal
        # declaration functions after obtaining the public unsigned hold.
        home,_,ready,prefix,_,reviewed = R.Tests._reviewed(self,tools=False,choices=False)
        _,prior,unanswered,base = T._entry(reviewed['path'],reviewed['sha256'],None,reviewed=True)
        original,_,remaining,_,_ = T._setup(home,unanswered,base)
        before = T._setup_hold(original,remaining,dict(project=prefix),unanswered)
        self.assertEqual(before['design_choices_template'],C.worksheet(original,unanswered))
        self.assertNotIn('reader_proposal',before)
        self.assertNotIn('source_inventory',before)
        choices = dict(path=str(home/'choices.json'),sha256=PC.sha((home/'choices.json').read_bytes()))
        frozen = snapshot(home)
        new = C.prepare(home,reviewed,prior['sha256'],choices,reviewed=True)
        self.assertEqual(C.prepare(home,reviewed,prior['sha256'],choices,reviewed=True,resume=True),new)
        spec = F.load(new)
        original = deepcopy(spec)
        self.assertEqual(original['factory'].pop(C.FIELD),choices)
        self.assertEqual(original,F.load(reviewed))
        _,saved,row,base = T._entry(new['path'],new['sha256'],None,reviewed=True)
        self.assertNotEqual(prior,saved)
        full,_,remaining,_,_ = T._setup(home,row,base)
        R.E._extension(ready,prefix,full)
        pending = T._setup_hold(full,remaining,dict(project=prefix),row)
        self.assertEqual(pending['status'],'HELD')
        self.assertIn('character-dispatch.json',row['outputs'])
        self.assertNotIn('reader_proposal',pending)
        self.assertNotIn('design_choices_template',pending)
        self.assertNotIn('source_inventory',pending)
        self.assertFalse(pending['executed_next_graph'] or pending['provider_authorized'])
        current = snapshot(home)
        self.assertEqual({p:current[p] for p in frozen},frozen)
        self.assertFalse(list(home.rglob('manifest.json')))


if __name__=='__main__':
    unittest.main(verbosity=2)
