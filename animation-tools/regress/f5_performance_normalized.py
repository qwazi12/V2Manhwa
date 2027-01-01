"""Exact registered normalized source + independent fixture reading, no media."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST
from motion import layout as L
from finish import performance_exposure as PE,xsheet as XS,shot_plan as SP
from studio import source_normalization as SN
from studio.manifest import Manifest
from plan import planner,story,readings as RD
import keys
class Tests(unittest.TestCase):
    def test_actual_source_replay_and_independent_reading(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();h=root/'project';h.mkdir();trust,_=keys.make(root/'keys',{'owner':'owner'});m=Manifest(h/'manifest.json',project='perf-source',trust=trust)
            def put(i,kind,d,parents=()):
                p=h/(i+('.txt' if i=='raw' else '.json'));p.write_bytes(d if type(d) is bytes else PE.canon(d));m.register(i,kind,p.name,parents=parents,draft=True)
            text='A clerk waits.';T='2026-01-01T00:00:00Z';put('raw','data',text.encode())
            raw=[]
            for prefix in ('a','b'):
                d=dict(format=RD.FORMAT,reader=prefix,kind='person',recorded_as='fixture',made_at=T,source_sha256=RD.sha_bytes(text.encode()),records=[
                    dict(id=prefix+'person',type='entity',unit='000_001',quote='A clerk',what='person',name='clerk'),
                    dict(id=prefix+'act',type='event',unit='000_001',quote='waits',verb='wait',actor=prefix+'person',already=True)])
                raw.append(PE.canon(d));put(prefix,'data',raw[-1])
            reg=RD.new_register(text)
            for b in raw:RD.register(reg,b,text,T)
            put('register','data',reg)
            source=story.text_source(text,'typed story');put('source','story-source',source,['raw'])
            reading=RD.compare(text,raw,reg)['reading'];put('reading','story-reading',reading,['source','raw','a','b','register'])
            p=planner.make(source,reading=reading,delivery_rates=(24,48,60));put('plan','plan-2',p,['raw','source','reading','a','b','register'])
            paths={'tall':numeric_skeleton(root,'tall')};case=dict(text=text,actors={p['characters'][0]['id']:('tall',-1,0,75)},props={})
            pb,ct,ss=contract(p,case,paths);stage=ST.from_plan(p,L.generate(pb,ct,ss)['layout']);mo,ca,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(mo,why)
            sh=SP.derive(p,stage,mo,dict(format='audio-intent-1',narration='wordless',effects=True,reason='synthetic no audio'))
            put('stage','stage',stage,['plan']);put('motion','motion',mo,['stage']);put('camera','camera',ca,['stage','motion']);put('shots','shot-plan',sh,['plan','stage','motion'])
            x=XS.build(mo,sh,motion_sha=m.d['artifacts']['motion']['sha256']);put('xsheet','xsheet',x,['motion','shots'])
            roles=dict(source='source',plan='plan',stage='stage',motion='motion',camera='camera',shots='shots',xsheet='xsheet',packs={},reading_id='reading')
            out=PE.compile_registered(m,**roles);self.assertTrue(out['production_blocking']);self.assertEqual(out['registered']['source']['kind'],SN.SOURCE);self.assertEqual(out['registered']['reading']['kind'],SN.READING)
            self.assertEqual(out['registered']['raw_source']['sha256'],PE.digest(text.encode()))
            self.assertTrue(PE.verify_registered(m,PE.canon(out),**roles))
            wrong=dict(source,units=[]);put('source','story-source',wrong,['raw'])
            with self.assertRaises(ValueError):PE.compile_registered(m,**roles)
if __name__=='__main__':unittest.main(verbosity=2)
