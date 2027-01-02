"""One original story's declarations, through its own record and visual orders.

The prepared story is unsigned. Inert physical inputs below model graph
edges only. No witness, approval, artwork, mask or playback is produced.
"""
from collections import Counter, defaultdict
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from regress import design_work_inputs as inputs, typed_single_composite as B
from regress.source_fixture_helpers import pin
from studio import typed_global_visual_requests as G, typed_final_requests as F
from studio import typed_light_requests as L, typed_render_requests as T
from studio import typed_layer_requests as TL, typed_candidate_requests as TC

R,E,graph = G.SR,L.B.E,B.G
V,SB,DG = R.V,R.SB,R.S.DG


def inert(project,i,kind,*needs):
    """Symbolic output only, never registered as a receipt or executed."""
    project['stages'].append(dict(id=i,department='layout',needs=list(needs),
        run=['{py}','studio/project_factory.py','fixture'],
        makes=[dict(id=i,kind=kind,path=i+'.json')]))
    return i


def _pin(i,kind,source_hash=None):
    return pin(i,kind,source_hash or G.PC.digest(['TEST_ONLY',i,kind]))


def prepared(test):
    # Add only inert JSON to the fixture's initial entry. Original hashes
    # must survive the full actor setup and relocation. No executable exists.
    original = inputs.entry
    def entry(home,*args,**kwargs):
        spec,other = original(home,*args,**kwargs)
        spec['factory'][TC.FIELD] = {k:B.S.F.ref(home,'inert-'+k+'.json',
            dict(inert=True,role=k,authorized=False)) for k in TC.ROOTS}
        return spec,other
    with patch.object(inputs,'entry',entry):
        home,p,scope,orders,batches,jobs,picture = B.fixture(test)
    row, = scope[G.TP.FIELD]
    p,_,waiting = B.T.batch(p,home,graph(p,home),scope,orders,batches,jobs,picture)
    test.assertTrue(waiting)
    scope = B.S.W.repin(p,scope)
    z,scene = L.B._layout(p,home,graph(p,home),scope,orders)
    test.assertEqual(scene['scene'],row['scene'])
    test.assertEqual(orders['profile']['rates'],[24,48,60])
    # Establish the live stop before introducing unsigned physical inputs.
    saved,pending,held = R.after_rendered(None,p,home,G.PC.digest(p),[],graph(p,home),
                                           scope,orders,{},z,[],[],[])
    test.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-scene-record'))

    sound_orders,sound = R.S._mix_requests(p,home,graph(p,home),row)
    p = DG.extend(p,sound_orders,home)['project']
    frames = [f for group in V.FR.clocks(scene).values() for f in group]
    plates = {tick:inert(p,'inert-plate-'+str(tick),'plate')
              for tick in sorted({f['i'] for f in frames})}
    catalog = inert(p,'inert-catalog','background-plate-catalog',*plates.values())
    batch = E._Batch(p,home)
    background = [*(z[k] for k in E.GEO),catalog,z['environment_art_work']]
    views = batch.add(E.BG.PLAN,background)
    observed = batch.add(E.BG.OBS,[*background,views])
    roles = dict(background_catalog=catalog,background_requests=views,background_observation=observed,environment_props=[])
    p = batch.finish()

    g = graph(p,home)
    geometry = G.TP._geometry(row,g,scope['bindings'])
    perf,reaction = T.T._orders(g,row,scene,orders['profile'],geometry)
    p = DG.extend(p,[perf,reaction],home)['project']
    g = graph(p,home)
    request,guards = T.request(g,row,scene,orders['profile'],roles,perf['id'],reaction['id'])
    p = DG.extend(p,[request],home)['project']
    roles['render_request'] = request['id']
    batch = E._Batch(p,home)
    sid,artifact = batch.guards[request['id']][observed]
    test.assertEqual(artifact['kind'],R.CSCO.TYPED_PROP['background_observation'])
    test.assertEqual(R.RUN.coordinator_mode(batch.by[sid]),E.BG.OBS)
    test.assertEqual(L._render_guard(batch,row,z,roles,graph(p,home),B.S.W.repin(p,scope)),
                     (request['id'],request['id'],observed))
    z,_ = L._orders(batch,row,z)
    p = batch.finish()
    # Recover the exact outputs selected by the native order, including
    # the original pack and all guards. Do not invent a second local scene.
    from studio import typed_prop_render_requests as PR
    prop,z = PR._orders(graph(p,home),row,scene,orders['profile'],roles,
                        dict(z,render_request=request['id']))
    test.assertEqual([z[k] for k in PR.KEYS],[q['id'] for q in prop])
    test.assertEqual(prop[-1]['inputs'],[request['id'],prop[0]['id'],prop[1]['id']])
    p = DG.extend(p,prop,home)['project']
    test.assertEqual((z['xsheet'],z['packs']),(request['inputs'][2],request['inputs'][4:]))
    test.assertEqual((z['cel_returns'],z['state_join'],z['native_obligation_intent']),
                     (guards[1],guards[3],guards[4]))
    test.assertEqual(request['inputs'][:2],[row['motion'],row['camera']])
    test.assertEqual(request['inputs'][3],z['picture'])
    test.assertEqual(guards[2],observed)
    return home,p,scope,orders,row,z,roles,sound,frames,plates,catalog,jobs,picture


