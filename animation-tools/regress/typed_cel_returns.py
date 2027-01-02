"""Inert drawing metadata only. No pictures, worker runs, signatures or receipts issued."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import production_cels as F, character_setup as H
from studio import typed_cel_returns as T
from manifest import reviewable

P, PC, DG, RUN, J = T.P, T.PC, T.DG, T.RUN, T.J


def fixture():
    numeric,selected,guards,*_ = F.data()
    j, = numeric['jobs']
    scene = dict(actors=[j['actor']],clock=dict(rates=[24,48,60],native_samples=21,editorial_offset_native=0),
        shots=[dict(id=j['shot'],native_range=[0,20],editorial_native_range=[0,20],
                    exports={'24':[0,2],'48':[0,4],'60':[0,5]})],
        orders=[dict(role=key,id='local-'+key,order_sha256=PC.digest(key),rate=None,
                     applicable=True,coordinator=mode)
                for key,mode in [('cel-sequence',T.IO.SEQ),('cel-returns','returns')]])
    picture = dict(actors={j['actor']:dict(parts=[dict(id=j['layer'],name=j['part'],side=j['side'])])})
    jobs = []
    for tick in (0,4,5,8,10,12,15,16):
        blank = dict(j,i=tick,disposition='TRANSPARENT_ONLY',state='absent',expected=None,
                     drawing=None,drawn_i=None,geometry=None)
        blank['id'] = P.digest({k:v for k,v in blank.items() if k not in ('id','uses')})
        blank['uses'] = [dict(rate=str(rate),shot=j['shot'],i=tick,frame=tick//(240//rate))
                         for rate in scene['clock']['rates'] if tick%(240//rate)==0]
        jobs.append(blank)
    numeric['jobs'] = jobs
    return scene,P.recipe(numeric,selected,guards),picture


class Tests(unittest.TestCase):
    def test_required_exact_uses_and_dispositions(self):
        scene,jobs,picture = fixture()
        current = T.coverage(scene,jobs,picture)
        self.assertEqual(len(current['jobs']),8)
        for fault in ('omitted','repeat','frame','rate','extra','later-shot','part','pack','hidden'):
            bad = deepcopy(current)
            row = bad['jobs'][0]
            if fault=='omitted':
                bad['jobs'].pop()
            elif fault=='repeat':
                row['uses'].append(row['uses'][0])
            elif fault=='frame':
                row['uses'][0]['frame'] = 1
            elif fault=='rate':
                row['uses'].pop()
            elif fault=='extra':
                bad['jobs'].append(dict(row,i=1))
            elif fault=='later-shot':
                row['shot']='foreign'
            elif fault=='part':
                row['part']='foreign'
            elif fault=='pack':
                row['design']=F.pin('other','asset-pack')
            else:
                row['drawing']='hidden'
            for j in bad['jobs']:
                j['id'] = P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
            forged = P.recipe(bad,jobs['selected_inputs'],jobs['guard_inputs'])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T.coverage(scene,forged,picture)

    def test_receipt_contract_only(self):
        _,_,_,jobs,x,d,terminal,charge = F.data()
        settlement = dict(format='provider-art-settlement-witness-1',project=x['project'],
            identity={'project':x['project']},authorization_sha256=x['authorization_sha256'],
            **{k:d[k] for k in ('attempt_id','reservation_event_sha256','terminal_event_sha256',
                                'terminal_attestation','charge_evidence','terminal_evidence')})
        ids = {k:d[k]['id'] for k in T.CD.EVIDENCE}
        pins = {i:d[k] for k,i in ids.items()}
        row, = d['files']
        raw = {row['job']:row['raw']['id']}
        pins[row['raw']['id']] = row['raw']
        def check(delivery=d, bill=charge, content=terminal, settled=settlement, current=pins):
            T.receipt_metadata(jobs,current,raw,ids,set(raw.values()),delivery,x,content,bill,settled)
        check()
        for fault in (dict(delivery=dict(d,files=[])),dict(delivery=dict(d,fixture=True)),
                      dict(content=dict(terminal,files=[])),dict(bill=dict(charge,charged_micro=1)),
                      dict(settled=dict(settlement,attempt_id='other')),
                      dict(current={**pins,row['raw']['id']:dict(row['raw'],version=2)})):
            with self.assertRaises(ValueError):
                check(**fault)

    def test_closed_aggregates_are_never_live_evidence(self):
        scene,jobs,picture = fixture()
        numeric = T.coverage(scene,jobs,picture)
        h = H.Tests.home(self)
        worker,dept,makes = DG.declaration('jobs','jobs',dict(output_id='jobs',scoped=True))
        project = dict(name='inert',fps=[24,48,60],stages=[dict(id='jobs',department=dept,
                       run=['{py}',worker,'jobs'],makes=makes,needs=[],inputs=[],guard_inputs=[])])
        def graph(doc):
            return PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        requests = []
        for n,j in enumerate(jobs['jobs']):
            i = 'blank-'+str(n)
            requests.append(dict(id=i,mode=T.CD.TRANSPARENT,needs=['jobs'],inputs=['jobs'],
                                 params=dict(output_id=i,job=j)))
        p = DG.extend(project,requests,h)['project']
        for bad in (dict(p,stages=p['stages'][:-1]),deepcopy(p)):
            if len(bad['stages'])==len(p['stages']):
                bad['stages'][-1]['makes'][0]['frames']=[1,2]
            with self.assertRaises(ValueError):
                T.selection(graph(bad),'jobs',numeric)
        for mode in (T.IO.SEQ,'returns'):
            g = graph(p)
            found = T.selection(g,'jobs',numeric)
            q = T.next_request(g,scene,found)
            self.assertEqual(q['mode'],mode)
            self.assertEqual(set(found['cels'].values()),{r['id'] for r in requests})
            p = DG.extend(p,[q],h)['project']
            self.assertTrue(RUN.media_stage(p['stages'][-1]))
            bad = deepcopy(p)
            st = bad['stages'][-1]
            st['guard_inputs'] = [st['inputs'].pop(1)]
            with self.assertRaises(ValueError):
                T.selection(graph(bad),'jobs',numeric)
        self.assertIsNone(T.next_request(graph(p),scene,T.selection(graph(p),'jobs',numeric)))
        doc,new,holds = T.after_jobs(None,p,h,PC.digest(p),[],graph(p),{}, {},[])
        self.assertEqual((doc,new),(p,[]))
        self.assertIn('signed',holds[0]['reason'])


def absent_fixture():
    _,jobs,_ = fixture()
    hand = jobs['jobs'][0]
    arm = dict(deepcopy(hand),part='arm',layer='arm')
    arm['id'] = P.digest({k:v for k,v in arm.items() if k not in ('id','uses')})
    group,rows = {},{}
    for j in (hand,arm):
        group[j['actor'],j['part']] = j
        i = 'blank-'+j['part']
        record = dict(F.pin(i),draft=False)
        record.update(T.CD.declaration(T.CD.TRANSPARENT,i,j))
        rows[j['id']] = j,record,dict(visible_pixels=0,bbox=None,decoded_bgra_sha256='d'*64),None
    actor = hand['actor']
    edge = dict(child=hand['part'],parent=arm['part'],joint='wrist',kind='shared-native-joint')
    rates = [u['rate'] for u in hand['uses']]
    prep = dict(frames={(r,hand['shot'],0):group for r in rates},jobset_digest=P.digest(jobs),
                roster={actor:{j['part']:j for j in group.values()}},
                adjacency={actor:[edge]},skeleton_sha={actor:'a'*64})
    q = dict(version=P.CJ.VERSION,shot=hand['shot'],i=0,rates=rates[:1],jobset_sha256=prep['jobset_digest'],
             coverage_complete=True,missing_job_ids=[],findings=[],required_join_count=0,measured_join_count=0)
    return prep,rows,rates,q


def seam_fixture():
    prep,rows,rates,q = absent_fixture()
    (name,exact), = J.absent_pairs(prep,rows,rates,q)
    del exact['cels'],exact['decoded_bgra_sha256']
    exact.update(alpha_sha256=['a'*64,'b'*64],drawn_i=0,joint_pixel=[4,4],
                 joint_world_m=[0,0,2],joint_depth_m=2)
    metrics = dict(gap_px=0,strong_gap_px=0,expected_gap_px=0,actual_overlap_px=14,expected_overlap_px=14,
                   uncovered_expected_bridge_share=0,third_part_bridge_pixels=0,local_a_pixels=20,
                   local_b_pixels=25,expected_joint_nearest_px=[1,1],actual_joint_nearest_px=[1,1],
                   gap_limit_px=4,eligible_geometric_failure=True,both_connector_centres_lost=False)
    join = P.CJ.issue('NEEDS REVIEW',name,'Review needed',metrics,exact)
    pin = F.pin('jobs',P.JOB_KIND)
    scope = dict(native_tick=0,shot=q['shot'],rates=rates,join=join,jobset=pin)
    unit = '/'.join((q['shot'],'0',','.join(rates),name))
    row = dict(rule='CELV-05',entity='returns',verdict='NEEDS REVIEW',unit_id=unit,units=[unit],
               missing_units=[],evidence=dict(kind='proxy'),visual_scope=scope,visual_scope_sha256=P.digest(scope))
    answer = dict(unit=unit,scope_sha256=row['visual_scope_sha256'],verdict='PASS',
                  observed='Example only. The two contours meet at the wrist.')
    return row,pin,answer


class JointTests(unittest.TestCase):
    def test_absent_pair_data_is_never_an_approval(self):
        prep,rows,rates,q = absent_fixture()
        (name,scope), = J.absent_pairs(prep,rows,rates,q)
        self.assertEqual(scope['jobs'],list(rows))
        self.assertEqual(scope['cels'],[P.pin(a) for _,a,_,_ in rows.values()])
        with self.assertRaises(ValueError):
            J.absent_frame(None,prep,rows,rates,q)
        fault = dict(q,findings=[P.CJ.issue('FAIL',name,'missing pixels')])
        self.assertIs(J.absent_frame(None,prep,rows,rates,fault),fault)
        for bad in (dict(q,missing_job_ids=list(rows)),dict(q,coverage_complete=False),
                    dict(q,jobset_sha256='1'*64),dict(q,measured_join_count=1),dict(q,rates=['48'])):
            with self.assertRaises(ValueError):
                J.absent_pairs(prep,rows,rates,bad)
        with self.assertRaises(ValueError):
            J.absent_pairs(prep,{},rates,q)
        for mutation in ('missing','foreign','repeated','topology','hidden','substitute','bbox',
                         'digest','foreign-digest','draft','frame','rate','pixels','drawing'):
            b,l,r,v = deepcopy((prep,rows,rates,q))
            hand,a,m,_ = next(iter(l.values()))
            edges = b['adjacency'][hand['actor']]
            if mutation=='missing':
                edges.clear()
            elif mutation=='foreign':
                edges[0]['parent'] = 'unrelated'
            elif mutation=='repeated':
                edges.append(edges[0])
            elif mutation=='topology':
                edges[0]['kind'] = 'ambiguous-parent'
            elif mutation=='hidden':
                hand['state'] = 'visible'
            elif mutation=='substitute':
                a['draws']['part'] = 'arm'
            elif mutation=='bbox':
                m['bbox'] = [0,0,1,1]
            elif mutation=='digest':
                m['decoded_bgra_sha256'] = ''
            elif mutation=='foreign-digest':
                m['decoded_bgra_sha256'] = 'a'*64
            elif mutation=='draft':
                a['draft'] = True
            elif mutation=='frame':
                hand['uses'][0]['frame'] = 1
            elif mutation=='rate':
                r.pop()
            elif mutation=='pixels':
                m['visible_pixels'] = 1
            else:
                hand['drawing'] = 'hidden'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                J.absent_pairs(b,l,r,v)

    def test_unsigned_review_does_not_clear_a_join(self):
        row,pin,answer = seam_fixture()
        self.assertEqual(J.evidence([row],pin,[answer]),[dict(answer,rule=J.GATE)])
        prep,rows,rates,q = absent_fixture()
        audit = dict(q,required_join_count=1,measured_join_count=1,findings=[row['visual_scope']['join']])
        self.assertIs(J.absent_frame(None,prep,rows,rates,audit),audit)
        for bad in (dict(audit,required_join_count=2),dict(audit,measured_join_count=0)):
            with self.assertRaises(ValueError):
                J.absent_frame(None,prep,rows,rates,bad)
        a = dict(id='returns',kind=P.RETURN_KIND)
        pending, = J.independent(None,None,a,pin,[row],1)
        self.assertEqual(pending['verdict'],'NEEDS REVIEW')
        self.assertFalse(reviewable(pending))
        self.assertEqual(J.evidence([pending],pin,[answer]),[dict(answer,rule=J.GATE)])
        for rows,count in (([],0),([row],2),([row,row],2)):
            with self.assertRaises(ValueError):
                J.independent(None,None,a,pin,rows,count)
        failed = [dict(row,verdict='FAIL')]
        self.assertIs(J.independent(None,None,a,pin,failed,1),failed)
        for bad in ([],[row],[dict(row,verdict='PASS')],[dict(row,verdict='PASS',evidence=dict(kind='measured'))]):
            with self.assertRaises(ValueError):
                J.replay(None,a,pin,{},bad)
        for answers in ([],[answer,answer],[dict(answer,unit='foreign')],[dict(answer,scope_sha256='c'*64)],
                        [dict(answer,verdict='UNSURE')],[dict(answer,observed='Unsure about this seam')],
                        [dict(answer,verdict='FAIL')]):
            with self.assertRaises(ValueError):
                J.evidence([row],pin,answers)
        with self.assertRaises(ValueError):
            J.evidence([row],dict(pin,version=2),[answer])

    def test_uncertain_and_failed_geometry_cannot_be_reviewed_away(self):
        row,pin,answer = seam_fixture()
        for patch in (dict(gap_px=None),dict(strong_gap_px=None),dict(local_b_pixels=0),
                      dict(expected_joint_nearest_px=[None,1]),dict(both_connector_centres_lost=True),
                      dict(gap_px=9,uncovered_expected_bridge_share=.9)):
            bad = deepcopy(row)
            bad['visual_scope']['join']['metrics'].update(patch)
            bad['visual_scope_sha256'] = P.digest(bad['visual_scope'])
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                J.evidence([bad],pin,[dict(answer,scope_sha256=bad['visual_scope_sha256'])])
        for mutation in ('job','alpha','depth','actor','failure','rates','unit'):
            bad = deepcopy(row)
            scope = bad['visual_scope']
            exact = scope['join']['exact']
            if mutation=='job':
                exact['jobs'][1] = exact['jobs'][0]
            elif mutation=='alpha':
                exact['alpha_sha256'].pop()
            elif mutation=='depth':
                exact['joint_depth_m'] = .05
            elif mutation=='actor':
                exact['actor'] = 'other'
            elif mutation=='failure':
                scope['join']['verdict'] = 'FAIL'
            elif mutation=='rates':
                scope['rates'].pop()
            else:
                bad['units'] = ['other']
            bad['visual_scope_sha256'] = P.digest(scope)
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                J.evidence([bad],pin,[dict(answer,scope_sha256=bad['visual_scope_sha256'])])


if __name__=='__main__':
    unittest.main(verbosity=2)
