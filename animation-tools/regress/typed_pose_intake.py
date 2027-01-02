"""Unsigned metadata for a private pose intake. No image, key or approval."""
import base64
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_pose_requests as F
from regress.source_fixture_helpers import pin
from studio import typed_pose_intake as I

T,AMI = F.T,I.AMI


def fixture():
    """The opaque text exercises digest checks only. It cannot supply a mask."""
    observer,layer,picture = [pin(i,k) for i,k in zip(('job','layer','picture'),I.KINDS,strict=True)]
    unit = 'fixture.C.body'
    layer['draws'] = dict(actor='fixture',side='C',part='body')
    job = dict(format=I.AO.JOB_RULE,job_set=pin('jobs',I.AO.AP.JOBS),picture=picture,
               layers=[I.CEL.pin(layer)],units=[unit])
    raw = b'inert test text'
    receipt = dict(format='independent-amodal-acquisition-receipt-1',evaluator='inert-observer',
                   key_id='none',event='inert',time='inert',sig='unsigned',
                   inputs=[picture,job['job_set']],isolation_evidence_sha256='c'*64)
    annotation = dict(method='manual-independent-silhouette-annotation',tool='inert text',
                      source_description='metadata only',renderer_mask_used=False,
                      hidden_regions='fully-resolved-independent')
    packet = dict(format=AMI.PACKET_FORMAT,job=observer,layer=I.CEL.pin(layer),picture=picture,
                  unit=unit,method='independent-expected-silhouette-observation',
                  evaluator=receipt['evaluator'],annotation=annotation,receipt=receipt,
                  mask_sha256=I.W.sha(raw),mask_base64=base64.b64encode(raw).decode())
    return job,observer,layer,picture,packet


