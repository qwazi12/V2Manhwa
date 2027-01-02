"""Temporary text and JSON only. No signatures, calibration or media work.

Reuse the existing inert actor graph and synthetic document fixture. Intake
stages come from real prepare, never the fixture's hand-written source rows.
"""
from copy import deepcopy
import contextlib
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import typed_layout_requests as L
from studio import typed_layout_inputs as T

F, W, RUN, SP = L.F, L.W, L.RUN, L.SP


def relocate_pose_history(home,later):
    """Keep inert private packet declarations. Real setup replaces original data roots."""
    result = []
    for row in later:
        if 'run' in row:
            result.append(row)
        elif row.get('kind')==RUN.AMODAL_PACKET:
            old, = row['files']
            path = home/Path(old).name
            if path.exists() or path.is_symlink():
                raise ValueError('fixture cannot substitute an actual packet')
            result.append(dict(row,files=[str(path)],assets={str(path):row['assets'][old]}))
    return result


def entry(home,story,docs,*,pending=False):
    spec, _ = F.fixture(home,story)
    if story==F.B:
        L.TM.S.add_action(home,spec)
    spec, _ = L.TM.D.entry(home,given=spec,pending=pending)
    spec['factory'][T.FIELD] = [F.ref(home,d['pin']['id'].split(':',1)[1],d['raw']) for d in docs]
    return spec


class Tests(unittest.TestCase):
    def test_prepare_to_continue_scene(self):
        for story in (F.A,F.B):
            with self.subTest(scenes=len(story)):
                old,home = F.Tests.home(self),F.Tests.home(self)
                graph,packet,pins = L.fixture(self,old,story)
                docs = packet['metric_documents']
                spec = entry(home,story,reversed(docs))
                report,args = F.Tests.prepare(self,home,spec)
                _,prepared,current = F.APP.prepared(*args)
                self.assertTrue(current['production_blocking'])
                declared = {r['id']:r for k,r in current['inputs'].items() if k.startswith(T.PREFIX)}
                self.assertEqual({i:r['sha256'] for i,r in declared.items()},
                                 {d['pin']['id']:d['pin']['sha256'] for d in docs})
                self.assertEqual(len(declared),5*len(story))
                scope = F.load(report['outputs']['production-scope.json'])
                self.assertEqual(scope['bindings']['reading-comparison'],['reading-normalization'])
                self.assertTrue({r['stage'] for r in declared.values()}<=set(scope['auxiliary']))
                self.assertTrue(any(h['stage']=='scene-metrics' for h in report['factory_holds']))

                # Keep declarations for absent proof inputs. Prepare supplies
                # fresh original sources, readers and layout metadata.
                before = F.load(dict(path=old/'setup-project.json'))
                later = graph['stages'][len(before['stages']):]
                commands = relocate_pose_history(home,later)
                project = dict(prepared,stages=prepared['stages']+commands)
                def encode(e):
                    return None if e is None else dict(pin=e['pin'],raw_utf8=e['raw'].decode())
                fields = {k:encode(e) for k,e in packet.items() if k!='metric_documents'}
                fields['metric_documents'] = [dict(pin=pins[i],raw_utf8=Path(r['path']).read_text('utf8'))
                                              for i,r in declared.items()]
                request = dict(format=SP.REQUEST_FORMAT,source_event='inert-event',current_pins=pins,inputs=fields)
                p = F.ref(home,'after-metric-work.json',project)
                q = F.ref(home,'layout-request.json',request)
                output = home/'layouts.json'
                stdout,stderr = io.StringIO(),io.StringIO()
                with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                    rc = F.APP.main(['continue-scene','--project',p['path'],'--project-sha256',p['sha256'],
                                     '--request',q['path'],'--request-sha256',q['sha256'],'--output',str(output)])
                self.assertEqual(rc,0,stderr.getvalue())
                result = W.exact_json(stdout.getvalue().encode(),'continuation')
                self.assertFalse(result['release_authorized'] or result['media_authorized'])
                final,*_ = RUN.load(output,None,expected_project_sha=result['project_sha256'])
                new = final['stages'][len(project['stages']):]
                self.assertEqual([RUN.coordinator_mode(s) for s in new],list(L.LM.MODES)*len(story))
                self.assertEqual({i for s in new for i in s['inputs'] if i.startswith('src:')},set(declared))
                self.assertTrue(all(RUN.media_stage(s) for s in new))

                # A generic data root with the same pin cannot replace a
                # selected member of the original layout cohort.
                changed = deepcopy(project)
                extra = next(st for st in changed['stages'] if st['id']==next(iter(declared.values()))['stage'])
                extra['id'] = 'src-other'
                extra['assets'][extra['files'][0]]['is'] = 'other input'
                with self.assertRaises(ValueError):
                    L.T.continuation(changed,home,packet,pins)
                # Replacing just the caller's pins and repinning the entry
                # report cannot silently reuse the earlier factory output.
                altered = deepcopy(spec)
                altered['factory'].pop(T.FIELD)
                a = F.ref(home,'changed-entry.json',altered)
                b = F.ref(home,'changed-report.json',dict(report,entry_spec_sha256=a['sha256']))
                with self.assertRaises(ValueError):
                    F.APP.prepared(a['path'],a['sha256'],b['path'],b['sha256'])
                ref = spec['factory'][T.FIELD][0]
                F.ref(home,Path(ref['path']).name,dict(changed=True))
                with self.assertRaises(ValueError):
                    F.APP.prepared(*args)

    def test_refuse_foreign_or_incomplete_intake(self):
        _,packet,_ = L.fixture(self,F.Tests.home(self),F.A)
        for fault in ('missing','repeat','orphan','stale','foreign','rig','calibration','raw-reader',
                      'incomplete','global','approval','source'):
            with self.subTest(fault=fault):
                home = F.Tests.home(self)
                spec = entry(home,F.A,packet['metric_documents'],pending=fault=='incomplete')
                refs = spec['factory'][T.FIELD]
                if fault=='missing':
                    refs.pop(0)
                if fault=='repeat':
                    refs.append(refs[0])
                if fault=='orphan':
                    refs.append(F.ref(home,'extra.json',F.load(refs[1])))
                if fault=='stale':
                    refs[0]['sha256'] = '0'*64
                if fault=='approval':
                    refs[0]['approved'] = True
                if fault=='global':
                    spec['factory']['metric_layout'] = refs[1]
                if fault=='raw-reader':
                    del spec['reader_protocol']
                if fault in ('foreign','rig','calibration','source'):
                    n = dict(foreign=4,rig=2,calibration=0,source=4)[fault]
                    doc = F.load(refs[n])
                    if fault=='foreign':
                        doc['intent'] = F.load(refs[9])['intent']
                    if fault=='rig':
                        doc['rig_sha256']['rig'] = '0'*64
                    if fault=='calibration':
                        doc['scene_intent'] = F.load(refs[5])['scene_intent']
                    if fault=='source':
                        doc['intent']['raw_source_sha256'] = '0'*64
                    refs[n] = F.ref(home,Path(refs[n]['path']).name,doc)
                F.Tests.prepare(self,home,spec,expected=2)


if __name__=='__main__':
    unittest.main(verbosity=2)