def _layers(test,g,scene,z,frames,plates,catalog,jobs,picture):
    """Declare exactly a plate and the fixture's single absent part per exposure."""
    jid, = [o['id'] for items in g[1].values() for o in items if o['kind']==B.P.JOB_KIND]
    found = B.R.selection(g,jid,B.R.coverage(scene,jobs,picture))
    test.assertEqual(found['returns'],z['cel_returns'])
    request = _pin(z['render_request'],'renderrequest')
    uses = defaultdict(list)
    for f in frames:
        uses[f['i']].append(dict(f,layer='background',drawn_i=None))
    test.assertEqual(set(uses),set(plates))
    specs = []
    for tick,i in plates.items():
        source = dict(kind='background',plate=_pin(i,'plate'),
                      catalog=_pin(catalog,'background-plate-catalog'))
        recipe = dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=source)
        specs.append(TL.NW.spec(request,recipe,uses[tick]))
    for j in jobs['jobs']:
        test.assertEqual((j['disposition'],j['state'],j['drawn_i']),('TRANSPARENT_ONLY','absent',None))
        # Symbolic recipe identity only. No decode, witness or actual return.
        source = dict(kind='part',cel=_pin(found['cels'][j['id']],B.P.CEL_KIND),
                      return_set=_pin(found['returns'],B.P.RETURN_KIND),job=j['id'],
                      decoded_bgra_sha256=G.PC.digest(['TEST_ONLY',j['id']]))
        recipe = dict(operation='COPY_FULL_CANVAS_RGBA',source=source)
        draws = [dict(rate=u['rate'],n=u['frame'],i=u['i'],shot=u['shot'],
                      layer=j['layer'],drawn_i=j['drawn_i']) for u in j['uses']]
        specs.append(TL.NW.spec(request,recipe,draws))
    part, = {j['layer'] for j in jobs['jobs']}
    test.assertNotEqual(part,'background')
    expected = Counter((f['rate'],f['n'],f['i'],f['shot'],kind,layer)
                       for f in frames for kind,layer in (('background','background'),('part',part)))
    actual = Counter((u['rate'],u['n'],u['i'],u['shot'],s['recipe']['source']['kind'],u['layer'])
                     for s in specs for u in s['uses'])
    test.assertEqual(len(expected),2*len(frames))
    test.assertEqual(actual,expected)
    return sorted(specs,key=lambda s:s['recipe_id'])


def _candidate(test,h,p,scope,orders,row,z,roles,specs):
    scene, = orders['scenes']
    p,rasters,_ = TL._batch(p,h,graph(p,h),specs)
    test.assertEqual([q['params']['output_id'] for q in rasters],[s['id'] for s in specs])
    req = TC.L.request(p,h,graph(p,h),row,scene,orders['profile'],roles,z,specs)
    ledger = req['id']
    test.assertEqual(req['inputs'],[z[k] for k in ('render_request','prop_raster_requests',
                     'prop_render_work','prop_layer_scope')]+sorted(s['id'] for s in specs))
    p = DG.extend(p,[req],h)['project']
    scope = B.S.W.repin(p,scope)
    g = graph(p,h)
    saved,pending,held = TC.after_ledger(None,p,h,G.PC.digest(p),[],g,scope,orders,roles,z,ledger,specs)
    test.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-candidate'))
    test.assertIn('signed',held[0]['reason'].lower())

    # Only the static graph follows the hold. No candidate worker is authorized.
    qs,n,missing,roots = TC._orders(p,h,g,scope,orders,roles,z,ledger,specs)
    test.assertEqual((n,missing,set(roots)),(0,[],set(TC.ROOTS)))
    test.assertEqual([q['mode'] for q in qs],list(TC.CHECKS))
    _,force,backend,candidate,readback,done = qs
    raster = z['prop_raster_requests']
    test.assertEqual(backend['inputs'][-2:],[roots[TC.EXE],roots[TC.RUNTIME]])
    test.assertEqual(readback['inputs'][-1],roots[TC.VISIBLE])
    test.assertEqual(done['inputs'],[candidate['id'],raster,force['id'],ledger,
                                    readback['id'],roots[TC.PA.CAP]])
    p = DG.extend(p,qs,h)['project']
    fg = V.FR._graph(p,h)
    pins = {i:_pin(i,o['kind'],o.get('hash')) for i,(_,o) in fg[1].items()}
    records = {i:dict(pins[i],draft=bool(fg[0][s].get('diagnostic'))) for i,(s,_) in fg[1].items()}
    cap = roots[TC.VISIBLE]
    ids,_ = V.FR._parents(fg,z,None,pins[cap],pins,records,typed_scene=scene)
    test.assertEqual(ids,[z['render_request'],z['motion'],z['camera'],z['picture'],ledger,
                          raster,candidate['id'],done['id'],cap])
    with test.assertRaises(ValueError):
        V.FR._parents(fg,z,None,pins[roots[TC.PA.CAP]],pins,records,typed_scene=scene)
    return p,ids


