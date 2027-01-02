"""Shadow setup with inert graph declarations only. No measurements or grants."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_prop_render_requests as B
from studio import typed_shadow_requests as T, typed_wind_requests as TW

PC,EAR,EJ = T.PC,T.ER.EAR,T.ER.EJ


def fixture(home):
    doc,_,scene,roles,z = B.fixture(home)
    stages = doc['stages']
    def stage(s):
        return next(x for x in stages if x['id']==s)
    def given(s,k):
        path = str(home/(s+'.json'))
        st = dict(id=s,department='intake',kind=k,files=[path],
                  assets={path:dict(sha256=PC.digest(s),**{'is':'inert'})})
        stages.insert(0,st)
        return PC.source_outputs(st,home,T.RUN.PL.POLICY,ROOT)[0]['id']
    source = given('src-story','data')
    norm = 'source-normalization'
    stage(norm).update(run=['{py}',T.RUN.NORMALIZATION_WORKER,'normalize-source'],
                       inputs=[source],needs=['src-story'],
                       makes=[dict(id=norm,kind='story-source',path='story-source.json')])
    def add(i,kind,parents=(),*,before='views',mode=None,worker=None,o=None):
        cmd = ['{py}',worker or 'studio/project_factory.py',mode or 'fixture']
        deps = ['src-story' if j==source else j for j in parents]
        st = dict(id=i,department='background',run=cmd,inputs=list(parents),needs=deps,
                  makes=[o or dict(id=i,kind=kind,path=i+'.json')])
        if before:
            stages.insert(stages.index(stage(before)),st)
        else:
            stages.append(st)
    result = stage('layout-result')
    stages.remove(result)
    stages.insert(stages.index(stage('layout')),result)
    add('local-request',B.T.L.NLA.REQUEST,[norm,'motion','camera','picture'],before='layout-result')
    result['needs'] = ['local-request']
    layout = ['motion','camera','picture','local-request','layout-result']
    stage('layout').update(inputs=layout,needs=layout,run=['{py}',EJ.WORKER,EJ.LAYOUT_MODE],
                           makes=[EJ.declaration(EJ.LAYOUT_MODE,'layout')])
    geo = [z[k] for k in T.ER.GEO]
    uses = {}
    for frames in T.ER.FR.clocks(scene).values():
        for f in frames:
            uses.setdefault((f['shot'],f['i']),[]).append(f)
    plates = []
    roles.update(environment_observations=['obs'],background_plates=plates,background_catalog='catalog')
    job = PC.digest('job')
    add('raw',T.ER.DD.RAW_KIND)
    add('observation-jobs','design-art-job-set')
    add('packets','design-art-candidate-pack')
    add('obs',EAR.OBS,['observation-jobs','packets','raw','env'],mode=EAR.OBS,worker=EAR.WORKER,
        o=EAR.declaration(EAR.OBS,'obs',job))
    for (shot,tick),rows in sorted(uses.items()):
        i = 'plate'+str(tick)
        plates.append(i)
        u = dict(rate=rows[0]['rate'],frame=rows[0]['n'],shot=shot,i=tick,source_claims_sha256=PC.digest(i))
        add(i,'plate',['obs','raw',*geo,*sorted([source,norm])],mode=EAR.PLATE,worker=EAR.WORKER,
            o=EAR.declaration(EAR.PLATE,i,job,u))
    add('catalog','background-plate-catalog',[*geo,*plates],mode=EAR.CATALOG,worker=EAR.WORKER,
        o=EAR.catalog_declaration('catalog'))
    for s in ('views','observed'):
        stage(s)['needs'].append('catalog')
    add('cel','production-cel',before=None)
    shadow = dict(id='shadow.actor',kind='shadow',actor='actor')
    layers = [shadow,dict(id='part',kind='part',actor='actor'),dict(id='bg',kind='background')]
    surf = dict(id='floor',object='ground',local=[[0,0,0],[0,0,1],[1,0,1],[1,0,0]])
    end = scene['clock']['native_samples']-1
    motion = dict(presence={'actor':[dict(i=[0,end],state='present')]},
                  samples=[dict(i=i,actors={'actor':{}}) for i in range(end+1)],
                  objects=[dict(id='ground',static=True,transforms=[{}])],surfaces=[surf])
    F = dict(movement=motion,layerplan=dict(layers=layers))
    groups,designs = {},{}
    for (shot,tick),rows in sorted(uses.items()):
        key = shot,tick,shadow['id']
        groups[key] = shadow,[dict(f,layer=shadow['id'],drawn_i=None) for f in rows]
        sid = 'shadow-source-'+str(tick)
        d = dict(format=T.OA.DESIGN_RULE,shot=shot,i=tick,layer=shadow['id'],source_note='inert',
                 style=dict(mode='hard-directional-shadow',receiver='floor',toward_world=[0,1,0],
                            rgba_u8=[0,0,0,80],baseline_excludes_actor_shadow=True,
                            static_casters=dict(floor='opaque')))
        designs[key] = given(sid,T.OA.DESIGN),d
    graph = B.F.graph(doc,home)
    pins = {o['id']:dict(id=o['id'],kind=o['kind'],version=1,fp='b'*64,
                         sha256=o.get('hash',PC.digest(o))) for items in graph[1].values() for o in items}
    specs = []
    def raster(recipe,rows):
        spec = T.NW.spec(pins[z['render_request']],recipe,rows)
        i = spec['id']
        specs.append(spec)
        pins[i] = dict(id=i,kind=spec['kind'],version=1,fp='b'*64,sha256=PC.digest(spec))
        add(i,spec['kind'],[p['id'] for p in spec['parents']],before=None,worker=T.RUN.RASTER_WORKER,
            mode='raster',o={k:spec[k] for k in ('id','kind','path')})
    for plate,(_,rows) in zip(plates,sorted(uses.items())):
        src = dict(kind='background',plate=pins[plate],catalog=pins['catalog'])
        raster(dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=src),
               [dict(f,layer='bg',drawn_i=None) for f in rows])
    src = dict(kind='part',cel=pins['cel'],return_set=pins[z['cel_returns']],job=job,
               decoded_bgra_sha256=PC.digest('inert'))
    raster(dict(operation='COPY_FULL_CANVAS_RGBA',source=src),
           [dict(f,layer='part',drawn_i=0) for rows in uses.values() for f in rows])
    return doc,dict(z=z,roles=roles,groups=groups,designs=designs,scene=scene,profile=B.PROFILE,
                    F=F,specs=specs,pins=pins)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.source = fixture(self.home)

    def propose(self,doc,args):
        graph = B.F.graph(doc,self.home)
        requests,holds = T.shadow_requests(graph,**args)
        return TW._replay(doc,self.home,graph,requests,holds)

    def test_package_only_and_idempotent_with_instrument_holds(self):
        doc,args = self.source
        result,requests,holds = self.propose(doc,args)
        q, = requests
        self.assertEqual(q['mode'],T.EP.MODE)
        self.assertEqual(q['needs'],[args['z']['render_request'],'layout','catalog','src-story',
                                     'source-normalization'])
        self.assertIn('instrument',holds[-1]['reason'])
        self.assertEqual(len(result['stages']),len(doc['stages'])+1)
        replay,pending,remains = self.propose(result,args)
        self.assertEqual((replay,pending),(result,[]))
        self.assertIn('source-shadow visibility intent',remains[-1]['reason'])
        bad = deepcopy(result)
        bad['stages'][-1]['inputs'].reverse()
        with self.assertRaises(ValueError):
            self.propose(bad,args)

    def test_no_signed_session_keeps_prior_holds(self):
        doc,args = self.source
        graph = B.F.graph(doc,self.home)
        prior = [dict(scope='local',reason='Earlier auxiliary hold')]
        unchanged,pending,holds = T.after_base(None,doc,self.home,PC.digest(doc),[],graph,{},None,
            args['roles'],args['z'],args['F'],args['specs'],args['groups'],args['designs'],[],{},prior)
        self.assertEqual((unchanged,pending,holds[:1]),(doc,[],prior))
        self.assertIn('signed',holds[-1]['reason'])

    def test_missing_design_never_admits_blank_shadow(self):
        doc,args = self.source
        args['designs'].clear()
        replay,requests,holds = self.propose(doc,args)
        self.assertEqual((replay,requests),(doc,[]))
        self.assertEqual(len(holds),len(args['groups']))
        self.assertTrue(all('pinned' in h['reason'] for h in holds))

    def test_refuse_foreign_sources_receiver_or_incomplete_ticks(self):
        for fault in ('missing-rate','missing-layer','unapproved','foreign-art','absent','substituted-design',
                      'wrong-tick','foreign-source','backlit','unknown-receiver','draft','guard-only'):
            doc,args = deepcopy(self.source)
            design,d = next(iter(args['designs'].values()))
            choose = lambda sid:next(st for st in doc['stages'] if st['id']==sid)
            if fault=='missing-rate':
                next(iter(args['groups'].values()))[1].pop()
            elif fault=='missing-layer':
                args['specs'][-1]['uses'].pop()
            elif fault=='unapproved':
                args['pins'].pop(args['specs'][0]['id'])
            elif fault=='foreign-art':
                args['pins']['cel']=dict(args['pins']['cel'],sha256='1'*64)
            elif fault=='absent':
                d['style']=dict(mode='actor-absent')
            elif fault=='substituted-design':
                args['pins'][design]['sha256']='0'*64
            elif fault=='wrong-tick':
                d['i']+=1
            elif fault=='foreign-source':
                args['roles']['background_plates'].reverse()
            elif fault=='backlit':
                d['style']['toward_world']=[0,-1,0]
            elif fault=='unknown-receiver':
                d['style']['receiver']='foreign'
            elif fault=='draft':
                choose(args['specs'][0]['id'])['diagnostic']=True
            else:
                plate = choose(args['roles']['background_plates'][0])
                plate['guard_inputs']=[plate['inputs'].pop()]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(doc,args)


if __name__=='__main__':
    unittest.main(verbosity=2)
