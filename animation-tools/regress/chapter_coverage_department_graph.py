"""Actual closed coverage declaration / loader with two unrelated static
source graphs. Inert JSON metadata roots only; no images, PCM, keys or source
approval. Real chapter coverage replay tests remain separate.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import department_graph as DG,run as RUN,production_contract as PC,policy as PL
from series import chapter_coverage_record as C
from plan import chapter_scene_record as SR
from motion import worker as W
from types import SimpleNamespace as NS
def base(h,k):
    name='juniper' if not k else 'rowan';p=dict(name=name,fps=[24,48,60],stages=[]);owners={}
    def root(id,doc):
        f=h/(id+'.json');raw=W.canon(doc);f.write_bytes(raw);s=dict(id=id,department='intake',kind='data',files=[str(f)],assets={str(f):{'sha256':W.sha(raw),'is':'inert metadata-only static fixture'}})
        o=PC.source_outputs(s,h,PL.POLICY,ROOT)[0];p['stages'].append(s);owners[o['id']]=id;return o['id']
    def add(id,kind,path,worker,mode,ids,draft=True):
        s=dict(id=id,department='planning',needs=list(dict.fromkeys(owners[i] for i in ids)),inputs=ids,run=['{py}',worker,mode],makes=[dict(id=id,kind=kind,path=path)],diagnostic=draft)
        p['stages'].append(s);owners[id]=id;return id
    pkg=root('package',{'series':name,'chapter':2,'source':'Rina walks in a shop.' if not k else 'Niko runs from an orchard to a station.'})
    raw=[root('source-evidence-'+str(n),{'series':name,'fixture':n}) for n in range(3)]
    rec=add('chapter-source-record','chapter-source-record','chapter-source-record.json','plan/chapter_scene_record.py',SR.REPLAY,[pkg,*raw],False)
    research=add('series-research','series-research','series-research.json','series/research_record.py','series-research',[pkg,rec],False)
    src=add('story-source','story-source','story-source.json','studio/source_normalization.py','normalize-source',[pkg,rec],False)
    readers=[root('reader-'+str(n),{'series':name,'reader':n}) for n in range(3)]
    rd=add('story-reading','story-reading','story-reading.json','studio/source_normalization.py','normalize-reading',[pkg,src,*readers,rec],False)
    if not k:
        plan=add('original-plan','plan-2','plan.json','studio/source_normalization.py','compile-plan',[pkg,src,rd,*readers,rec,research],False);ids=[pkg,rec,research,plan]
    else:
        plan=add(SR.SOURCE,SR.SOURCE,SR.MODES[SR.SOURCE][1],'plan/chapter_scene_record.py',SR.SOURCE,[pkg,rec,src,rd])
        assembly=add(SR.KIND,SR.KIND,SR.MODES[SR.KIND][1],'plan/chapter_scene_record.py',SR.KIND,[pkg,rec,plan]);ids=[pkg,rec,research,plan,assembly]
    # Different source/series ancestry, named prior role permitted by actual
    # producer syntax; cannot stand in for current direct source or research.
    foreign=root('prior-package',{'series':'other-'+name,'chapter':1})
    prev=add('prior-chapter-source-record','chapter-source-record','prior-chapter-source-record.json','plan/chapter_scene_record.py',SR.REPLAY,[foreign,*raw],False)
    pr=add('prior-series-research','series-research','prior-series-research.json','series/research_record.py','series-research',[foreign,prev],False)
    q=dict(id='coverage-work',mode=C.MODE,needs=[owners[i] for i in ids],inputs=ids,params=dict(output_id='coverage-work'))
    return p,q,owners,pr,foreign
class Tests(unittest.TestCase):
    def test_two_actual_closed_department_graphs(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=(Path(td)/str(k)).resolve();h.mkdir();p,q,owners,pr,foreign=base(h,k)
                source={Path(f).resolve() for st in p['stages'] for f in st.get('files',[])};read=Path.read_bytes
                def no_read(path):
                    if path.resolve() in source:raise AssertionError('raw source read during graph declaration')
                    return read(path)
                with patch.object(Path,'read_bytes',no_read):
                    d=DG.extend(p,[q],h);g=d['project'];st=g['stages'][-1]
                    self.assertEqual(RUN.coordinator_mode(st),C.MODE);self.assertTrue(st['diagnostic']);self.assertEqual(st['makes'],[C.declaration('coverage-work')]);self.assertEqual(st['inputs'],q['inputs'])
                    self.assertEqual(DG.declaration(C.MODE,q['id'],q['params']),(C.WORKER,'planning',st['makes']))
                    path=h/'project.json';path.write_bytes(W.canon(g));self.assertEqual(RUN.load(path,None)[0],g)
                    for fault in ('missing','guard','foreign-research','foreign-package','wrong-kind','duplicate','wrong-output'):
                        z=copy.deepcopy(q)
                        if fault=='missing':z['inputs'].pop();z['needs'].pop()
                        elif fault=='guard':z['inputs'].pop()
                        elif fault=='foreign-research':z['inputs'][2]=pr;z['needs'][2]=owners[pr]
                        elif fault=='foreign-package':z['inputs'][0]=foreign;z['needs'][0]=owners[foreign]
                        elif fault=='wrong-kind':z['inputs'][-1]='story-reading';z['needs'][-1]=owners['story-reading']
                        elif fault=='duplicate':z['inputs'].append(z['inputs'][0])
                        else:z['params']['path']='fake.json'
                        with self.subTest(fault=fault):self.assertRaises((ValueError,KeyError),DG.extend,p,[z],h)
                    # Same direct RUN declaration cannot bypass DG checking.
                    for fault in ('nondraft','foreign','guard'):
                        bad=copy.deepcopy(g);z=bad['stages'][-1]
                        if fault=='nondraft':z['diagnostic']=False
                        elif fault=='foreign':z['inputs'][2]=pr;z['needs'][2]=owners[pr]
                        else:z['guard_inputs']=[z['inputs'].pop()]
                        path.write_bytes(W.canon(bad))
                        with self.subTest(fault=fault):self.assertRaises(RUN.Invalid,RUN.load,path,None)
                    fake=copy.deepcopy(p);next(x for x in fake['stages'] if x['id']=='series-research')['run']=['{py}','regress/chapter_coverage_department_graph.py']
                    self.assertRaisesRegex(ValueError,'foreign series research',DG.extend,fake,[q],h)
                    print(k,len(q['inputs']),C.MODE)
    def test_worker_role_refuses_before_source_replay(self):
        m=NS(d={'artifacts':{'pkg':{'kind':'data'},'rec':{'kind':'chapter-source-record'},'rr':{'kind':'series-research'},'p':{'kind':'plan-2'},'s':{'kind':SR.SOURCE},'a':{'kind':SR.KIND},'x':{'kind':'story-reading'}}})
        with patch.object(C,'registered_context',side_effect=AssertionError('signed source replay reached on wrong roles')) as context:
            for bad in (['pkg','rec','p'],['pkg','rec','rr','x'],['pkg','rec','rr','s','p'],['pkg','pkg','rec','rr','p']):
                self.assertRaises(ValueError,C.selected,m,None,None,bad)
            context.assert_not_called()
        self.assertTrue(C.roles(['data','chapter-source-record','series-research','plan-2']))
        self.assertTrue(C.roles(['data','chapter-source-record','series-research',SR.SOURCE,SR.KIND]))
        self.assertFalse(C.roles(['data','chapter-source-record','series-research',SR.KIND]))
if __name__=='__main__':unittest.main(verbosity=2)
