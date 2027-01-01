"""Two real numerical source-to-guide pipelines; no media/provider."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
from f5_performance_exposure import fixture,CASES,raw
from f6_motion import numeric_skeleton
from finish import performance_work_orders as PO,performance_exposure as PE,native_guides as NG
from studio.manifest import Manifest
import keys

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.roots=[];cls.controls=[]
        for idx,case in enumerate(CASES):
            folder=Path(cls.tmp.name).resolve()/str(idx);folder.mkdir()
            # Unique skeleton identities in the actual registry; no generic
            # shared image/name alias to satisfy actor check.
            paths={};skels={}
            for a,(body,*rest) in case['actors'].items():
                p=Path(numeric_skeleton(folder,body));sk=json.loads(p.read_bytes());sk['character']=a
                p.write_bytes(raw(sk));paths[body]=str(p);skels[a]=sk
            docs,_=fixture(case,paths)
            trust,_=keys.make(Path(cls.tmp.name).resolve()/(str(idx)+'-keys'),{'owner':'owner'})
            m=Manifest(folder/'manifest.json',project='performance-original-'+str(idx),trust=trust)
            def put(i,kind,data,parents=(),draft=False):
                path=folder/(i+('.txt' if i=='source' else '.json'));path.write_bytes(data if type(data) is bytes else raw(data));m.register(i,kind,path.name,parents=parents,draft=draft)
            put('source','data',docs['source']);put('plan','plan-2',docs['plan'],['source']);put('stage','stage',docs['stage'],['plan'])
            skids=[]
            for a,sk in skels.items():
                i='sk-'+a;skids.append(i);put(i,'skeleton',sk)
            put('motion','motion',docs['motion'],['stage',*skids]);put('camera','camera',docs['camera'],['stage','motion'])
            put('shots','shot-plan',docs['shots'],['plan','stage','motion']);put('xsheet','xsheet',docs['xsheet'],['motion','shots'])
            h={k:m.d['artifacts'][k]['sha256'] for k in ('motion','camera','xsheet')};h['skeletons']={a:m.d['artifacts']['sk-'+a]['sha256'] for a in skels}
            picture=NG.LP.build(*[json.loads(docs[k]) for k in ('motion','camera','xsheet')],skels,(160,120),hashes=h)
            put('picture','picture-plan',picture,['motion','camera','xsheet',*skids])
            roles=dict(source='source',plan='plan',stage='stage',motion='motion',camera='camera',shots='shots',xsheet='xsheet',packs={})
            perf=PE.compile_registered(m,**roles);put('performance','performance-exposure',perf,[*roles.values()][:-1],True)
            s=json.loads(docs['stage']);shot=s['shots'][0];lo=shot['i'][0];hi=min(lo+11,shot['i'][1]);ranges=[dict(shot=shot['id'],i=[lo,hi])]
            changed=next(d for rows in perf['drawings'].values() for d in rows if d['role']==case['role'] and d['i']>=hi)
            ranges.append(dict(shot=changed['shot'],i=[changed['i'],changed['i']+1]))
            put('scope','data',dict(format=NG.SCOPE,ranges=ranges))
            parents=['stage','motion','camera','xsheet','picture',*skids,'scope']
            guide=NG.prepare(m,parents,R,{})
            put('guide','native-guides',guide,parents,True)
            cls.controls.append((m,roles,perf,guide,docs,skels))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_registered_guides_and_unique_native_destinations(self):
        for m,roles,perf,guide,docs,skels in self.controls:
            d=PO.prepare(m,'performance','guide',R,{},roles=roles)
            self.assertTrue(PO.verify(m,raw(d),'performance','guide',R,{},roles=roles))
            self.assertFalse(d['provider_authorized']);self.assertFalse(d['art_approved']);self.assertFalse(d['production_eligible'])
            self.assertEqual(len({tuple(x['destination']) for x in d['jobs']}),len(d['jobs']))
            self.assertEqual(d['body_jobs_duplicated'],0)
            self.assertTrue(all(j['base_job'] is None and j['production_blocking'] for j in d['jobs']))
            self.assertTrue(any(len(j['uses'])>1 for j in d['jobs']))
            self.assertTrue(any(j['role']=='head' and j['expression']['role'] in ('relief','fear') and j['missing_refs'] for j in d['jobs']))
            for f in guide['frames']:
                for a in skels:
                    rows=[j for j in d['jobs'] if j['i']==f['i'] and j['actor']==a]
                    self.assertEqual(len(rows),33) # head, palms and 30 digit segments
                    self.assertEqual(sum(j['part']=='head' for j in rows),1)
                    self.assertTrue(all(j['part'][0]==j['side'] for j in rows if j['role']!='head'))
                    j=next(j for j in rows if j['role']=='head')
                    self.assertIn('eyes-open',j['roles'])
                    self.assertEqual(j['performance_pose_sha256'],PO.digest(json.loads(docs['motion'])['samples'][j['performance_pose_i']]['actors'][a]))
            wrong=copy.deepcopy(d);wrong['jobs'][0]['actor']='other'
            with self.assertRaises(PO.Refused):PO.verify(m,raw(wrong),'performance','guide',R,{},roles=roles)
    def test_cross_source_and_duplicate_identity_rejected(self):
        _,_,p,g,d,s=self.controls[0]
        _,_,p2,g2,d2,s2=self.controls[1]
        with self.assertRaises(PO.Refused):PO.derive(p,g2,json.loads(d['motion']),s)
        wrong=copy.deepcopy(p);a=next(iter(wrong['drawings']));wrong['drawings'][a][0]['actual_pose_sha256']='0'*64
        with self.assertRaisesRegex(PO.Refused,'pose'):PO.derive(wrong,g,json.loads(d['motion']),s)
        wrong=copy.deepcopy(g);wrong['frames'].append(wrong['frames'][0])
        with self.assertRaisesRegex(PO.Refused,'duplicate'):PO.derive(p,wrong,json.loads(d['motion']),s)
    def test_optional_reader_review_pin_changes(self):
        pair=dict(responses=[b'a',b'b'],register={'sealed':True},review={'review':'accepted'})
        before=PE.reader_pins(pair);pair['review']['review']='rejected'
        self.assertNotEqual(before,PE.reader_pins(pair))
if __name__=='__main__':unittest.main(verbosity=2)
