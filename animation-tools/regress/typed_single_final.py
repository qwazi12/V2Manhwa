"""Unsigned one-scene declarations only. No codec, review or media worker runs."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_stems as B, typed_single_state as ST
from studio import chapter_visual_requests as CV, typed_final_requests as T

M,F,G = T.M,T.F,B.graph_for


def fixture(test):
    """Exact sound and state requests, inert local picture and scene records."""
    h,p,scope,orders = ST.fixture(test,B.fixture(test))
    doc,pending,holds = T.ST.global_batch(p,h,G(p,h),scope,orders)
    test.assertFalse(holds)
    q, = pending
    p,scope = doc,B.repin(doc,scope)
    graph = G(p,h)
    row, = scope[T.S.TP.FIELD]
    sound = T.S.record_bindings(p,h,graph,scope,orders)
    local = dict(sound['local'],camera=row['camera'],state_join=q['inputs'][1])
    stages = list(p['stages'])
    owners = {o['id']:sid for sid,items in graph[1].items() for o in items}
    def placeholder(i,kind,rate=None):
        o = dict(id=i,kind=kind,path=i+'.json')
        if rate is not None:
            o['fps'] = rate
        stages.append(dict(id=i,department='planning',run=['{py}','plan/schema.py'],makes=[o]))
        owners[i] = i
        return i
    local['rendered'] = placeholder('inert-rendered',T.CSCO.TYPED_PROP['rendered'])
    local['native_obligation_intent'] = placeholder('inert-native-intent','native-obligation-intent')
    local['scene_completion'] = placeholder('inert-record',T.CSCO.KIND)
    local['clips'] = {str(r):placeholder('inert-video-'+str(r),'ordinary-prop-visual-video',r)
                      for r in T.FR.RATES}
    def add(where,label,mode,ids,params=None):
        test.assertEqual(where,'global')
        i = 'inert-'+label
        worker,dept,makes = T.DG.declaration(mode,i,dict(params or {},output_id=i))
        stages.append(dict(id=i,department=dept,run=['{py}',worker,mode],makes=makes,
            needs=[owners[j] for j in ids],inputs=ids,guard_inputs=[],retries=0))
        owners[i] = i
        return i
    current = dict(native_obligation_intent=local['native_obligation_intent'],rendered=local['rendered'],
                   **{'video_'+k:i for k,i in local['clips'].items()})
    visual = CV.extend_global_requests(add,row['metric_work'],[dict(local,current_visual=current)],
                                       [row['scene']])['roles']
    return h,dict(p,stages=stages),row,local,sound,visual


class Tests(unittest.TestCase):
    def test_original_final_resume_and_holds(self):
        h,p,row,local,sound,visual = fixture(self)
        args = (row,local,sound,visual)
        graph = G(p,h)
        doc,pending,ordered,bound,existing = T.batch(p,h,graph,*args)
        self.assertEqual(existing,[])
        self.assertEqual([q['mode'] for q in pending],[*M.MODES,F.REVIEW]*3+[F.COMPLETE])
        self.assertEqual(list(ordered),[24,48,60])
        self.assertEqual(bound,T.PUB.declaration_scope(doc))
        self.assertIs(bound['production_release'],False)
        self.assertIs(bound['owner_release_required'],True)
        state, = [o['id'] for outputs in graph[1].values() for o in outputs if o['kind']==M.STATE]
        self.assertEqual(bound['common_roles']['state_admission'],state)
        prefix = p
        for n in range(len(pending)):
            prefix,current = T._next(prefix,doc,pending[n:])
            self.assertEqual(current,[pending[n]])
            self.assertEqual(prefix['stages'][-1]['id'],current[0]['id'])
        self.assertEqual(prefix,doc)
        for n,r in enumerate(T.FR.RATES):
            a,o,d,w = pending[n*4:n*4+4]
            self.assertEqual(a['inputs'],ordered[r])
            self.assertEqual(o['inputs'],ordered[r]+[a['id']])
            self.assertEqual(d['inputs'],o['inputs']+[o['id']])
            self.assertEqual(w['inputs'],[a['id'],o['id'],d['id']])
            self.assertTrue(all(q['params']['fps']==r for q in (a,o,d,w)))
            ids = dict(zip(M.BASE,a['inputs']))
            self.assertEqual(ids['visual_clip'],visual['rates'][str(r)]['clip'])
            self.assertEqual(ids['audio_pcm'],sound['global_roles']['audio_pcm'])
        self.assertEqual(pending[-1]['inputs'],[q['id'] for q in pending[3:-1:4]])
        for n in (5,13):
            partial = dict(doc,stages=doc['stages'][:len(p['stages'])+n])
            replay = T.batch(partial,h,G(partial,h),*args)
            self.assertEqual(replay,(doc,pending[n:],ordered,bound,[q['id'] for q in pending[:n]]))
        same,requests,holds = T.after_visual(None,p,h,'0'*64,[],graph,{}, {},local,sound,visual)
        self.assertEqual((same,requests),(p,[]))
        self.assertEqual(holds[0]['scope'],'typed-final')

        for fault in ('missing','swapped','repeated','foreign','guards','origin','record','state'):
            with self.subTest(fault=fault):
                z,s,v = deepcopy((local,sound,visual))
                rates = v['rates']
                g = graph
                if fault=='missing':
                    del rates['60']
                elif fault=='swapped':
                    rates['24'],rates['48'] = rates['48'],rates['24']
                elif fault=='repeated':
                    rates['60']['review'] = rates['24']['review']
                elif fault=='foreign':
                    s['global_roles']['audio_master'] = s['local']['effects_master']
                elif fault=='record':
                    z['scene_completion'] = z['rendered']
                elif fault=='guards':
                    g = (*graph[:5],dict(graph[5]))
                    g[5][s['global_roles']['audio_pcm']] = {}
                else:
                    st = v['visual_admission'] if fault=='origin' else bound['common_roles']['state_admission']
                    by = dict(graph[0])
                    by[st] = dict(by[st],inputs=[row['plan'],*by[st]['inputs'][1:]])
                    g = (by,*graph[1:])
                with self.assertRaises((ValueError,KeyError)):
                    T._inputs(g,row,z,s,v)
        changed = deepcopy(doc)
        changed['stages'][-1]['inputs'].reverse()
        with self.assertRaises(ValueError):
            T.batch(changed,h,G(changed,h),*args)


if __name__ == '__main__':
    unittest.main()
