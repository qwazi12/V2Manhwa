"""Data only. An empty prop request still owes the exact scene and every clock.

Synthetic geometry and inert unsigned records exercise the numerical boundary.
No manifest, gate result, authority, media, measurements or worker execution.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'render')]
from studio import run as RUN
from regress import f_prop_render_work as source
from render import prop_raster_requests as PR, ordinary_prop_ledger as LED

PW, LS = PR.PW, PR.PLS
PPP = PW.PPP


def native(scene,placement):
    name,shape = source.SHAPES[0]
    args = source.fixture(name,shape)
    stage,m,c,x,p,tracks,layout,_,_,_ = args
    layout['scene'] = scene
    args[7] = []
    m['contacts'] = []
    if placement=='empty':
        stage['things'] = []
        tracks['props'] = []
        m['things'] = {}
        for doc in (m,layout):
            doc['objects'] = [o for o in doc['objects'] if o['id']!=name]
        m['surfaces'] = [s for s in m['surfaces'] if s['object']!=name]
        layout['surface_materials'] = {s['id']:s['material'] for s in m['surfaces']}
    elif placement=='offscreen':
        other = dict(deepcopy(layout['locations'][0]),id='other')
        layout['locations'].append(other)
        layout['objects'][0]['location'] = other['id']
    elif placement!='present':
        raise ValueError(placement)
    source.Tests.rehash(args)
    p['layers'] = [dict(id='background',kind='background'),dict(id='wallface',kind='set'),
                   dict(id='actor.head',kind='part',actor='actor',side='C',part='head')]
    p['expected'] = {}
    for rate,group in x['rates'].items():
        p['expected'][rate] = []
        for e in group['frames']:
            part = dict(id='actor.head',actor='actor',side='C',name='head',layer='actor.head',
                        state='visible',drawn_i=e['i']//10*10,depth=[6.,6.2],order=0)
            p['expected'][rate].append(dict(n=e['n'],i=e['i'],shot=e['shot'],parts=[part]))

    def pin(kind,doc):
        return dict(id=scene+'-'+kind,kind=kind,version=1,fp=source.H,
                    sha256=PR.W.sha(PR.W.canon(doc)+b'\n'))

    inputs = dict(motion=pin('motion',m),camera=pin('camera',c),picture=pin('picture-plan',p),
                  xsheet=pin('xsheet',x),layout=pin('background-layout',layout),stage=pin('stage',stage),
                  tracks=pin('actor-state-tracks',tracks),art=[])
    aliases = dict(movement='motion',camera='camera',layerplan='picture',xsheet='xsheet')
    refs = {k:{('fingerprint' if a=='fp' else a):b for a,b in inputs[v].items()} for k,v in aliases.items()}
    refs['designs'] = [dict(id=scene+'-asset-pack',kind='asset-pack',version=1,
                            fingerprint=source.H,sha256=source.H)]
    q = dict(project='scope',format=PR.RQ.FORMAT,version=PR.RQ.VERSION,manifest_rev=1,
             may=PR.RQ.MAY,may_not=PR.RQ.MAY_NOT,
             inputs=refs,layers=[z['id'] for z in p['layers']],size=p['size'],
             rates={r:dict(fps=[int(r),1],frames_n=len(g['frames']),
                           frames=[dict(n=e['n'],i=e['i'],shot=e['shot']) for e in g['frames']])
                    for r,g in x['rates'].items()})
    q['id'] = PR.RQ.digest({k:v for k,v in q.items() if k!='manifest_rev'})[:24]
    inputs['request'] = pin('renderrequest',q)
    roles = {k:pin(kind,dict(role=k)) for k,kind in PPP.ROLES.items()}
    for k in ('stage','motion','camera','actor_tracks'):
        roles[k] = deepcopy(inputs['tracks' if k=='actor_tracks' else k])
    physics = dict(format=PPP.FORMAT,project_identity='inert',roles=roles,measurements={},art={},
                   author='fixture',author_statement=None,approval=None)
    inputs['physics'] = pin(PPP.KIND,physics)
    args[8] = {k:{v:inputs[r][v] for v in ('id','version','sha256')}
               for k,r in [('motion','motion'),('camera','camera'),('plan','picture'),('layout','layout')]}
    args[9] = inputs
    data = dict(movement=m,camera=c,xsheet=x,layerplan=p,layout=layout)
    return args,q,data,pin,physics


def fixture(scene='first',placement='empty'):
    """Positional arguments for LED.empty_scope, with no approval authority."""
    args,q,data,pin,physics = native(scene,placement)
    project = dict(name='scope',render_mode='ordinary-prop',fps=[24,48,60],stages=[])
    work = PW.plan(*args)
    wp,rp = pin(PW.KIND,work),work['inputs']['request']
    layers = LS.plan(work,q,data,wp,rp)
    refs = dict(work=wp,request=rp,layer_scope=pin(LS.KIND,layers))
    packet = PR.project_plan(project,work,layers,q,data,refs)
    return [project,q,data,work,layers,packet,refs,physics]


class Tests(unittest.TestCase):
    def test_empty_ordinary_still_owes_exact_base_layers_and_clocks(self):
        current = fixture()
        _,q,_,work,layers,packet,_,_ = current
        self.assertEqual((work['prop_role_roster'],work['rows'],work['holds']),([],[],[]))
        self.assertTrue(all(f['units']==[] and f['holds']==[] for f in layers['frames']))
        self.assertEqual(packet['declarations'],[])
        self.assertFalse(packet['provider_authorized'] or packet['production_release'])
        self.assertEqual({r:len(g['frames']) for r,g in q['rates'].items()},{'24':2,'48':4,'60':5})
        self.assertEqual([f['clock'] for f in packet['frames']],
                         [dict(rate=r,**e) for r,g in q['rates'].items() for e in g['frames']])
        self.assertTrue(all(f['props']==[] and f['base_order']==f['ordinary_numeric_order']==q['layers']
                            for f in packet['frames']))
        before = deepcopy(current)
        LED.empty_scope(*current)
        self.assertEqual(current,before)
        for rate in q['rates']:
            for index in (4,5):
                changed = deepcopy(current)
                frames = changed[index]['frames']
                frames.remove(next(f for f in frames if f.get('clock',f)['rate']==rate))
                with self.subTest(rate=rate,index=index),self.assertRaises(ValueError):
                    LED.empty_scope(*changed)

    def test_offscreen_identity_is_not_an_empty_source(self):
        current = fixture('elsewhere','offscreen')
        work,packet = current[3],current[5]
        self.assertEqual(packet['declarations'],[])
        self.assertTrue(all(f['props']==[] for f in packet['frames']))
        self.assertEqual([(p['id'],p['uses']) for p in work['prop_role_roster']],[(source.SHAPES[0][0],0)])
        self.assertEqual(work['rows'],[])
        with self.assertRaises(ValueError):
            LED.empty_scope(*current)

    def test_missing_prop_cannot_disappear_with_edited_work(self):
        args,q,data,pin,_ = native('present','present')
        work = PW.plan(*args)
        self.assertEqual(len(work['holds']),11)
        self.assertFalse(work['all_numeric_orders_known'])
        for missing in (1,len(work['rows'])):
            changed = deepcopy(work)
            del changed['rows'][:missing]
            changed.update(holds=[],prop_role_roster=[],all_numeric_orders_known=True)
            with self.subTest(missing=missing),self.assertRaisesRegex(ValueError,'prop layer roster'):
                LS.plan(changed,q,data,pin(PW.KIND,changed),changed['inputs']['request'])
        # Rehash edited parents so this rejection cannot rely on stale hashes.
        args[0]['things'] = []
        args[5]['props'] = []
        source.Tests.rehash(args)
        with self.assertRaisesRegex(ValueError,'native motion prop identity'):
            PW.plan(*args)

    def test_forged_empty_evidence_and_profile_substitution(self):
        current = fixture()
        changes = {
            'packet schema as project profile':lambda a:a[0].update(render_mode=a[5]['profile']),
            'legacy ledger':lambda a:a[0]['stages'].append(dict(id='legacy',makes=[dict(kind='bloodshotlayers')])),
            'native prop':lambda a:a[2]['movement']['things'].update(item={}),
            'offscreen layout':lambda a:a[2]['layout']['objects'].append(dict(id='item',role='prop',location='away')),
            'work art':lambda a:a[3]['inputs']['art'].append(dict(id='unexpected')),
            'unresolved work':lambda a:a[3]['holds'].append('unresolved'),
            'unknown order':lambda a:a[3].update(all_numeric_orders_known=False),
            'hidden layer':lambda a:a[4]['frames'][0]['units'].append(dict(logical_id='item')),
            'extra declaration':lambda a:a[5]['declarations'].append(dict(id='unexpected')),
            'reordered base':lambda a:a[5]['frames'][0]['ordinary_numeric_order'].reverse(),
            'hidden prop':lambda a:a[5]['frames'][0]['props'].append(dict(logical='item')),
            'extra measurement':lambda a:a[7]['measurements'].update(item={}),
            'extra art':lambda a:a[7]['art'].update(item=[]),
            'foreign physics':lambda a:a[7]['roles']['motion'].update(id='foreign'),
        }
        for name,edit in changes.items():
            changed = deepcopy(current)
            edit(changed)
            with self.subTest(name=name),self.assertRaises(ValueError):
                LED.empty_scope(*changed)

    def test_explicit_empty_parent_chain(self):
        from render import native_layer_provenance as nlp
        records = {}
        def put(i,kind,ids):
            parents = [{k:records[j][k] for k in ('id','version','sha256','fp')} for j in ids]
            records[i] = dict(id=i,kind=kind,parents=parents,version=1,fp=source.H,
                              sha256=PR.W.sha(i.encode()),draft=False)
        put('q','renderrequest',[])
        put('w',PW.KIND,['q'])
        put('l',LS.KIND,['w','q'])
        put('r',PR.KIND,['q','w','l'])
        put('ledger',LED.KIND,['q','w','l','r'])
        d = dict(prop_measurements=[],rates={'24':[dict(layers=[dict(kind='background')])]})
        def read(a,value=d):
            return nlp.empty_parents(a,'ledger','q','r',value)
        self.assertEqual(read(records),{'w','l'})
        for name in ('stale','draft','packet','missing','extra','wrong'):
            a = deepcopy(records)
            if name=='stale':a['w']['version'] += 1
            if name=='draft':a['l']['draft'] = True
            if name=='packet':a['r']['parents'].pop()
            if name=='missing':a['ledger']['parents'].pop(1)
            if name=='extra':a['ledger']['parents'].append(a['ledger']['parents'][1])
            if name=='wrong':a['l']['parents'][0]['id'] = 'q'
            with self.subTest(name=name),self.assertRaises(ValueError):
                read(a)
        with self.assertRaises(ValueError):
            read(records,dict(d,prop_measurements=[{}]))
        changed = deepcopy(d)
        changed['rates']['24'][0]['layers'][0]['kind'] = 'prop'
        with self.assertRaises(ValueError):
            read(records,changed)

    def test_two_scenes_reject_each_others_empty_evidence(self):
        first,second = fixture('first'),fixture('second')
        self.assertEqual(first[5]['frames'],second[5]['frames'])
        self.assertNotEqual(first[5]['inputs'],second[5]['inputs'])
        for local,other in ((first,second),(second,first)):
            LED.empty_scope(*local)
            for index in (1,3,4,5,6,7):
                changed = list(local)
                changed[index] = other[index]
                with self.subTest(scene=local[1]['id'],index=index),self.assertRaises(ValueError):
                    LED.empty_scope(*changed)


if __name__=='__main__':
    unittest.main(verbosity=2)
