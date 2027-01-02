"""Metadata declarations only, including readback by continue-scene and RUN.load.

The inert actor graph names private worker outputs. No such files are made
or read, no media worker runs and no signing or approvals take place.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import design_work_inputs as D, stage_one_coverage as S
from regress.source_fixture_helpers import pin
from studio import typed_metric_requests as T, character_stage_requests as CSR, typed_pose_intake as I
from regress import typed_metric_integrity as MI

F, W, A, SAS, SI, RUN = S.F, S.F.W, T.A, T.SAS, T.SI, T.RUN
LAYER = 'articulation-pose-layer'
MASK = 'articulation-renderer-mask'


def fixture(test, home, scenes, *, derived=False):
    spec, _ = F.fixture(home, scenes)
    if scenes == F.B:
        S.add_action(home, spec)
    spec, _ = D.entry(home, given=spec)
    report, args = F.Tests.prepare(test, home, spec)
    _, project, _ = F.APP.prepared(*args)
    character_work = CSR._current(F.load(report['outputs']['production-scope.json']),project['character_order_scope'])
    _, out, *_ = T.PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    owners, pins = {}, {}
    for sid, items in out.items():
        for o in items:
            i = o['id']
            owners[i] = sid
            pins[i] = pin(i,o['kind'],o.get('hash') or W.sha(i.encode()))

    def envelope(i, value):
        raw = W.canon(value)+b'\n'
        pins[i] = pin(i,pins[i]['kind'],W.sha(raw))
        return dict(pin=deepcopy(pins[i]),raw=raw)

    pair = spec['reader_pair']
    text = Path(spec['source']['ref']['path']).read_text(encoding='utf8')
    reading = F.RD.compare(text, [Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                           F.load(pair['register']), review=F.load(spec['reading_review']))['reading']
    src = F.story.text_source(text,'typed story')
    raw = out['src-story'][0]['id']
    choice = out['src-scene-design-choices'][0]['id']
    scope = SAS.source_scope(src,reading,pins[raw]['sha256'])
    common = dict(source=pins[raw], normalized=envelope('story-source',src)['pin'],
                  reading=envelope('story-reading',reading)['pin'], source_event='inert-event',
                  source_artwork=False, provider_authorized=False, art_approved=False,
                  metric_calibrated=False, production_release=False)
    authority = dict(format=SAS.SOURCE_RULE,source_scope=scope,authority=(
        'ORIGINAL_TYPED_MULTISCENE_SOURCE_IDENTITY_AUTHORITY_ONLY' if SAS.SA.requires_scene_assembly(reading)
        else 'ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY'), **common)
    packet = dict(source_authority=envelope(SAS.SOURCE,authority), adoptions=[])
    work = dict(format=SAS.WORK_RULE,source_authority=pins[SAS.SOURCE],jobs=SAS.design_jobs(scope),
                authority='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION', **common)
    packet['source_work'] = envelope(SAS.WORK,work)
    owner = SI.compile_choices(work,authority,A.auth(pins[raw]),A.auth(pins[SAS.WORK]),
                               A.auth(pins[SAS.SOURCE]),A.auth(pins[choice]),
                               F.load(spec['factory']['typed_scene_design_choices']))
    packet['owner_intent'] = envelope(SI.MODE,owner)
    cast, authors = A.source_actors(work,owner)
    declarations = []

    def declare(name, mode, selected, guards=(), **params):
        i = prefix+name
        options = dict(output_id=i, **(params or dict(scoped=True)))
        _, _, outputs = T.DG.declaration(mode,i,options)
        declarations.append(dict(id=i,mode=mode,params=options,inputs=selected,
                                 needs=[owners[x] for x in [*selected,*guards]]))
        owners[i] = i
        pins[i] = pin(i,outputs[0]['kind'],W.sha(i.encode()))
        return i

    # Only the selected metadata edges used by this continuation are modeled.
    # Predecessor declarations are inert, with no actual signatures or files.
    for n, (who,job) in enumerate(sorted(cast.items())):
        prefix = 'actor-'+str(n)+'-'
        s = job['subject']
        recipe = declare('recipe',A.DA.RECIPE_KIND,['scene-design-art-jobs',SAS.SOURCE,raw,SI.MODE])
        sheet = declare('sheet','c2-sheet-approved',[recipe])
        rig = declare('rig','canonical-skeleton',[sheet])
        component,views,pose_declarations = MI.actor_fixture(
            character_work,project,home,owners,pins,declarations,declare,s,recipe,sheet,rig)
        catalog = declare('catalog','canonical-asset-catalog',[sheet,rig,views])
        pack = declare('pack','canonical-asset-pack',[sheet,rig,catalog])
        link = declare('link',A.CC.LINK_KIND,[component,views,catalog,pack])
        adopt = declare('adopt',A.DA.ADOPT_KIND,[recipe,sheet,rig,pack,link])
        packet['adoptions'].append(envelope(adopt,dict(format=A.DA.ADOPT,
            authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',
            actor=s['asset_actor'],canonical_entity=s['canonical_entity'],state=authors[who]['state'],
            recipe=pins[recipe],sheet=pins[sheet],skeleton=pins[rig],asset_pack=pins[pack],
            multiview_pack=pins[link],renderer_multiview_verified=False,
            provider_authorized=False,production_release=False)))
        orders = declare('orders','articulation-work-orders',[sheet,rig])
        assembly = declare('assembly',A.AP.JOBS,[sheet,rig,orders,pack,views,link],[adopt])
        poses = pose_declarations(assembly)
        declare('articulation',A.AP.FINAL_MODE,[sheet,rig,assembly,*poses])
    if derived:
        declarations = _derived(project,declarations,pins,owners,work['source_event'])
    return T.DG.extend(project,declarations,home)['project'],packet,pins


def _derived(project,declarations,pins,owners,event):
    """Replace only inert packet roots and edges. No live signatures or receipts."""
    roots = {owners[i] for i,p in pins.items() if p['kind']==MI.AMI.PACKET}
    project['stages'] = [st for st in project['stages'] if st['id'] not in roots]
    by = {q['id']:q for q in declarations}
    result, replacements = [], {}
    for q in declarations:
        if q['mode']==MI.AMI.SOURCE:
            observer,layer,old = q['inputs']
            picture, = [i for i in by[observer]['inputs'] if pins[i]['kind']==MI.AP.PICTURE]
            ids = [observer,layer,picture]
            digest = I.scope_digest(project['name'],event,*(pins[i] for i in ids))
            sha = pins.pop(old)['sha256']
            proposal = I.proposal(digest,sha,ids)
            sid = proposal['id']
            pins[sid] = pin(sid,MI.AMI.PACKET,sha)
            replacements[old] = replacements[owners[old]] = sid
            result.append(proposal)
        for field in ('inputs','needs'):
            q[field] = [replacements.get(i,i) for i in q[field]]
        result.append(q)
    return result


class Tests(unittest.TestCase):
    def _check_derived(self,home,project,packet,pins,scenes):
        with self.subTest(scenes=len(scenes),derived=True):
            self.assertFalse(any(st.get('kind')==MI.AMI.PACKET for st in project['stages']))
            st = next(s for s in project['stages'] if s.get('run',[])[-1:]==[I.MODE])
            sid = st['id']
            observer,layer,picture = st['inputs']
            for fault in ('digest','identity','observer','layer','picture','parent','path','retry','missing'):
                with self.subTest(scenes=len(scenes),fault=fault):
                    graph,live = deepcopy((project,pins))
                    stages = {s['id']:s for s in graph['stages']}
                    current = stages[sid]
                    if fault=='missing':
                        del live[sid]
                        held = T.continuation(graph,home,packet,live)
                        self.assertIsNone(held['project'])
                        self.assertEqual(held['requests'],[])
                        continue
                    if fault=='digest':
                        live[sid]['sha256'] = '0'*64
                    elif fault=='identity':
                        live[sid]['id'] = picture
                    elif fault=='retry':
                        current['retries'] = False
                    elif fault=='path':
                        current['makes'][0]['path'] = 'altered.json'
                    elif fault=='parent':
                        other, = [i for i in stages[observer]['inputs']
                                  if i!=layer and live[i]['kind']==MI.AP.LAYER]
                        current['inputs'] = current['needs'] = [observer,other,picture]
                    else:
                        i = dict(observer=observer,layer=layer,picture=picture)[fault]
                        live[i]['version'] += 1
                    with self.assertRaises(ValueError):
                        T.continuation(graph,home,packet,live)

    def test_continue_scene_replays_complete_cast(self):
        for scenes,derived in ((F.A,False),(F.B,False),(F.B,True),(F.A,True)):
            home = F.Tests.home(self)
            project, packet, pins = fixture(self,home,scenes,derived=derived)
            if derived:
                self._check_derived(home,project,packet,pins,scenes)
            result = T.continuation(project,home,packet,pins)
            self.assertEqual([q['mode'] for q in result['requests']],list(T.MODES))
            self.assertFalse(any(result[k] for k in ('can_execute','production_release',
                             'actual_source_grant_verified','media_authorized','provider_authorized')))
            actor, combined, metric = result['requests']
            self.assertEqual(len(actor['inputs']),3+len(scenes)*len(A.ROLES))
            self.assertEqual(combined['inputs'],[SAS.WORK,actor['id']])
            self.assertEqual(metric['inputs'],[combined['id'],'story-source','story-reading'])
            def encode(e):
                return dict(pin=e['pin'],raw_utf8=e['raw'].decode())
            supplied = {k:encode(v) for k,v in packet.items() if k!='adoptions'}
            supplied['adoptions'] = [encode(e) for e in reversed(packet['adoptions'])]
            request = dict(format=T.SP.REQUEST_FORMAT,source_event='inert-event',current_pins=pins,inputs=supplied)
            p = F.ref(home,'private-graph.json',project)
            q = F.ref(home,'continuation.json',request)
            output = home/'new-graph.json'
            stdout,stderr = io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                rc = F.APP.main(['continue-scene','--project',p['path'],'--project-sha256',p['sha256'],
                                 '--request',q['path'],'--request-sha256',q['sha256'],'--output',str(output)])
            self.assertEqual(rc,0,stderr.getvalue())
            report = W.exact_json(stdout.getvalue().encode(),'declaration report')
            self.assertFalse(report['release_authorized'] or report['media_authorized'])
            actual, *_ = RUN.load(output,None,expected_project_sha=report['project_sha256'])
            self.assertEqual(actual,result['project'])
            self.assertTrue(all(RUN.media_stage(st) for st in actual['stages'][-3:]))
            again = T.continuation(actual,home,packet,pins)
            self.assertEqual(again['requests'],[])
            self.assertEqual(again['project'],actual)
            self.assertFalse(list(home.rglob('*.png')))

    def test_loader_rejects_wrong_pose_groups(self):
        home = F.Tests.home(self)
        graph, _, _ = fixture(self,home,F.B)
        path = F.ref(home,'graph.json',graph)
        RUN.load(path['path'],None,expected_project_sha=path['sha256'])
        for kind in (LAYER,MASK):
            for fault in ('missing','malformed','side','swapped'):
                with self.subTest(kind=kind,fault=fault):
                    changed = deepcopy(graph)
                    group = next(o['draws'] for st in changed['stages'] for o in st.get('makes',[])
                                 if o['kind']==kind)
                    if fault=='missing':
                        group.pop('item')
                    elif fault=='malformed':
                        group['item']='z'*64
                    elif fault=='side':
                        group['side']='both'
                    else:
                        group['item']='0'*64
                    p = F.ref(home,'fault.json',changed)
                    with self.assertRaises(RUN.Invalid):
                        RUN.load(p['path'],None,expected_project_sha=p['sha256'])

    def test_missing_stale_cross_actor_or_guard_only_roles(self):
        home = F.Tests.home(self)
        base = fixture(self,home,F.A)
        for fault in ('missing','stale','source','intent','cross','pose','guard','reader','duplicate'):
            with self.subTest(fault=fault):
                project, packet, pins = deepcopy(base)
                stages = {s['id']:s for s in project['stages']}
                if fault=='missing':
                    packet['adoptions'].pop()
                    held = T.continuation(project,home,packet,pins)
                    self.assertIsNone(held['project'])
                    self.assertEqual(held['requests'],[])
                    continue
                if fault=='stale':
                    pins['actor-0-rig']['version'] += 1
                if fault=='source':
                    pins['story-reading']['fp']='f'*64
                if fault=='intent':
                    packet['owner_intent']['raw']+=b' '
                if fault=='cross':
                    st = stages['actor-1-rig']
                    st['inputs'] = st['needs'] = ['actor-0-sheet']
                if fault=='pose':
                    st = stages['actor-0-articulation']
                    st['inputs'].pop()
                    st['needs'].pop()
                if fault=='guard':
                    st = stages['actor-1-assembly']
                    st['guard_inputs'] = ['actor-0-adopt']
                    st['needs'][-1] = 'actor-0-adopt'
                if fault=='reader':
                    st = stages['reading-normalization']
                    st['diagnostic'] = True
                if fault=='duplicate':
                    packet['adoptions'] *= 2
                with self.assertRaises(ValueError):
                    T.continuation(project,home,packet,pins)


if __name__=='__main__':
    unittest.main(verbosity=2)
