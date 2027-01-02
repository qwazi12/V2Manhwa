"""Unsigned, inert declarations for a present actor and a nonzero shadow.

The prospective shadow pair and frame record are test-only stand-ins. The
production recipe and independent empty-baseline checks both remain blocked.
No signed evidence, media files, pixel arrays or execution.
"""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_calibrated_path as C, typed_single_candidate as B
from regress.typed_scene_record_link import inert
from regress.source_fixture_helpers import pin
from studio import typed_scene_record_requests as R

AUX,graph,PC,O,V = C.AUX,C.graph,C.PC,C.O,C.V
TC,L,FP,FR = B.T,B.T.L,V.FP,V.FR
PM,SB,DG = FP.PM,V.SB,FR.DG


def shadow_inputs(test,home):
    p,a,_,refs,frames,visibility = C.fixture(test,home)
    # Construct a fresh initial roster. No extra source may follow the hold.
    source,scope,orders,*_ = B.fixture(home)
    inputs = [s for s in source['stages'] if s['id'].startswith(TC.PREFIX)]
    test.assertEqual(len(inputs),len(TC.ROOTS))
    p = dict(p,stages=inputs+p['stages'])
    test.assertEqual(orders,dict(scenes=[a['scene']],profile=a['profile']))
    g = graph(p,home)
    pins = dict(a['pins'])
    for items in g[1].values():
        for o in items:
            pins.setdefault(o['id'],pin(o['id'],o['kind'],o.get('hash',PC.digest(['INERT',o]))))
    metrics,_,found,holds = C.R._orders(g,**a)
    test.assertEqual((found,holds),(refs,[]))
    z = a['z']
    held = O.held_shadow_plan(p,home,g,z,a['scene'],a['profile'],a['package'],
                             metrics,refs,a['groups'],a['designs'],a['F'],pins)
    test.assertEqual(held['status'],'HELD')
    test.assertIs(held['paint_authorized'],False)
    # Stand-ins carry this exact depth and visibility ancestry. They have no
    # recipe worker, approval or shadow measurements and must fail live replay.
    proofs = {k:q['id'] for k,q in zip(frames,visibility[1::2],strict=True)}
    owners,_ = O._owners(g)
    rq = z['render_request']
    specs = list(a['specs'])
    rasters = []
    for key,b in zip(sorted(a['groups']),held['bindings'],strict=True):
        layer,uses = a['groups'][key]
        design,d = a['designs'][key]
        test.assertEqual(b['design_scope_sha256'],PC.digest([pins[design],d,layer]))
        needs = [owners[rq],owners[design]]
        for u,row in zip(uses,b['uses'],strict=True):
            k = int(u['rate']),u['shot'],u['i']
            depth,proof = frames[k][1],proofs[k]
            test.assertEqual(row['occlusion_pin_sha256'],PC.digest(pins[depth]))
            test.assertEqual(row['visibility_pin_sha256'],PC.digest(pins[proof]))
            needs.extend([owners[depth],owners[proof]])
        tag = PC.digest(b)[:30]
        ri = inert(p,'inert-recipe-'+tag,AUX.OA.RECIPE,*needs)
        pi = inert(p,'inert-paint-'+tag,AUX.OA.PAINT,owners[rq],ri)
        owners[ri],owners[pi] = ri,pi
        s = dict(kind='shadow',auxiliary_recipe=pin(ri,AUX.OA.RECIPE,PC.digest(b)),
                 auxiliary_paint=pin(pi,AUX.OA.PAINT,PC.digest(['INERT',b])),
                 decoded_bgra_sha256=PC.digest(['INERT NO BYTES',tag]))
        spec = L.NW.spec(pins[rq],dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=s),uses)
        specs.append(spec)
        rasters.append(AUX._request('raster',[rq,ri,pi],owners,spec['id']))
    p = DG.extend(p,rasters,home)['project']
    g = graph(p,home)
    scope['auxiliary'] = list(g[0])
    with test.assertRaises(ValueError):
        AUX.raster_stages(g,scope)
    row, = scope[L.T.R.TP.FIELD]
    ledger = L.request(p,home,g,row,a['scene'],a['profile'],a['roles'],z,specs)
    test.assertEqual(ledger['inputs'][4:],sorted(s['id'] for s in specs))
    with test.assertRaises(ValueError):
        L.request(p,home,g,row,a['scene'],a['profile'],a['roles'],z,specs[:-1])
    saved,pending,held = L.after_auxiliary(None,p,home,PC.digest(p),[],g,scope,orders,
                                          a['roles'],z,{},a['F'],specs)
    test.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-ledger'))
    p = DG.extend(p,[ledger],home)['project']
    qs,n,missing,roots = B.orders(home,p,scope,orders,a['roles'],z,ledger['id'],specs)
    test.assertEqual((n,missing,[q['mode'] for q in qs]),(0,[],list(TC.CHECKS)))
    p = DG.extend(p,qs,home)['project']
    fg = FR._graph(p,home)
    for i,(_,o) in fg[1].items():
        pins.setdefault(i,pin(i,o['kind'],PC.digest(['TEST ONLY',o])))
    records = {i:dict(v,draft=False) for i,v in pins.items()}
    ids,_ = FR._parents(fg,z,None,pins[roots[TC.VISIBLE]],pins,records,typed_scene=a['scene'])
    test.assertEqual((ids[4],ids[6]),(ledger['id'],qs[3]['id']))
    return p,a,specs,pins,ids,orders


