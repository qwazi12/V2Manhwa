"""Inert source graphs, unsigned declaration rosters and JSON pins only.

No manifest, signatures, private reads, worker runs or approvals. Exercise the
ordinary advance branch at the unsigned hold and the graph matching separately.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import typed_layout_inputs as I
from studio import typed_layout_discovery as D
from manifest import record_fingerprint

F, W, RUN = I.F, I.W, I.RUN


def fixture(test,story):
    old,home = F.Tests.home(test),F.Tests.home(test)
    original,packet,_ = I.L.fixture(test,old,story)
    spec = I.entry(home,story,reversed(packet['metric_documents']))
    _,args = F.Tests.prepare(test,home,spec)
    _,prepared,_ = F.APP.prepared(*args)
    before = F.load(dict(path=old/'setup-project.json'))
    commands = I.relocate_pose_history(home,original['stages'][len(before['stages']):])
    project = dict(prepared,stages=prepared['stages']+commands)
    graph = D.layout.PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    return home,project,graph,packet


def descriptors(graph,sids):
    """Structural inputs to the pure checks only. No permission or witnesses."""
    by,out,_,_,selected,guards = graph
    records,roots,rows,private = {},[],[],[]
    def ref(i):
        return {k:records[i][k] for k in ('id','version','fp','sha256')}
    for sid,st in by.items():
        if sid not in sids:
            continue
        rows.append(dict(stage=sid,state='REGISTERED' if 'files' in st else 'CURRENT',
                         draft=False,makes=[o['id'] for o in out[sid]]))
        if 'run' in st and RUN.media_stage(st):
            private.append(sid)
        for o in out[sid]:
            i = o['id']
            a = records[i] = dict(id=i,kind=o['kind'],version=1,draft=False,
                sha256=o.get('hash') or W.sha(i.encode()),parents=[ref(j) for j in selected[sid]],
                guard_parents=[ref(j) for j in guards[sid]])
            a['fp'] = record_fingerprint(a)
            if o.get('source'):
                roots.append(dict(D.CEL.pin(a),path=o['path']))
            else:
                a['path'] = '.store/'+sid+'/inert/'+o['path']
    roster = D.MA.roster(dict(stages=list(by.values())),private,RUN.coordinator_mode,RUN.MEDIA_MODES)
    return rows,dict(stages=roster),records,dict(origin=D.layout.SAS.OS.ORIGIN,scope=dict(inputs=roots))


class Tests(unittest.TestCase):
    def test_discover_exact_fields_and_stop_without_signed_scope(self):
        for story in (F.A,F.B):
            with self.subTest(scenes=len(story)):
                home,project,graph,packet = fixture(self,story)
                sid,_ = D._target(project)
                fields,sids = D.selection(graph,sid)
                self.assertEqual(set(fields),D.layout.FIELDS)
                for k,e in packet.items():
                    if k=='metric_documents':
                        self.assertCountEqual(fields[k],[d['pin']['id'] for d in e])
                    else:
                        self.assertEqual(fields[k],e['pin']['id'] if e else None)
                rows,roster,records,source = descriptors(graph,sids)
                D._roster(graph,sids,rows,roster)
                pins,products,_ = D._records(graph,sids,fields,records,source)
                self.assertIn(fields['metric_work'],products)
                for d in packet['metric_documents']:
                    i = d['pin']['id']
                    self.assertEqual(pins[i]['sha256'],d['pin']['sha256'])
                    self.assertNotIn(i,products)
                self.assertNotIn('authorised',source)
                with patch.object(D.W,'regular',side_effect=AssertionError('private read')), \
                     patch.object(D.LN,'proven',side_effect=AssertionError('receipt read')), \
                     patch.object(D.CEL,'approved',side_effect=AssertionError('private gate')), \
                     patch.object(D.CA,'store_next',side_effect=AssertionError('new graph')):
                    status = D.CA.after_run(None,project,home,None,None,rows)
                    self.assertEqual(status['status'],'HELD')
                    self.assertIn('signed original source',status['holds'][0]['reason'])
                    self.assertIsNone(status['next_project'])
                    self.assertFalse(status['executed_next_graph'] or status['release_authorized'])
                    with self.assertRaises(D.MA.Refused):
                        D._envelopes(None,project,graph,fields,pins,{})

    def test_missing_ambiguous_or_wrong_record(self):
        _,project,graph,_ = fixture(self,F.B)
        sid,_ = D._target(project)
        fields,sids = D.selection(graph,sid)
        by = graph[0]
        extra = deepcopy(by[sid])
        extra['id'] += '-duplicate'
        with self.assertRaises(ValueError):
            D._target(dict(project,stages=project['stages']+[extra]))
        with self.assertRaises(ValueError):
            D._target(dict(project,source=dict(origin='foreign')))
        edge = fields['reading']
        changed = deepcopy(graph)
        changed[5][sid][edge] = changed[4][sid].pop(edge)
        with self.assertRaises(ValueError):
            D.selection(changed,sid)
        with self.assertRaises(ValueError):
            D.selection(({k:v for k,v in by.items() if not k.startswith('src-'+I.T.PREFIX)},*graph[1:]),sid)

        base = descriptors(graph,sids)
        for fault in ('blocked','missing-scope','unsigned-root','source-pin','stale','reordered',
                      'guard-only','draft','wrong-output'):
            with self.subTest(fault=fault):
                rows,roster,records,source = deepcopy(base)
                if fault in ('blocked','missing-scope'):
                    if fault=='blocked':
                        next(r for r in rows if r['stage']==sid)['state'] = 'BLOCKED'
                    else:
                        roster['stages'].pop()
                    with self.assertRaises(ValueError):
                        D._roster(graph,sids,rows,roster)
                    continue
                roots = source['scope']['inputs']
                root = next(r for r in roots if r['id']==fields['metric_documents'][0])
                a = records[fields['metric_work']]
                if fault=='unsigned-root':
                    roots.remove(root)
                if fault=='source-pin':
                    root['sha256'] = '0'*64
                if fault=='stale':
                    records[fields['actor_binding']]['version'] += 1
                if fault=='reordered':
                    a['parents'].reverse()
                if fault=='guard-only':
                    a['guard_parents'].append(a['parents'].pop())
                if fault=='draft':
                    a['draft'] = True
                if fault=='wrong-output':
                    a['path'] = '.store/'+sid+'/inert/other.json'
                a['fp'] = record_fingerprint(a)
                with self.assertRaises(ValueError):
                    D._records(graph,sids,fields,records,source)


if __name__=='__main__':
    unittest.main(verbosity=2)
