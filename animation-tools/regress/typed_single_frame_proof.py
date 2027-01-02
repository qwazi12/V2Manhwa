"""Symbolic metadata and ordinary declaration graph only. No approvals or pixels."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_frames as F
from regress.source_fixture_helpers import pin
from studio import typed_frame_proof_requests as T

FR,PC,PM,SB = T.FR,T.PC,T.PM,T.SB


def fixture(home):
    project,scene,z,cap,pins,docs = F.fixture(home)
    g = FR._graph(project,home)
    ids,stages = FR._parents(g,z,None,pins[cap],pins,{i:dict(v,draft=False)
                            for i,v in pins.items()},typed_scene=scene)
    doc,_,outputs,frames = F.T.declarations(project,home,g,scene,F.B.B.PROFILE,z,ids,stages,pins,docs)
    # Symbolic plate parents per distinct native exposure, shared across rates.
    plates = {}
    for clock in frames:
        i = 'source-plate-'+str(clock['i'])
        if i in plates:
            continue
        pins[i] = pin(i,'plate',PC.digest(i))
        doc['stages'].append(dict(id=i,department='layout',needs=[],
            run=['{py}','studio/project_factory.py','fixture'],makes=[dict(id=i,kind='plate',path=i+'.json')]))
        plate = dict(guide_shot=clock['shot'],guide_i=clock['i'],role='background-only',
                     actor_placeholders=False,size=[16,9],surfaces=[])
        plates[i] = dict(asset=pins[i],catalog=pins['catalog'],plate=plate)
    args = {}
    for ai,c in zip(outputs,frames):
        rate,n,tick = c['rate'],c['n'],c['i']
        clip = docs[3]['rates'][rate][n]
        image = dict(path=clip['path'],width=16,height=9,sha256=clip['image_sha256'])
        plate = pins['source-plate-'+str(tick)]
        logical = dict(bg=dict(kind='background',source=SB.NL.pin(plate),catalog=SB.NL.pin(pins['catalog'])),
                       effect=dict(kind='effects'))
        parts = []
        associated = {}
        for j,state in enumerate(['visible','partial','occluded','out']):
            k = 'part-'+str(j)
            parts.append(dict(id=k,actor='actor',name=k,side='C',state=state))
            logical[k] = dict(kind='part',actor='actor',side='C',part=k,state=state)
            if state in ('visible','partial'):
                associated[k] = dict(region='region-'+str(j),runs=[[j,1]])
        f = dict(c,logical=logical,actual_order=list(logical),nonactors={},prop_units={},
                 layers=[SB.NL.pin(pin(k,T.L.RASTER)) for k in logical])
        ledger = dict(clock=c,layers=[dict(id=k,measurement=dict(all_zero=k=='effect')) for k in logical])
        bound = dict(motion=pins[ids[1]]['sha256'],camera=pins[ids[2]]['sha256'],
                     plan=pins[ids[3]]['sha256'],layers=f['layers'],skeleton={})
        d = dict(format=SB.RULES,kind=SB.ACQ,clock=dict(shot=c['shot'],fps=[int(rate),1],frame=n,i=tick),
                 candidate=pins[ids[6]],prop_complete=pins[ids[7]],expected=dict(source='plan+projection',parts=parts),
                 owed=[p['id'] for p in parts],associated=associated,canvas=[16,9],image=image,
                 pixels_sha256=clip['decoded_bgr_sha256'],bound_to=bound,faults=[],unknown=[],
                 authority='ACTUAL_BLIND_FULL_ACTOR_SCENE_PROP_ACQUISITION_NOT_AMODAL_OR_RELEASE',
                 production_release=False)
        args[ai] = (d,f,c,ids,pins,image,clip['decoded_bgr_sha256'],{},plates,ledger,docs[1])
    return doc,scene,ids,frames,outputs,args


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.doc,self.scene,self.ids,self.clocks,self.outputs,self.args = fixture(self.home)

    def offer(self,project):
        graph = PC.project_structure(project,T.RUN.PL.POLICY,ROOT,self.home)
        return T.declarations(project,self.home,graph,self.scene,self.ids,self.clocks,self.outputs,
                              {i:T.frame(*a) for i,a in self.args.items()})

    def test_complete_frame_roster_and_unsigned_hold(self):
        p,qs,_ = self.offer(self.doc)
        self.assertEqual(len(qs),11*10)
        self.assertEqual(self.offer(p),(p,[],[]))
        self.assertEqual([q['params']['clock'] for q in qs if q['mode']==SB.FRAME],self.clocks)
        self.assertEqual([T.RUN.coordinator_mode(s) for s in p['stages'][-len(qs):]],[q['mode'] for q in qs])
        for n,ai in enumerate(self.outputs):
            group = qs[10*n:10*n+10]
            self.assertEqual([q['mode'] for q in group],
                [PM.VISIBLE]*2+[PM.JOB,PM.AMODAL]*3+[PM.PLATE,SB.FRAME])
            self.assertEqual([q['params']['logical'] for q in group[:2]],['part-0','part-1'])
            for j in (2,4,6):
                self.assertEqual(group[j+1]['inputs'],[ai,self.ids[6],group[j]['id']])
            self.assertEqual(group[-1]['inputs'],[*self.ids[:-1],ai,
                *(q['id'] for q in group[:-1] if q['mode']!=PM.JOB)])
        same,pending,holds = T.after_acquisitions(None,p,self.home,PC.digest(p),[],None,None,None,None,
                                                None,self.ids,self.clocks,self.outputs)
        self.assertEqual((same,pending),(p,[]))
        self.assertIn('signed',holds[0]['reason'])
        stale = deepcopy(p)
        stale['stages'][-1]['inputs'].reverse()
        with self.assertRaises(ValueError):
            self.offer(stale)
        self.outputs.reverse()
        with self.assertRaises(ValueError):
            self.offer(self.doc)

    def test_stale_unknown_wrong_or_missing_obligations(self):
        for fault in ('clock','owner','part','missing','duplicate','unknown','fault','foreign','visibility',
                      'retained','plate','image','alias','prop','layers'):
            args = deepcopy(self.args[self.outputs[0]])
            d,f,_,_,_,_,_,_,plates,ledger,_ = args
            if fault=='clock':d['clock']['fps'] = [48,1]
            if fault=='owner':d['expected']['parts'][0]['actor'] = 'foreign'
            if fault=='part':d['expected']['parts'][0]['name'] = 'foreign'
            if fault=='missing':d['associated'].pop('part-1')
            if fault=='duplicate':d['owed'].append('part-1')
            if fault=='unknown':d['unknown'].append('ambiguous')
            if fault=='fault':d['faults'].append('overlap')
            if fault=='foreign':d['candidate'] = dict(d['candidate'],version=2)
            if fault=='visibility':d['expected']['parts'][2]['state'] = 'out'
            if fault=='retained':ledger['layers'][1]['measurement']['all_zero'] = False
            if fault=='plate':plates['source-plate-0']['plate']['guide_i'] = 1
            if fault=='image':d['image'] = dict(d['image'],sha256='c'*64)
            if fault=='alias':d['associated']['part-1']['region'] = 'region-0'
            if fault=='prop':f['prop_units']['extra'] = {}
            if fault=='layers':d['bound_to']['layers'] = []
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T.frame(*args)


if __name__=='__main__':
    unittest.main()