def fixture(test,home):
    p,a,specs,pins,ids,orders = shadow_inputs(test,home)
    scene,z = a['scene'],a['z']
    frames = [f for group in FR.clocks(scene).values() for f in group]
    order, = [r for r in scene['orders'] if r['role']==SB.ACQ]
    p,_,outputs = FR._declare(p,home,order,ids,frames)
    saved,pending,held = FP.after_acquisitions(None,p,home,PC.digest(p),[],graph(p,home),
                                               {},orders,a['roles'],z,ids,frames,outputs)
    test.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-frame-proof'))
    records = {}
    actor, = scene['actors']
    for ai,f in zip(outputs,frames,strict=True):
        layers = [(u['layer'],s) for s in specs for u in s['uses']
                  if all(u[k]==f[k] for k in f)]
        test.assertEqual([s['recipe']['source']['kind'] for _,s in layers],
                         ['background','part','shadow'])
        (bg,plate),(part,_),(shadow,_) = layers
        src = plate['recipe']['source']
        asset,catalog = src['plate'],src['catalog']
        logical = {bg:dict(kind='background',source=SB.NL.pin(asset),catalog=SB.NL.pin(catalog)),
                   part:dict(kind='part',actor=actor,side='C',part=part),
                   shadow:dict(kind='shadow',actor=actor)}
        view = dict(f,logical=logical)
        doc = dict(clock=V._clock(f),canvas=[16,9],candidate=pins[ids[6]],prop_complete=pins[ids[7]],
                   expected=dict(parts=[dict(id=part,state='visible')]),associated={part:'INERT'},
                   authority='TEST ONLY NO OBSERVATION',production_release=False)
        plate_info = dict(guide_shot=f['shot'],guide_i=f['i'],role='background-only',
                          actor_placeholders=False,size=doc['canvas'],surfaces=[])
        ledger_row = dict(clock=f,layers=[dict(id=k,raster=s['id'],measurement=dict(all_zero=False))
                                          for k,s in layers])
        context = dict(context=dict(req=dict(frames=[dict(clock=f,props=[])])))
        with test.assertRaisesRegex(PM.PC.Hold,'nonzero retained'):
            PM.empty_plate_scope(doc,context,view,asset,catalog,plate_info,ledger_row)
        # Prospective mask inputs only. Never qualify the plain background,
        # omit the shadow or change its measurement to transparent.
        records[ai] = doc,view,[part],[part],asset['id'],catalog['id']
    p,qs,_ = FP.declarations(p,home,graph(p,home),scene,ids,frames,outputs,records)
    test.assertEqual([q['mode'] for q in qs],[*PM.MODES,SB.FRAME]*len(frames))
    for ai,plate in zip(outputs,qs[3::5],strict=True):
        test.assertEqual(plate['inputs'],[ai,ids[6],*records[ai][-2:]])
    g = graph(p,home)
    proofs = V.proofs(g,scene,ids,frames,outputs)
    # Same structural inputs as typed_single_clip's synthetic one-scene source.
    src = {'plan':z['plan'],'stage':z['stage'],'shots':'cuts','audio-intent':'src-audio-intent',
           'skeleton@'+actor:'rig','asset-pack@'+actor:z['packs'][0]}
    groups = V.batches(g,scene,a['profile'],ids,frames,proofs,src)
    for group in groups:
        p,pending,_ = V.replay(p,home,graph(p,home),groups)
        test.assertEqual(pending,group)
    g = graph(p,home)
    visual = R._visual(g,scene,ids,frames,outputs,src['shots'])
    test.assertEqual(list(visual['clips']),['24','48','60'])
    test.assertEqual(visual['proofs'],proofs)
    saved,pending,held = R.after_rendered(None,p,home,PC.digest(p),[],g,{},orders,
                                          a['roles'],z,ids,frames,outputs)
    test.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-scene-record'))
    return p,scene,ids,frames,outputs,visual


class Tests(unittest.TestCase):
    def test_present_shadow_stays_nonzero_before_prospective_masks(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            p,scene,ids,frames,outputs,visual = fixture(self,home)
            self.assertEqual([f['rate'] for f in frames],['24']*2+['48']*4+['60']*5)
            bad = next(st for st in p['stages'] if st['id']==visual['rendered'])
            i = bad['inputs'].index(visual['proofs'][0])
            bad['inputs'][i:i+2] = bad['inputs'][i:i+2][::-1]
            with self.assertRaises(ValueError):
                R._visual(graph(p,home),scene,ids,frames,outputs,'cuts')
            self.assertFalse(list(home.iterdir()))


if __name__=='__main__':
    unittest.main()
