"""Inert typed environment roles. No tool execution, artwork or approvals."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import chapter_environment_returns as F
from studio import typed_plate_requests as T

E,PC = T.E,T.PC


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        # Reuse the two-frame metadata-only scope. Supply no source props,
        # plate bytes, provider data, signatures or actual observations.
        f = self.f = F.EnvironmentReturns()
        f.home = self.home
        f.load(dict(F.order('local',0,1),props=[]))
        f.work.update(jobs=f.work['jobs'][:1],prop_role_roster=[],uses_n=11)
        slot, = [s for s in f.doc['stages'] if s['id']=='source']
        slot['makes'][0]['kind'] = 'story-source'
        f.pins['source'] = F.pin('source','story-source')
        f.work['jobs'][0]['scope']['source_refs'] = [f.pins['analysis'],f.pins['source']]
        F.seal(f.work)

    def test_exact_tool_purpose_and_resume(self):
        f = self.f
        source = [s for s in f.doc['stages'] if 'files' in s]
        for stage in source:
            path = Path(stage['files'][0])
            path.write_text('inert role only '+stage['id'],encoding='utf8')
            stage['assets'][str(path)]['sha256'] = F.W.sha(path.read_bytes())
        project = dict(f.doc,source=dict(origin=T.PTI.ORIGIN),character_order_scope={})
        def graph(p):
            return PC.project_structure(p,T.RUN.PL.POLICY,ROOT,self.home)
        bindings = {key+'-input':[T.PTI.ROOTS[key]] for key in T.PTI.environment_roles().values()}
        scope = dict(bindings=bindings)
        tools,known,q = T._tools(project,self.home,graph(project),scope)
        self.assertEqual(list(tools.values()),f.tools)
        self.assertEqual((known,len(q)),([],4))
        checked = E.DG.extend(project,q,self.home)['project']
        for request in q:
            bindings[request['params']['role']] = [request['id']]
        self.assertEqual(T._tools(checked,self.home,graph(checked),scope),
                         (tools,[r['id'] for r in q],[]))
        b = E._Batch(checked,self.home)
        i = b.add(E.NEI.REQUEST,['work',*tools.values()])
        self.assertEqual([r['id'] for r in b.pending],[i])
        self.assertEqual(set(b.finish()['stages'][-1]['guard_inputs']),{r['id'] for r in q})
        bindings.pop(next(iter(bindings)))
        with self.assertRaises(ValueError):
            T._tools(checked,self.home,graph(checked),scope)

    def test_all_rate_background_replay(self):
        f = self.f
        f.prepare()
        doc,q,roles = f.propose()
        g = E.FR._graph(doc,self.home)
        by,owners,selected,_ = g
        self.assertEqual([r['mode'] for r in q[-3:]],[E.EAR.CATALOG,E.BG.PLAN,E.BG.OBS])
        self.assertEqual(f.propose(doc),(doc,[],roles))
        for i,(_,o) in owners.items():
            f.pins.setdefault(i,F.pin(i,o['kind'],PC.digest(o['kind'])))
        plates = []
        job, = f.work['jobs']
        for i in roles['background_plates']:
            sid,_ = owners[i]
            ref, = [k for k,(_,v) in selected[sid].items() if v['kind']==E.EAR.OBS]
            use = by[sid]['makes'][0]['use']
            plates.append(dict(use=use,scope=job['scope'],uses=job['uses'],shot=use['shot'],i=use['i'],
                               plate=f.pins[i],observation=f.pins[ref]))
        rows = E.BG.roster(f.work,plates)
        self.assertEqual([r['i'] for r in rows],[0,4,5,8,10,12,15,16])
        inputs = {owners[i][1]['kind']:f.pins[i] for i in q[-2]['inputs']}
        plan = dict(format=E.BG.PLAN+'-1',inputs=inputs,rows=rows,rates=['24','48','60'],
                    authority='EXACT_CURRENT_SOURCE_VIEW_ROSTER_NO_FINAL_FILM_AUTHORITY')
        frames = [dict(use=u,plate=r['plate'],observation=r['observation'],known=64*48,unknown=0,surface_ids=[],
                       rgba_sha256=PC.digest('inert measurement')) for r in rows for u in r['uses']]
        from world import set_landmark_continuity as landmarks
        summary = landmarks.sequence_summary([(f['use'],[],{}) for f in frames])
        obs = dict(format=E.BG.OBS+'-2',inputs=inputs,frames=frames,rates=plan['rates'],landmark_continuity=summary,
                   plan=f.pins[roles['background_requests']],production_release=False,
                   authority='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE')
        def check(result):
            T.coverage(g,f.z,f.scene,f.work,roles,f.pins,plan,result)
        check(obs)
        for rate in plan['rates']:
            pos = next(n for n,r in enumerate(frames) if r['use']['rate']==rate)
            for fault in ('removed','repeated','swapped','unknown','stale','cropped','no-landmarks'):
                bad = deepcopy(obs)
                values = bad['frames']
                if fault=='removed':
                    values.pop(pos)
                elif fault=='repeated':
                    values.append(values[pos])
                elif fault=='swapped':
                    values[pos],values[-1] = values[-1],values[pos]
                elif fault=='unknown':
                    values[pos]['unknown'] = 1
                elif fault=='cropped':
                    values[pos]['known'] -= 1
                elif fault=='no-landmarks':
                    del bad['landmark_continuity']['rates'][rate]
                else:
                    values[pos]['plate']['version'] += 1
                with self.subTest(rate=rate,fault=fault),self.assertRaises(ValueError):
                    check(bad)
        stopped,requests,holds = T.after_layout(None,doc,self.home,PC.digest(doc),[],None,None,None)
        self.assertEqual((stopped,requests),(doc,[]))
        self.assertIn('Signed',holds[0]['reason'])


if __name__=='__main__':
    unittest.main(verbosity=2)
