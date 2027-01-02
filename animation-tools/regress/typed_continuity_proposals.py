"""Inert source obligations. No reader decisions, grants, signatures or media."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from plan import planner, story, continuity_obligations as CO
from studio import typed_continuity_proposals as CP


def fixture(text='In a yard, a cook waits by a cup.'):
    plan = planner.make(story.text_source(text),delivery_rates=(24,48,60))
    ledger = CO.derive(plan)
    ticks = int(Fraction(240)/Fraction(*plan['timing']['hz'])*plan['timing']['frames'])
    stage = dict(format=CP.ST.FORMAT,hz=[240,1],samples_n=ticks+1,
                 source=dict(plan_sha256=plan['plan_sha256']),
                 people=[dict(id=i) for i in ledger['actors']],
                 things=[dict(id=i) for i in ledger['props']],
                 objects=[dict(id='unpublished-object-marker')])
    return dict(plan=CO.canon(plan),stage=CO.canon(stage),ledger=CO.canon(ledger))


def hashes(raw):
    return {k:CP.PC.sha(v) for k,v in raw.items()}


class Tests(unittest.TestCase):
    def test_no_authoring_no_disclosure(self):
        raw = fixture()
        pins = hashes(raw)
        report = CP._report(raw,pins)
        self.assertEqual(report,CP._report(raw,pins))
        self.assertEqual(report['status'],'HELD')
        self.assertEqual(report['sha256'],pins)
        self.assertEqual(report['missing'],'continuity-author-source')
        self.assertFalse(report['production_ready'] or report['execution_authorized']
                         or report['release_authorized'])
        public = CP.PC.canon(report)
        for token in (b'yard',b'cook',b'cup',b'unpublished-object-marker',b'healthy',
                      b'continuity-authoring-1',b'"gravity_mps2":',b'"effects":'):
            self.assertNotIn(token,public)
        self.assertTrue(report['props'])
        self.assertEqual(report['air']['field_binding'],'unresolved')
        self.assertIn('gravity_mps2',report['air']['missing'])
        self.assertIn('field',report['air']['missing'])
        subjects = report['air']['subjects']
        ids = {s['subject'] for s in subjects}
        self.assertEqual(len(ids),1+len(report['actors'])+len(report['props']))
        for s in subjects:
            self.assertTrue(CP.PC.hash_ok(s['subject']))
            self.assertEqual(s['missing'],['source','effects'])
            self.assertEqual(s['if_empty'],['none_reason'])
        for r in report['actors']+report['props']:
            self.assertIn(r['subject'],ids)
            self.assertEqual(sum(t['ticks'] for t in r['intervals']),report['native_samples'])
            self.assertEqual(r['intervals'][-1]['category'],'terminal')
            self.assertEqual(r['intervals'][-1]['ticks'],1)
        self.assertIn('max_speed_mps',report['props'][0]['missing'])
        self.assertIn('attachments',report['props'][0]['missing'])

    def test_source_interval_and_terminal_gaps(self):
        raw = fixture('In a station, a clerk waits. A guard nods.')
        report = CP._report(raw,hashes(raw))
        ledger = CP.PW.strict_json(raw['ledger'])
        self.assertEqual(len(report['actors']),len(ledger['actors']))
        for who,item in zip(sorted(ledger['actors']),report['actors'],strict=True):
            spans = item['intervals']
            for seg,span in zip(ledger['actors'][who],spans[:-1],strict=True):
                if not seg['present']:
                    self.assertEqual(span['missing'],[])
                    continue
                self.assertTrue({'source','breathing','condition'}<=set(span['missing']))
                self.assertEqual('fallback_attention' in span['missing'],seg['state']['attention'] is None)
                self.assertEqual('idle_intent' in span['missing'],not seg['activity'])
            if spans[-1]['lifecycle']=='present':
                self.assertIn('condition',spans[-1]['missing'])

    def test_wrong_bytes_foreign_records_or_repeated_subjects(self):
        raw = fixture()
        for k in raw:
            with self.assertRaises(ValueError):
                CP._report(dict(raw,**{k:raw[k]+b' '}),hashes(raw))
        foreign = fixture('In a station, a clerk waits. A guard nods.')
        stage = CP.PW.strict_json(raw['stage'])
        for bad in (dict(raw,ledger=foreign['ledger']),dict(raw,stage=foreign['stage']),
                    dict(raw,ledger=raw['ledger']+b' '),
                    dict(raw,stage=CO.canon(dict(stage,objects=stage['objects']*2))),
                    dict(raw,stage=CO.canon(dict(stage,things=[]))),
                    dict(raw,stage=CO.canon(dict(stage,samples_n=stage['samples_n']+40))),
                    dict(raw,author=b'{}')):
            with self.assertRaises(ValueError):
                CP._report(bad,hashes(bad))

    def test_no_preview_grant(self):
        with self.assertRaisesRegex(ValueError,'independently authorized'):
            CP.pending(None,None,None,None,None,None,None)


if __name__=='__main__':
    unittest.main()