def fixture(test):
    h,p,scope,orders,row,z,roles,sound,frames,plates,catalog,jobs,picture = prepared(test)
    scene, = orders['scenes']
    specs = _layers(test,graph(p,h),scene,z,frames,plates,catalog,jobs,picture)
    p,ids = _candidate(test,h,p,scope,orders,row,z,roles,specs)
    candidate,complete = ids[6:8]
    order, = [q for q in scene['orders'] if q['role']==SB.ACQ]
    p,_,outputs = V.FR._declare(p,h,order,ids,frames)
    # The existing drawing fixture has one absent part. The symbolic
    # acquisition has no visible regions and still owes a plate per frame.
    records = {}
    for i,f in zip(outputs,frames):
        d = dict(clock=V._clock(f),candidate=_pin(candidate,SB.PP.CANDIDATE),
                 prop_complete=_pin(complete,SB.OPA.ALL),expected=dict(parts=[]),associated={})
        records[i] = d,{},[],[],plates[f['i']],catalog
    p,_,_ = V.FP.declarations(p,h,graph(p,h),scene,ids,frames,outputs,records)
    g = graph(p,h)
    proofs = V.proofs(g,scene,ids,frames,outputs)
    sources = V._sources(g,scope,row,z)
    groups = V.batches(g,scene,orders['profile'],ids,frames,proofs,sources)
    clips,actors = groups[:2]
    test.assertEqual([q['params']['fps'] for q in clips],[24,48,60])
    test.assertEqual([q['params']['clock'] for q in actors],[V._clock(f) for f in frames])
    p = DG.extend(p,[q for group in groups for q in group],h)['project']
    g = graph(p,h)
    local = R._local(g,scope,row,z,roles,sound)
    visual = R._visual(g,scene,ids,frames,outputs,local['shot_plan'])
    _,owners,selected,guards = V.FR._graph(p,h)
    q,local = R._request(owners,selected,guards,local,visual)
    p = DG.extend(p,[q],h)['project']
    test.assertEqual(p['stages'][-1]['id'],local['scene_completion'])
    test.assertEqual(local['clips'],{str(r):c['id'] for r,c in zip(G.CV.RATES,clips)})
    return h,p,row,local,sound


class Tests(unittest.TestCase):
    def test_one_source_scene_record_to_global_visual_and_playback_orders(self):
        h,p,row,local,sound = fixture(self)
        g = graph(p,h)
        from regress.typed_scene_link import review_checks
        proposals,visual,pending,ordered,bound,existing = review_checks(self,h,p,row,local,sound)
        clips = [local['clips'][str(r)] for r in G.CV.RATES]
        admission = proposals[0]
        self.assertEqual(admission['inputs'],[row['metric_work'],row['plan'],row['motion'],
            row['camera'],local['shot_plan'],local['native_obligation_intent'],local['rendered'],*clips])
        self.assertEqual(admission['id'],visual['visual_admission'])
        for n,rate in enumerate(G.CV.RATES):
            clip,master,review = proposals[1+n*3:4+n*3]
            self.assertEqual(clip['inputs'],[admission['id'],clips[n]])
            self.assertEqual(review['inputs'],[admission['id'],clip['id'],master['id']])
            self.assertEqual([q['params']['fps'] for q in (clip,master,review)],[rate]*3)
        for changed in ([clips[1],clips[0],clips[2]],clips[:-1],[clips[0]]*3):
            bad = dict(local,clips=dict(zip(map(str,G.CV.RATES),changed)))
            with self.assertRaises(ValueError):
                G.orders_for(g,row,bad)
        with self.assertRaises(ValueError):
            G.orders_for(g,dict(row,metric_work=sound['global_roles']['audio_master']),local)
        # Static planning only. Signed continuation must not return even
        # the admission order without the actual record and sound witnesses.
        saved,unsigned,held = G.after_record(None,p,h,G.PC.digest(p),[],g,
                                             {},{},{},{},[],[],[],local,sound)
        self.assertEqual((saved,unsigned),(p,[]))
        self.assertTrue(held)
        self.assertEqual((existing,list(ordered)),([],[24,48,60]))
        self.assertEqual([q['mode'] for q in pending],[*F.M.MODES,F.F.REVIEW]*3+[F.F.COMPLETE])
        self.assertTrue(bound['owner_release_required'])
        self.assertIs(bound['production_release'],False)


if __name__ == '__main__':
    unittest.main()
