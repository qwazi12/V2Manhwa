"""Inert dictionaries only. No observer runs, frame data, grants or production authority."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'render')]
from studio import run as RUN
from render import ordinary_prop_readback as V

PC,PR,PP,NRA=V.PC,V.PR,V.PP,V.NRA


def pin(kind):
    return dict(id='test-'+kind,kind=kind,version=1,fp='a'*64,sha256=PC.digest(kind))


def fixture(requests=None,candidate_pin=None):
    """Invented metadata for structural checks, never enrolled or added to LIVE."""
    if requests is None:
        frames=[dict(clock=dict(rate=str(r),shot='s',n=n,i=n*(240//r)),props=[])
                for r in (24,48,60) for n in range(r//12)]
        requests=dict(format=PR.RULES,profile=PR.request_profile(dict(render_mode='ordinary-prop',stages=[])),
                      inputs=dict(request=pin('renderrequest')),frames=frames,declarations=[],
                      production_release=False,provider_authorized=False)
    if candidate_pin is None:
        candidate_pin=pin(PP.CANDIDATE)
    packet=dict(pin(PR.KIND),sha256=V.W.sha(V.W.canon(requests)+b'\n'))
    readback=dict(format=PP.RULES,kind=PP.PROOF,candidate=deepcopy(candidate_pin),
                  capability=pin(NRA.CAP),frames=[],production_release=False,
                  authority='ACTUAL_BLIND_VISIBLE_PROP_ONLY_NO_AMODAL_CONTACT_OR_RELEASE',
                  holds=['independent-amodal-and-rest-contact-scope-not-in-observer-protocol',
                         'whole-final-body-scene-semantic-review-required'])
    for j,f in enumerate(requests['frames']):
        e=f['clock']
        clock=dict(shot=e['shot'],frame=e['n'],i=e['i'],fps=[int(e['rate']),1])
        bound=dict(candidate=deepcopy(candidate_pin),request=deepcopy(requests['inputs']['request']),
                   ledger=pin(V.LED.KIND),scene=pin(PP.SCENE),prop_requests=deepcopy(packet),
                   expected_technical_sha256=PC.digest([]),canvas=[4,4],
                   visible_classes=dict(required=[['head','C']],allowed=[['background','C'],['head','C']]))
        regions=[dict(id='region'+str(k),part=part,side='C',material='synthetic',runs=[[8*k,8]],
                      samples=[dict(pixel=[0,k*2],rgb=[1,2,3])],landmarks={})
                 for k,part in enumerate(('head','background'))]
        ans=dict(format=NRA.ANSWER,canvas=[4,4],regions=regions,unknown=[],relations=[])
        parts=[dict(id='blind-native-render-answer',answer=ans)]
        receipt=dict(format='observation-2',observer='inert-unregistered',version='fixture',run='test-'+str(j),
                     units=[],picture=PC.digest(['picture',j]),pixels=PC.digest(['pixels',j]),
                     outputs=NRA.OB.digest(parts),artifact=NRA.OB.digest(bound),clock=NRA.OB._clock(clock))
        obs=dict(source='observer',observer=dict(name=receipt['observer'],version=receipt['version']),
                 parts=parts,receipt=receipt)
        readback['frames'].append(dict(clock=clock,image=dict(sha256=receipt['picture']),pixels_sha256=receipt['pixels'],
                                      owed=[],associated=[],observed=obs,bound_to=bound,
                                      absence=V.absence(ans,bound['canvas'])))
    return requests,readback,candidate_pin


class Tests(unittest.TestCase):
    def test_three_rates_measured_roster_and_no_live_authority(self):
        req,d,pin_=fixture()
        candidate=dict(rates={r:[] for r in ('24','48','60')})
        for frame in req['frames']:
            c=frame['clock']
            candidate['rates'][c['rate']].append({k:c[k] for k in ('n','i','shot')})
        groups=V.frame_groups(req,candidate,[])
        self.assertEqual(list(groups),[(r,n) for r,count in (('24',2),('48',4),('60',5)) for n in range(count)])
        self.assertTrue(all(group==[] for group in groups.values()))
        V.empty_readback(req,d,pin_)
        first=d['frames'][0]
        self.assertNotIn(NRA.digest(first['observed']),NRA.LIVE)
        ok,_=V.SW.current_trust(first['observed'],dict(picture_sha256=first['image']['sha256'],
            pixels_sha256=first['pixels_sha256']),first['clock'],first['bound_to'],[])
        self.assertFalse(ok)
        for rate in candidate['rates']:
            changed=deepcopy(candidate)
            changed['rates'][rate].pop()
            with self.assertRaises(ValueError):
                V.frame_groups(req,changed,[])
            changed=deepcopy(candidate)
            changed['rates'][rate][0]['shot']='other'
            with self.assertRaises(ValueError):
                V.frame_groups(req,changed,[])
        with self.assertRaises(ValueError):
            V.frame_groups(req,candidate,[dict(clock=req['frames'][0]['clock'],logical='unexpected')])

    def test_present_and_empty_frames_both_require_measurement(self):
        req=fixture()[0]
        candidate=dict(rates={r:[] for r in ('24','48','60')})
        for frame in req['frames']:
            c=frame['clock']
            candidate['rates'][c['rate']].append({k:c[k] for k in ('n','i','shot')})
        f=req['frames'][0]
        unit=dict(logical='prop:item',scope_sha256=PC.digest('scope'))
        f['props']=[unit]
        z=candidate['rates']['24'][0]
        z.update(time=[0,1],t_ns=0,image_sha256=PC.digest('file'),decoded_bgr_sha256=PC.digest('pixels'))
        row=dict(unit,clock=dict(f['clock'],time=[0,1],t_ns=0),
                 image_sha256=z['image_sha256'],decoded_bgr_sha256=z['decoded_bgr_sha256'])
        groups=V.frame_groups(req,candidate,[row])
        self.assertEqual(groups['24',0],[row])
        self.assertEqual(groups['24',1],[])
        for rows in ([],[row,row],[dict(row,scope_sha256='a'*64)],[dict(row,decoded_bgr_sha256='a'*64)]):
            with self.assertRaises(ValueError):
                V.frame_groups(req,candidate,rows)

    def test_missing_repeated_reordered_and_foreign_evidence(self):
        source=fixture()
        for name,change in {
            'no observations':lambda frames:frames.clear(),
            'missing':lambda frames:frames.pop(),
            'reordered':lambda frames:frames.reverse(),
            'repeated':lambda frames:frames.__setitem__(1,frames[0]),
            'absent proof':lambda frames:frames[0].pop('absence'),
            'changed evidence':lambda frames:frames[0]['absence'].update(covered_pixels=0),
            'stale pixels':lambda frames:frames[0].update(pixels_sha256='0'*64),
            'another scene':lambda frames:frames[0]['bound_to']['scene'].update(id='foreign'),
            'another observer':lambda frames:frames[0]['observed']['observer'].update(name='other'),
            'reused run':lambda frames:frames[1]['observed']['receipt'].update(run='test-0'),
            'added prop':lambda frames:frames[0].update(owed=['unexpected']),
        }.items():
            args=deepcopy(source)
            change(args[1]['frames'])
            with self.subTest(name=name),self.assertRaises(ValueError):
                V.empty_readback(*args)
        req,d,p=source
        for changed in (dict(d,holds=[]),dict(d,authority='release'),dict(d,production_release=True)):
            with self.assertRaises(ValueError):
                V.empty_readback(req,changed,p)
        with self.assertRaises(ValueError):
            V.empty_readback(req,d,dict(p,id='other'))
        with self.assertRaises(ValueError):
            V.empty_readback(dict(req,declarations=[{}]),d,p)
        with self.assertRaises(ValueError):
            V.empty_readback(dict(req,frames=req['frames'][:-1]),d,p)

    def test_visible_requirements_come_from_the_native_frame(self):
        req,d,p=fixture()
        f=req['frames'][0]
        part=dict(name='head',side='C',state='visible')
        entry=dict(shot='s',n=0,i=0,parts=[part,dict(part,state='out')])
        plan=dict(expected={'24':[entry]},layers=[dict(kind='background')])
        v=d['frames'][0]
        classes=V._visible_classes(plan,f['clock'])
        self.assertEqual(classes,v['bound_to']['visible_classes'])
        entry['parts'][1]['state']='partial'
        with self.assertRaises(ValueError):
            V._checked_absence(v['observed'],dict(v['bound_to'],visible_classes=V._visible_classes(plan,f['clock'])))
        with self.assertRaises(ValueError):
            V._visible_classes(plan,dict(f['clock'],shot='other'))

    def test_missing_unknown_foreign_and_incomplete_independent_regions(self):
        v=fixture()[1]['frames'][0]
        for name,change in {
            'no observations':lambda a:a.update(regions=[]),
            'gap':lambda a:a['regions'][0].update(runs=[[0,7]]),
            'overlap':lambda a:a['regions'][0].update(runs=[[0,9]]),
            'uncertain identity':lambda a:a.update(unknown=[NRA.CIO.UNKNOWN[0]]),
            'unknown class':lambda a:a['regions'][0].update(part='unknown'),
            'unknown material':lambda a:a['regions'][0].update(material='unknown'),
            'foreign class':lambda a:a['regions'][0].update(part='other'),
            'unseen actor':lambda a:a['regions'][0].update(part='background'),
            'visible prop':lambda a:a['regions'][0].update(part='prop:item'),
            'unsampled':lambda a:a['regions'][0].update(samples=[]),
            'wrong sample':lambda a:a['regions'][0]['samples'][0].update(pixel=[0,3]),
            'uncertain':lambda a:a.update(relations=[dict(a='region0',b='region1',state='unknown')]),
        }.items():
            obs=deepcopy(v['observed'])
            change(obs['parts'][0]['answer'])
            with self.subTest(name=name),self.assertRaises(ValueError):
                V._checked_absence(obs,v['bound_to'])


if __name__=='__main__':
    unittest.main(verbosity=2)
