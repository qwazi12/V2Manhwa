"""Unexecuted numeric layer requests only, with no media or actual reviews."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_cel_returns as D
from regress.source_fixture_helpers import pin
from studio import typed_layer_requests as T

P,PC = T.P,T.PC


def fixture():
    scene,jobs,picture = D.fixture()
    scene.update(props=[],scene='test')
    numeric = P.numeric_view(jobs)
    numeric['inputs']['plan'] = pin('picture','picture-plan')
    jobs = P.recipe(numeric,jobs['selected_inputs'],jobs['guard_inputs'])
    first = jobs['jobs'][0]
    actor,shot = first['actor'],first['shot']
    shots = [dict(id=shot,i=[0,20])]
    sheet = dict(shots=shots,drawings={actor:[]},rates={})
    layers = [dict(id='background',kind='background'),
              dict(id=first['layer'],kind='part',actor=actor,side=first['side'],part=first['part']),
              dict(id='weather',kind='effects')]
    picture.update(shots=shots,layers=layers,expected={},size=first['canvas'])
    q = dict(format='render-1',size=first['canvas'],id='test',rates={},layers=[v['id'] for v in layers])
    def ref(p):
        d = dict(p)
        d['fingerprint'] = d.pop('fp')
        return d
    q['inputs'] = {k:ref(jobs['inputs'][v]) for k,v in [('movement','motion'),('camera','camera'),
                                                       ('layerplan','plan'),('xsheet','xsheet')]}
    q['inputs']['designs'] = [ref(jobs['packs'][actor])]
    request = pin('req','renderrequest')
    props = dict(format=T.PR.RULES,profile=T.PR.request_profile(dict(render_mode='ordinary-prop')),inputs=dict(request=request),frames=[],
                 declarations=[],production_release=False,provider_authorized=False)
    for rate,frames in T.FR.clocks(scene).items():
        rows = [{k:f[k] for k in ('n','i','shot')} for f in frames]
        q['rates'][rate] = dict(fps=[int(rate),1],frames_n=len(rows),frames=rows)
        sheet['rates'][rate] = dict(q['rates'][rate],frames=[dict(f,show={actor:None}) for f in rows])
        picture['expected'][rate] = [dict(f,parts=[]) for f in rows]
        props['frames'].extend(dict(clock=f,base_order=q['layers'],ordinary_numeric_order=q['layers'],
                                     props=[],ordinary_holds=[],ordinary_deferred_auxiliary=[]) for f in frames)
    F = dict(movement=dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)]),
             camera=dict(samples={shot:[dict(i=j['i'],matrix=j['camera']) for j in jobs['jobs']]}),
             xsheet=sheet,layerplan=picture)
    # Hypothetical measured identities, never authorities or generated blanks.
    returned = [dict(job=j['id'],cel=pin('cel-'+str(j['i']),P.CEL_KIND),
                     measurements=dict(decoded_bgra_sha256=PC.digest(j['id']))) for j in jobs['jobs']]
    plates = [dict(asset=pin('view-'+str(j['i']),'plate'),catalog=pin('cat','background-plate-catalog'),
                   plate=dict(guide_shot=shot,guide_i=j['i'],size=q['size'],role='background-only',
                              actor_placeholders=False)) for j in jobs['jobs']]
    return scene,request,q,F,jobs,returned,pin('ret',P.RETURN_KIND),plates,props


class Tests(unittest.TestCase):
    def test_three_clocks_auxiliary_debt_and_resume(self):
        args = fixture()
        specs,debt = T.recipes(*args)
        self.assertEqual(len(specs),16)
        self.assertEqual(sum(len(s['uses']) for s in specs),22)
        self.assertEqual([v['kind'] for v in debt],['effects']*11)
        self.assertEqual([len(s['uses']) for s in specs if s['parents'][1]['id']=='cel-0'],[3])
        inputs = {p['id']:p['kind'] for spec in specs for p in spec['parents']}
        doc = dict(name='test',fps=[24,48,60],stages=[
            dict(id=k,department='layout',run=['{py}','studio/project_factory.py','fixture'],
                 makes=[dict(id=k,kind=v,path=k+'.json')],needs=[]) for k,v in inputs.items()])
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            def batch(p):
                graph = PC.project_structure(p,T.RUN.PL.POLICY,ROOT,home)
                return T._batch(p,home,graph,specs)
            result,requests,_ = batch(doc)
            self.assertEqual([r['params']['output_id'] for r in requests],[s['id'] for s in specs])
            self.assertEqual(batch(result),(result,[],[]))
            stale = deepcopy(result)
            stale['stages'][-1]['inputs'].reverse()
            with self.assertRaises(ValueError):
                batch(stale)
            same,requests,holds = T.after_props(None,result,home,PC.digest(result),[],None,None,None,{},None)
            self.assertEqual((same,requests),(result,[]))
            self.assertTrue(holds)

    def test_incomplete_or_foreign_scope(self):
        for change in [lambda x:x[0].update(props=['extra']),lambda x:x[5].pop(),
                       lambda x:x[7].pop(),lambda x:x[7][1]['plate'].update(guide_i=0),
                       lambda x:x[8]['frames'][0].update(props=[{}]),
                       lambda x:x[8]['frames'][0].update(ordinary_holds=['held']),
                       lambda x:x[8]['frames'].reverse(),lambda x:x[2]['rates']['48']['frames'].pop(),
                       lambda x:x[8]['frames'][1].update(base_order=['foreign'])]:
            args = fixture()
            change(args)
            with self.assertRaises(ValueError):
                T.recipes(*args)

    def test_exact_measured_hash_only(self):
        job,cel = fixture()[4]['jobs'][0],pin('inert',P.CEL_KIND)
        details = dict(scope=T.CQ.digest(T.CQ.scope(job)),finding=dict(rule='test',verdict='PASS'),
                       actual_decoded=PC.digest('test-only'))
        row = dict(rule='CELV-04',unit_id=job['id']+'/test',verdict='PASS',
                   evidence=dict(kind='measured',artifact=cel['id'],version=1,fingerprint=cel['fp'],sha256=cel['sha256']),
                   visual_scope=details,visual_scope_sha256=P.CEL.digest(details))
        self.assertEqual(T._decoded(job,cel,[row]),details['actual_decoded'])
        uncertain = dict(details,finding=dict(rule='test',verdict='NEEDS REVIEW'))
        for values in [[],[dict(row,evidence=dict(row['evidence'],kind='proxy'))],
                       [dict(row,visual_scope=uncertain,visual_scope_sha256=P.CEL.digest(uncertain))],
                       [dict(row,verdict='FAIL')],[dict(row,unit_id='foreign')],
                       [dict(row,visual_scope=dict(details,actual_decoded=PC.digest('changed')))]]:
            with self.assertRaises(ValueError):
                T._decoded(job,cel,values)


if __name__=='__main__':
    unittest.main()
