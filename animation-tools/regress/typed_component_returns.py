"""Unsigned typed C3 receipt projections. Only inert text and JSON.

No source bytes, images, geometry, enrollment, calls or signatures. The
metadata examples cannot authorize production or pass a private gate.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_component_evidence as F
from studio import typed_component_returns as R

TD,TA,PC,DR,entry = R.TD,R.TA,R.PC,R.DR,F.entry


def _pin(pins,i,kind,digest):
    row = dict(id=i,kind=kind,sha256=digest,version=1,fp=PC.digest([i,digest]))
    pins[i] = row
    return row


def _document(pins,i,kind,doc):
    return _pin(pins,i,kind,PC.sha(TA.W.canon(doc)+b'\n'))


def inputs(test,projection=None):
    _,h,_,evidence,result = F.projected(test) if projection is None else projection
    jobs,pack,pins,recipes = evidence
    p = result['project']
    s = TA.runtime_scope(p,h)
    graph = R.TR._graph(p,h)
    docs = {}
    for who in s['cast']:
        role = R.TCT.ROLE+who
        rid, = result['actor_stages'][role]
        request = dict(params=dict(role=role),inputs=graph[0][rid]['inputs'])
        d,_,pins = F.F.inert_batch(p,h,request,pins,recipes[who]['state'])
        ji = request['inputs'][0]
        canvas = list(jobs['jobs'][0]['canvas'])
        d['model'] = jobs['model']
        for row,view in zip(d['jobs'],('front','side'),strict=True):
            del row['id']
            row.update(canvas=canvas,view=view,role='component-body:head:'+view,
                       component=dict(part='head',source_roles=[]))
            row['id'] = R.TD.DD.AD.digest(row)
        d['jobs'].sort(key=lambda r:r['id'])
        del d['jobs_sha256']
        d['jobs_sha256'] = PC.digest(d)
        _document(pins,ji,TD.DD.JOB_KIND,d)
        docs[who] = d
    return p,h,s,jobs,pack,pins,recipes,docs


def fixture(test,projection=None):
    """Completed declaration shape for catalog tests. No receipt is supplied."""
    p,h,s,jobs,pack,pins,recipes,docs = inputs(test,projection)
    result = R.continuation(p,h,s,jobs,pack,pins,recipes,docs,limit=4)
    doc = result['project']
    current = TA.runtime_scope(doc,h)
    plan = R.continuation(doc,h,current,jobs,pack,pins,recipes,docs)
    test.assertEqual(plan['requests'],[])
    packs = {}
    for who,d in docs.items():
        ji, = plan['actor_stages'][R.TCT.TC.BATCH+who]
        batch = R.batch_id(who,ji)
        b = _pin(pins,batch,TD.DD.RETURN_KIND,PC.digest(batch))
        rows = []
        sources = plan['actor_stages'][R.SOURCE+'@'+who]
        raws = plan['actor_stages'][R.RAW+'@'+who]
        for j,source,i in zip(d['jobs'],sources,raws,strict=True):
            digest = PC.digest(['inert',i])
            raw = _pin(pins,i,TD.DD.RAW_KIND,digest)
            _pin(pins,source,DR.SOURCE_KIND,digest)
            rows.append((j,raw,dict(sha256=digest,decoded_pixel_sha256=PC.digest(['measured',i]),
                                    canvas=j['canvas'],channels=4,visible_pixels=64,bytes=123)))
        packs[who] = DR.complete_document(pins[ji],d,[(b,rows)])
        _document(pins,R.pack_id(who,ji),DR.PACK_KIND,packs[who])
    plan['component_packs'] = packs
    return doc,h,current,plan,pins


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_complete_and_resume(self):
        p,h,s,*metadata = inputs(self)
        original = deepcopy(p)
        result = R.continuation(p,h,s,*metadata,limit=4)
        self.assertEqual(p,original)
        self.assertFalse(any(result[k] for k in ('can_execute','actual_source_grant_verified',
                          'provider_authorized','production_release','media_authorized','release_authorized')))
        doc = result['project']
        self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
        self.assertEqual(s['bindings'],TA.runtime_scope(doc,h)['bindings'])
        a = entry.ref(h,'c3-evidence.json',p)
        b = entry.ref(h,'c3-requests.json',dict(format=TA.DG.RULES,requests=result['requests']))
        target = h/'c3-returns.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
            rc = entry.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
                                 '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
        self.assertEqual(rc,0,err.getvalue())
        self.assertEqual(PC.strict(target.read_bytes()),doc)
        self.assertFalse(list(h.rglob('*.png')))
        graph = R.TR._graph(doc,h)
        by = graph[0]
        actors = result['actor_stages']
        selection = R._selection(graph,result)
        for who,(_,ids) in selection.items():
            direct = [ids[k] for k in DR.EVIDENCE]
            src,raw,batch,pack = [actors[k+'@'+who] for k in R.STEMS.values()]
            for j,i,o in zip(result['component_jobs'][who]['jobs'],src,raw,strict=True):
                self.assertEqual(by[i]['inputs'],direct)
                self.assertEqual(by[o]['inputs'],[*direct,i])
                self.assertEqual(by[i]['makes'],[DR.original_declaration(j,i)])
                self.assertEqual(by[o]['makes'],[DR.declaration(j,o)])
                self.assertTrue(TA.RUN.media_stage(by[i]) and TA.RUN.media_stage(by[o]))
            self.assertEqual(by[batch[0]]['inputs'],direct+raw)
            self.assertEqual(by[pack[0]]['inputs'],[ids['job_set'],*batch])
        first = R.continuation(p,h,s,*metadata)
        self.assertEqual([q['mode'] for q in first['requests']],[DR.SOURCE_KIND]*4)
        partial = first['project']
        rest = R.continuation(partial,h,TA.runtime_scope(partial,h),*metadata,limit=3)
        self.assertEqual((rest['project'],first['requests']+rest['requests']),(doc,result['requests']))
        with self.assertRaises(ValueError):
            R.checked(None,doc,h,TA.runtime_scope(doc,h),[],{},packet=True)

    def test_missing_or_foreign_actor_returns(self):
        doc,h,s,plan,pins = fixture(self)
        actors = plan['actor_stages']
        a,b = s['cast']
        packs = plan['component_packs']
        R._distinct(packs.values())
        for fault in ('batch','raw','pack','actor','stage','order','view','source','evidence','guard'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError,TA.RUN.Invalid)):
                d = deepcopy(doc)
                by = {st['id']:st for st in d['stages']}
                jobs = deepcopy(plan['component_jobs'])
                current = deepcopy(pins)
                def stage(key,who):
                    return by[actors[key+'@'+who][0]]
                left,right = stage(R.RAW,a),stage(R.RAW,b)
                if fault=='batch':
                    x,y = stage(R.BATCH,a),stage(R.BATCH,b)
                    x['inputs'][-1],x['needs'][-1] = y['inputs'][-1],y['needs'][-1]
                elif fault=='raw':
                    left['inputs'][-1],left['needs'][-1] = right['inputs'][-1],right['needs'][-1]
                elif fault=='pack':
                    d['stages'].pop()
                elif fault=='actor':
                    jobs[a],jobs[b] = jobs[b],jobs[a]
                elif fault=='stage':
                    d['stages'].append(dict(deepcopy(stage(R.PACK,b)),id='unexpected'))
                elif fault=='order':
                    d['stages'][-2:] = reversed(d['stages'][-2:])
                elif fault=='view':
                    current[jobs[a]['references'][0]['id']]['version'] += 1
                elif fault=='source':
                    current[R.TA.SAS.SOURCE]['sha256'] = PC.digest('foreign')
                elif fault=='evidence':
                    left['needs'][1],left['inputs'][1] = right['needs'][1],right['inputs'][1]
                else:
                    left['guard_inputs'] = [left['inputs'].pop()]
                graph = R.TR._graph(d,h)
                R._project(d,h,s,dict(plan,project=d),graph,R._selection(graph,plan),jobs,current,1)
        for key in ('sha256','decoded_pixel_sha256'):
            altered = deepcopy(packs)
            item = altered[b]['items'][0]
            item['measurement'][key] = altered[a]['items'][0]['measurement'][key]
            if key=='sha256':
                item['raw'][key] = item['measurement'][key]
            with self.subTest(alias=key),self.assertRaises(ValueError):
                R._distinct(altered.values())


if __name__=='__main__':
    unittest.main()
