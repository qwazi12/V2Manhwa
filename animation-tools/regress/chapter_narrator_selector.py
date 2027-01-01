"""Check the canonical panel narrator selector before any local metric stages.

The narrator metadata and original-audio role contain only JSON. No audio,
authority or downstream metric work is needed to check the source selection.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio'), str(ROOT / 'regress')]
from manifest import Manifest
from motion import worker as W
from plan import readings, story
from regress import chapter_metadata_fixture as panel
from regress.source_fixture_helpers import write_text
from studio import chapter_scene_production_roles as CH, obligations as OB
from studio import run as RUN, scene_production_roles as S


def source_fixture(home, label, actor, locations, props):
    """Register only the source cohort that precedes chapter narration."""
    q = panel.fixture(home, label, actor, 'waits', locations, props)
    files, register = panel.envelopes(q, actor, 'waits', locations, props)
    reading = readings.compare(q['text'], files, register, chapter_request=q)['reading']
    source = story.text_source(q['text'], 'typed story')
    manifest = Manifest(home / 'manifest.json', project='chapter-fixture')
    project = dict(name=manifest.project, fps=[24, 48, 60], stages=[])

    def record(i, kind, doc, parents=(), worker=None, mode=None):
        stage = 's-' + i
        output = dict(id=i, kind=kind, path=i + '.json')
        file = home / '.store' / stage / 'fixture-attempt' / output['path']
        file.parent.mkdir(parents=True, exist_ok=True)
        write_text(file, W.canon(doc) + b'\n')
        manifest.register(i, kind, str(file.relative_to(home)), parents=list(parents), draft=False)
        if worker:
            project['stages'].append(dict(id=stage, run=['{py}', worker, mode],
                                          inputs=list(parents), makes=[output], diagnostic=False))
        return S.pin(manifest, i)

    work = dict(
        source=record('canonical-package', 'data', {'request': q}),
        chapter_record=record('chapter-record', 'chapter-source-record', {}, ['canonical-package'],
                              'series/chapter_source_record.py', 'chapter-current-source-replay'),
        normalized=record('normalized', 'story-source', source, ['canonical-package', 'chapter-record'],
                          'studio/source_normalization.py', 'normalize-source'),
        reading=record('reading', 'story-reading', reading, ['normalized', 'canonical-package'],
                       'studio/source_normalization.py', 'normalize-reading'),
        source_event='inert-fixture-only',
    )
    return manifest, project, work


def check_pre_metric_narrator(self, make_source):
    """Shared controls with and without unrelated downstream local metric plans."""
    from narration import chapter_scene_narration_record as N
    from series import chapter_scene_asset_source as C
    with tempfile.TemporaryDirectory() as t:
        for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
            h=Path(t).resolve()/label;h.mkdir();m,P,w=make_source(h,label,who,places,props)[:3]
            # Prior current source-only typed records. Actual source
            # grant and independent signatures deliberately unavailable.
            def put(i,o,parents,worker,mode,doc):
                f=h/'.store'/('s-'+i)/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);write_text(f, W.canon(doc)+b'\n');m.register(i,o['kind'],str(f.relative_to(h)),parents=parents,draft=False);P['stages'].append(dict(id='s-'+i,run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False));return S.pin(m,i)
            src=S.read(m,'normalized');rd=S.read(m,'reading');q=S.read(m,'canonical-package')['request'];scope=C.source_scope(q,src,rd);natural,request=N.T.request(q,src,rd)
            au=put('source-authority',C.declaration(C.SOURCE,'source-authority'),['canonical-package','chapter-record','normalized','reading'],C.WORKER,C.SOURCE,{})
            doc=dict(format=C.WORK_RULE,source_authority=au,source=w['source'],normalized=w['normalized'],reading=w['reading'],chapter_record=w['chapter_record'],source_event=w['source_event'],scene_scope=scope,jobs=C.jobs(scope),production_release=False)
            wp=put('source-work',C.declaration(C.WORK,'source-work'),['source-authority'],C.WORKER,C.WORK,doc)
            for i,k,d0 in [('intent','audio-intent',dict(format='audio-intent-1',narration='spoken',effects=True,reason='inert original narrator scope')),('meta',N.R.SOURCE,{}),('original-audio',N.AUDIO,{})]:
                f=h/(i+'.json');write_text(f, W.canon(d0));m.register(i,k,f.name,draft=False)
            m.d['source']={'event':w['source_event']}
            st=dict(id='narrator-request',run=['{py}',N.WORKER,N.REQUEST],makes=[N.declaration(N.REQUEST,'nr')],inputs=['source-work','intent','meta'],diagnostic=False);P['stages'].append(st)
            def select(st,wit=lambda *x:True):
                with patch.object(m,'source_ok',return_value=True):return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=RUN.coordinator_mode(st),stage_id=st['id'],witness=wit)
            # Never call typed-original scene assembly on chapter panel
            # source, even when underlying normalized text could parse.
            with patch.object(S.SA,'compile',side_effect=AssertionError('typed scene partition cannot authorize chapter')) as wrong:
                z=select(st);self.assertEqual(z['scope'],'whole-source-source-construction',z['problems']);self.assertEqual(z['origin'],CH.ORIGIN);self.assertEqual(z['canonical_scenes'],[x['scene'] for x in natural['scenes']]);self.assertFalse(z['global_constructor']['source']['measured_narration_verified']);wrong.assert_not_called()
                self.assertNotEqual(select(st,None)['scope'],'whole-source-source-construction');self.assertIsNone(select(st,lambda i,g:i!='source-work')['scope'])
            P['stages'].pop()
            nr=dict(format=N.rules(N.REQUEST),work=wp,source=w['source'],reading=w['reading'],source_event=w['source_event'],global_audio_intent=S.pin(m,'intent'),original_metadata=S.pin(m,'meta'),timing={'request':request},actual_pcm_verified=False,independent_review_verified=False,production_release=False)
            put('nr',N.declaration(N.REQUEST,'nr'),['source-work','intent','meta'],N.WORKER,N.REQUEST,nr);m.d['source']={'event':w['source_event']}
            st=dict(id='narrator-return',run=['{py}',N.WORKER,N.NARRATOR],makes=[N.declaration(N.NARRATOR,'narrator')],inputs=['nr','original-audio'],diagnostic=False);P['stages'].append(st)
            z=select(st);self.assertEqual(z['scope'],'whole-source-source-construction',z['problems']);self.assertFalse(z['global_constructor']['source']['measured_narration_verified']);self.assertIsNone(select(st,lambda i,g:i!='nr')['scope'])
            m.file('nr').write_text('{}', encoding='utf-8');self.assertIsNone(select(st)['scope'])


class Tests(unittest.TestCase):
    def test_canonical_pre_metric_narrator_source_is_not_typed_scene_partition(self):
        check_pre_metric_narrator(self, source_fixture)


if __name__ == "__main__":
    unittest.main(verbosity=2)