class Tests(unittest.TestCase):
    def test_blind_inputs_and_unsigned_hold(self):
        job,observer,layer,picture,p = fixture()
        I.validate_packet('fixture',job,observer,layer,picture,p)
        for key in ('job','layer','picture'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                I.validate_packet('fixture',job,observer,layer,picture,
                                  dict(p,**{key:dict(p[key],version=2)}))
        for changed in (dict(p,annotation=dict(p['annotation'],renderer_mask_used=True)),
                        dict(p,mask_sha256='0'*64),
                        dict(p,receipt=dict(p['receipt'],inputs=[*p['receipt']['inputs'],p['layer']]))):
            with self.assertRaises(ValueError):
                I.validate_packet('fixture',job,observer,layer,picture,changed)
        with self.assertRaises(ValueError):
            I.validate_packet('fixture',job,observer,dict(layer,kind=T.P.PR.RENDER_MASK),picture,p)
        with self.assertRaisesRegex(ValueError,'cannot review'):
            AMI.source_doc(job,observer,layer,pin('packet',AMI.PACKET),p,dict(by=p['evaluator']))
        with self.assertRaisesRegex(AMI.Hold,'no enrolled'):
            AMI.verify_evaluator(SimpleNamespace(project='fixture'),job,observer,layer,p,dict(by='other'))
        with self.assertRaisesRegex(ValueError,'signed private'):
            I.stage(None,None,None,[],[],None,None)
        with self.assertRaises(I.MA.Refused):
            I.discover(None,'c'*64)

    def test_stale_event_and_packet_digest(self):
        job,observer,layer,picture,p = fixture()
        pins = [observer,I.CEL.pin(layer),picture]
        scope = I.scope_digest('fixture','original',*pins)
        digest = I.PC.digest(p)
        sid = I.identity(scope,digest)
        o = I.declaration(sid,scope,digest)
        self.assertEqual(I.validate_declaration(o),(scope,digest))
        with self.assertRaises(ValueError):
            I.validate_declaration(dict(o,path=scope+'-'+'0'*64+'.json'))
        records = {q['id']:dict(q,draft=False) for q in pins}
        records['implementation'] = dict(kind='code')
        m = SimpleNamespace(project='fixture',d=dict(artifacts=records,source=dict(event='later')))
        with self.assertRaisesRegex(ValueError,'another source event'):
            I._parents(m,[q['id'] for q in pins],['implementation'],o)
        m.d['source']['event'] = 'original'
        for q in pins:
            records[q['id']]['version'] += 1
            with self.assertRaisesRegex(ValueError,'another source event'):
                I._parents(m,[a['id'] for a in pins],['implementation'],o)
            records[q['id']]['version'] -= 1

    def test_ambiguous_selector_and_private_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = SimpleNamespace(root=Path(tmp).resolve())
            folder = m.root/'private-amodal-inputs'
            folder.mkdir()
            scope = 'd'*64
            self.assertIsNone(I._match(m,scope))
            name = scope+'-'+'e'*64+'.json'
            (folder/name).touch()
            self.assertEqual(I._match(m,scope).name,name)
            (folder/(scope+'-'+'f'*64+'.json')).touch()
            with self.assertRaisesRegex(ValueError,'ambiguous'):
                I._match(m,scope)
            m.root.chmod(0o750)
            with self.assertRaisesRegex(ValueError,'private project'):
                I._match(m,scope)

    def test_exact_private_roster_before_read(self):
        run = T.RUN
        q = I.proposal('a'*64,'b'*64,['job','layer','picture'])
        sid = q['id']
        worker,dept,makes = T.TA.DG.declaration(q['mode'],sid,q['params'])
        st = dict(id=sid,department=dept,makes=makes,run=['{py}',worker,I.MODE],
                  needs=q['needs'],inputs=q['inputs'],guard_inputs=[],retries=0)
        project = dict(name='fixture',stages=[st])
        self.assertTrue(run.media_stage(st))
        self.assertEqual(run.coordinator_execution(I.MODE),'in-process-private-observer-media')
        self.assertIn(I.MODE,run.CODE_GUARD_MODES)
        self.assertIn(I.MODE,run.PRIVATE_GATE_READ_MODES)
        self.assertEqual(I.MA.roster(project,[sid],run.coordinator_mode,run.MEDIA_MODES),
                         [dict(id=sid,mode=I.MODE,declaration_sha256=I.MA.SG.digest(st))])
        from studio import receipt_binding as RB
        inputs = [pin(i,k) for i,k in zip(st['inputs'],I.KINDS,strict=True)]
        guards = [pin('implementation','code')]
        output = dict(makes[0],sha256='b'*64)
        files = {output['path']:dict(sha256=output['sha256'])}
        proof = dict(mode=I.MODE,output=output,provider_authorized=False,production_release=False)
        self.assertTrue(RB.matches(st,proof,files,inputs,guards))
        for patch in (dict(mode='wrong'),dict(output=dict(output,sha256='c'*64)),
                      dict(provider_authorized=True),dict(production_release=True)):
            self.assertFalse(RB.matches(st,dict(proof,**patch),files,inputs,guards))
        self.assertFalse(RB.matches(st,proof,files,inputs,[]))
        self.assertFalse(RB.matches(st,proof,files,inputs,[pin('other','data')]))
        foreign = dict(output,sha256='d'*64)
        self.assertFalse(RB.matches(st,dict(proof,output=foreign),
                                    {output['path']:dict(sha256=foreign['sha256'])},inputs,guards))
        for patch in ({},dict(run=['{py}','wrong.py','wrong']),dict(diagnostic=True),
                      dict(guard_inputs=['other']),dict(needs=['layer','job','picture']),dict(retries=1)):
            graph = dict(project,stages=[dict(st,**patch)])
            self.assertEqual(I.MA.ordinary_scene_stages(graph),graph['stages'])
            with self.assertRaises(I.MA.Refused):
                I.MA.ordinary_scene_graph_before_read(graph,None,None,None,run.coordinator_mode,run.MEDIA_MODES)
            if patch and 'run' not in patch:
                with self.assertRaises(ValueError):
                    run.coordinator_mode(graph['stages'][0])

    def test_actor_slot_replay_without_execution(self):
        _,_,_,work = F.prepared(self,F.F.B)
        graph,actors,suites,packets = F.fragments(work)
        by,out,_,_,selected,guards = graph
        _,index = T._index(work,graph)
        bound = T._bindings(work,graph,actors,index,suites,packets)
        key = next(k for k in bound if k.startswith('pose-amodal-packet@'))
        old, = bound[key]
        suffix = key[key.index('@'):]
        ids = [bound[stem+suffix][0] for stem in ('pose-observer-job','pose-layer','pose-picture')]
        pins = [pin(i,out[i][0]['kind']) for i in ids]
        q = I.proposal(I.scope_digest('fixture','original',*pins),'e'*64,ids)
        sid = q['id']
        worker,dept,makes = T.TA.DG.declaration(I.MODE,sid,q['params'])
        self.assertEqual((worker,dept),(I.WORKER,T.TA.TD.DEPT))
        del by[old],out[old]
        by[sid] = dict(id=sid,department=dept,run=['{py}',worker,I.MODE],makes=makes,
                       needs=q['needs'],inputs=q['inputs'],guard_inputs=[],retries=0)
        out[sid] = makes
        selected[sid] = {i:(i,out[i][0]) for i in ids}
        guards[sid] = {}
        packets[sid] = packets.pop(old)
        for row in selected.values():
            if old in row:
                del row[old]
                row[sid] = (sid,makes[0])
        _,index = T._index(work,graph)
        self.assertEqual(T._bindings(work,graph,actors,index,suites,packets)[key],[sid])
        for j,stem in enumerate(('pose-observer-job','pose-layer','pose-picture')):
            other = next(v[0] for k,v in bound.items() if k.startswith(stem+'@') and v[0]!=ids[j])
            changed = deepcopy(graph)
            bad = list(ids)
            bad[j] = other
            changed[0][sid].update(inputs=bad,needs=bad)
            changed[4][sid] = {i:(i,out[i][0]) for i in bad}
            with self.subTest(stem=stem), self.assertRaisesRegex(ValueError,'substituted pose'):
                T._bindings(work,changed,actors,index,suites,packets)


if __name__=='__main__':
    unittest.main()
