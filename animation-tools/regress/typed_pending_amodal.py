"""Inert private order metadata only. No observer, receipt, mask or approval."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from regress.source_fixture_helpers import pin
from studio import typed_pose_requests as T

P,PC,I = T.P,T.PC,T.I


def fixture():
    assembly = pin('assembly',P.AP.JOBS)
    picture = pin('picture',P.AP.PICTURE)
    item = dict(job=PC.digest('pose'),clock=dict(shot='articulation',frame=0,i=0,fps=[24,1]),
                pose_binding={k:PC.digest(k) for k in ('motion','skeleton','camera','plan','sheet')},
                layers=[])
    layers = {}
    for side in ('L','R'):
        group = dict(actor='private-actor',side=side,part='hand',job=PC.digest(side))
        item['layers'].append(group)
        ident = 'layer-'+side
        d = P.PR.declaration(P.PR.LAYER_MODE,ident,group['job'],group)
        layers[P._unit(group)] = dict(pin(ident,P.AP.LAYER,PC.digest(ident)),draft=False,draws=d['draws'])
    roster = P.AP.layer_roster(item,list(layers.values()))
    job = dict(format=I.AO.JOB_RULE,job=item['job'],clock=item['clock'],
               bound=P.AO.AS.observation_artifact(dict(item['pose_binding'],layers=roster)),
               layers=[I.CEL.pin(x) for x in layers.values()],units=sorted(layers),
               picture=deepcopy(picture),job_set=deepcopy(assembly),picture_path='private-path',
               observer=None,status='HELD_NO_UNIQUE_REAL_ENROLLED_OBSERVER',
               provider_authorized=False,production_release=False)
    observer = pin('observer',I.AO.JOB,I.W.sha(I.W.canon(job)+b'\n'))
    return dict(project='fixture',event='old',item=item,job=job,observer=observer,
                assembly=assembly,picture=picture,layers=layers)


class Tests(unittest.TestCase):
    def test_exact_missing_only_and_no_authority(self):
        f = fixture()
        orders = T._amodal_orders(**f)
        self.assertEqual([q['unit'] for q in orders],f['job']['units'])
        for q in orders:
            layer = I.CEL.pin(f['layers'][q['unit']])
            self.assertEqual(q['layer'],layer)
            self.assertEqual(q['scope_sha256'],I.scope_digest(f['project'],f['event'],
                             f['observer'],layer,f['picture']))
            self.assertEqual(q['evaluator_inputs'],[f['picture'],f['assembly']])
            self.assertEqual(q['packet_review'],P.AMI.PACKET_REVIEW)
            self.assertEqual(q['required_review'],I.AO.AMODAL_REVIEW)
            self.assertEqual(q['status'],'HELD_UNTIL_INDEPENDENT_SOURCE_AND_REVIEW')
            for k in ('renderer_mask_allowed','execution_authorized','media_authorized',
                      'provider_authorized','production_release'):
                self.assertIs(q[k],False)
        self.assertNotIn(b'private-path',PC.canon(orders))
        found = {q['scope_sha256']:None for q in orders}
        self.assertEqual(T._intake_rows(orders,found),([],orders))
        a,b = found
        found[a] = PC.digest('first')
        rows,waiting = T._intake_rows(orders,found)
        self.assertEqual((rows,waiting),([],[orders[1]]))
        hold = T.PendingAmodal(waiting)
        self.assertEqual(len(hold.orders),1)
        for field in ('private-path','private-actor',b,'layer-R'):
            self.assertNotIn(field,str(hold))
            self.assertNotIn(field,repr(hold))
        found[b] = PC.digest('second')
        rows,waiting = T._intake_rows(orders,found)
        self.assertEqual(waiting,[])
        self.assertEqual(rows,[I.proposal(q['scope_sha256'],found[q['scope_sha256']],
                               [f['observer']['id'],q['layer']['id'],f['picture']['id']])
                               for q in orders])
        # Neither the held template nor a matching filename enrolls an observer.
        with self.assertRaises(P.ACQ.Hold):
            P.ACQ.enrolled(f['job'])

    def test_missing_swapped_foreign_or_renewed(self):
        f = fixture()
        orders = T._amodal_orders(**f)
        a,b = [q['scope_sha256'] for q in orders]
        for found in ({a:None},{a:None,PC.digest('foreign'):None},{a:a,b:a},{a:None,b:'bad'}):
            with self.assertRaises(ValueError):
                T._intake_rows(orders,found)
        renewed = T._amodal_orders(**dict(f,event='renewed'))
        with self.assertRaises(ValueError):
            T._intake_rows(renewed,{a:None,b:None})
        left,right = f['layers']
        for fault in ('missing','swapped','mask','picture','assembly','observer','clock','bool'):
            d = deepcopy(f)
            if fault=='missing':
                del d['layers'][left]
            elif fault=='swapped':
                d['layers'] = {left:d['layers'][right],right:d['layers'][left]}
            elif fault=='mask':
                d['layers'][left]['kind'] = P.PR.RENDER_MASK
            elif fault=='clock':
                d['item']['clock'] = dict(d['item']['clock'],frame=1)
            elif fault=='bool':
                d['picture']['version'] = True
            else:
                d[fault]['sha256'] = PC.digest('foreign')
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T._amodal_orders(**d)


if __name__=='__main__':
    unittest.main()
