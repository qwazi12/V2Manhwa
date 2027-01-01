"""Scope and receipt checks plus a code-only runner refusal before any file read."""
from pathlib import Path
import sys
import unittest
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from regress import character_raster_scope as F
from studio import character_raster_scope as CRS, production_contract as PC
from studio import production_launch as L


class ActorInventory(unittest.TestCase):
    def test_partial_contract_cannot_request_replay(self):
        p,s=F.fixture()
        result=F.report(p,s)
        self.assertTrue(CRS.needs_replay(result))
        with self.assertRaises(PC.ContractError):
            CRS._roster(p,s,result)
        raw=PC.canon(p)
        frozen=PC.canon(dict(s,project_sha256=PC.sha(raw)))
        with self.assertRaises(PC.ContractError):
            CRS.frontier(raw,frozen,PC.sha(frozen),p,ROOT,ROOT,F.RUN.PL.POLICY,F.GS.ROUTES,
                         dict(project_sha256=PC.sha(raw),stages=[]))

    def test_only_unresolved_chapter_identity_can_request_live_checks(self):
        p,s=F.fixture()
        s['source_mode']='chapter-package'
        wanted={st['id'] for st in p['stages'] for o in st.get('makes',[]) if o['kind'] in CRS.NC.ART_DRAW_KINDS}
        pending=[dict(code='FOREIGN_CHARACTER_SCOPE',role=k,stage=i,detail=CRS.CHAPTER_REQUIRED)
                 for k,v in s['bindings'].items() for i in v if i in wanted]
        report=dict(holds=[],structural_faults=pending)
        self.assertEqual(CRS._roster(p,s,report),wanted)
        for bad in (pending[:-1],pending+pending[:1],pending+[dict(pending[0],code='MISSING_ROLE')],
                    [dict(q,detail='wrong declared producer') for q in pending]):
            with self.assertRaises(PC.ContractError):
                CRS._roster(p,s,dict(report,structural_faults=bad))
        other=deepcopy(p)
        other['stages'].append(dict(id='extra',makes=[dict(kind=next(iter(CRS.NC.ART_DRAW_KINDS)))]))
        with self.assertRaises(PC.ContractError):
            CRS._roster(other,s,report)

    def test_replay_receipt_is_never_a_launch_or_blank_approval(self):
        st=dict(stage='work',state='CURRENT',draft=False,attempts=0,why=[])
        src=dict(st,stage='root',state='REGISTERED')
        expected={'root','work'}
        rep=dict(character_inventory_replay=True,blank_inventory_replay=False,frontier_complete=True,
                 producer_invoked=False,released=None,release=dict(blocked=True,source_authorised=True,
                 problems=[]),stages=[src,st])
        self.assertIsNone(CRS.require_replayed(rep,3,expected))
        for patch in (dict(character_inventory_replay=False),dict(blank_inventory_replay=True),
                      dict(producer_invoked=True),dict(frontier_complete=False),dict(released='wrong'),
                      dict(release=dict(rep['release'],blocked=False)),dict(stages=[src,src]),
                      dict(stages=[src]),dict(stages=[src,st,st]),dict(stages=[src,dict(st,draft=True)]),
                      dict(stages=[src,dict(st,state='FAILED')]),dict(stages=[src,dict(st,attempts=1)])):
            with self.assertRaises(PC.ContractError):
                CRS.require_replayed(dict(rep,**patch),3,expected)
        with self.assertRaises(PC.ContractError):
            CRS.require_replayed(rep,0,expected)

    def test_real_runner_denies_code_only_replay_before_project_read(self):
        report,status=L.R.run(ROOT/'absent-character-scope.json',quiet=True,
                              _character_inventory_scope=(b'{}', PC.sha(b'{}')))
        self.assertEqual(status,3)
        self.assertEqual(report['stages'],[])
        self.assertEqual(report['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
        self.assertIn('exclusive inventory replay',report['release']['problems'][0]['detail'])
        self.assertIsNone(report['released'])


if __name__=='__main__':
    unittest.main(verbosity=2)
