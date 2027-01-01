"""Source-only actual independent reader fixtures; no actual permission/media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from plan import story,planner as P,schema as X,readings as RD
from world import source_weather_work as W
from regress.f5_weather_subject import source
from regress.f5_source_plan_effects import reading
from regress.chapter_actor_global_boundary import F,header_only
from series import reader_bridge as RB

class Tests(unittest.TestCase):
    def test_two_originals(self):
        for args in [('mason','terrace','Rain falls','Rain ceases','Water drips'),('guard','courtyard','Rain falls','The downpour stops','Runoff drains')]:
            for located in (True,False):
                t,rows=source(*args,located=located);r=reading(t,rows);s=story.text_source(t,'typed story');p=P.make(s,reading=r,delivery_rates=(24,48,60));d=W.scope(s,r,p)
                self.assertEqual(p['status'],'BLOCKED');self.assertFalse(d['physical_verified']);self.assertTrue(d['production_blocking']);self.assertEqual(len(d['events']),3)
                self.assertEqual([x['source_status'] for x in d['events']],['EXACT_LOCATED_SOURCE_WEATHER' if located else 'HOLD_SOURCE_EVENT_LOCATION_OR_WORDS']*3)
                if located:self.assertEqual([x['semantic'] for x in d['events']],['RAIN_ONSET','PRECIPITATION_CESSATION','RESIDUAL_WATER_MOTION'])
                self.assertTrue(all(x['measured_effect_time'] is None and x['actual_weather_verified'] is False for x in d['events']))
                for fault in ('status','time','source','effect'):
                    b=copy.deepcopy(p)
                    if fault=='status':b['status']='COMPLETE';b['unresolved']=[]
                    elif fault=='time':next(iter(b['timing']['actions'].values()))['effect']+=1
                    elif fault=='source':b['source']['units'][0]['text']='foreign'
                    else:b['reader']['source_effects'].pop()
                    X.seal(b);self.assertRaises(ValueError,W.scope,s,r,b)
    def chapter(self,h,series,who,locations,props):
        clauses=['Rain falls','Rain stops','Water drips'][:len(props)]
        old=F.put
        def put(path,d):
            if path.parent.name=='records' and 'summary' in d:d=dict(d,summary=d['summary'].rstrip('.')+'; '+clauses[int(path.stem[-3:])-1]+'.')
            if path.name=='descriptions.json':d=[dict(z,visual_description=z['visual_description'].rstrip('.')+'; '+w+'.') for z,w in zip(d,clauses)]
            return old(path,d)
        with patch.object(F,'png',side_effect=header_only),patch.object(F,'put',side_effect=put):q=F.fixture(h,series,who,'waits',locations,props)
        # Generate envelope scaffolding; actual independent pair is frozen
        # only after all explicit weather clauses are added. No signatures.
        with patch.object(RD,'register'):files,_=F.envelopes(q,who,'waits',locations,props)
        reg=RD.new_register(q['text'],q);out=[];s=story.text_source(q['text'],'typed story')
        for n,b in enumerate(files):
            d=json.loads(b)
            for j,(word,verb) in enumerate(zip(clauses,['rain','rain_stop','runoff'])):
                u=next(x['id'] for x in s['units'] if word in x['text']);d['records'].append(dict(id=f'w{n}{j}',type='event',unit=u,quote=word,actor='world',verb=verb))
            raw=RB.canon(d);RD.register(reg,raw,q['text'],F.T,chapter_request=q);out.append(raw)
        z=RD.compare(q['text'],out,reg,chapter_request=q);self.assertFalse(z['reading']['unresolved']);self.assertFalse(z['ungrounded']);return q,s,z['reading']
    def test_two_chapters(self):
        with tempfile.TemporaryDirectory() as t:
            for series,who,locations,props in [('ash','Mira',['yard','yard'],['cup','pail']),('fir','Niko',['gallery','terrace','terrace'],['clock','bench','basket'])]:
                q,s,r=self.chapter(Path(t).resolve(),series,who,locations,props);p=P.make(s,reading=r,delivery_rates=(24,48,60));d=W.scope(s,r,p,q)
                self.assertEqual(p['status'],'BLOCKED');self.assertEqual(d['origin'],'canonical-chapter-panels')
                self.assertEqual(len(d['events']),len(props));self.assertEqual([z['source_status'] for z in d['events']],['EXACT_LOCATED_SOURCE_WEATHER']*len(props))
                self.assertEqual([z['location_scope']['panel']['id'] for z in d['events']],q['chapter_context']['ordered_panels'])
                self.assertEqual([z['location_scope']['canonical_location'] for z in d['events']],[series+':'+x for x in locations])
                if locations[0]!=locations[1]:self.assertIn('EXACT_PRECEDING_LIQUID_RAIN_AND_PREHISTORY',d['events'][1]['source_holds'])
                else:self.assertNotIn('EXACT_PRECEDING_LIQUID_RAIN_AND_PREHISTORY',d['events'][1]['source_holds'])
                bad=copy.deepcopy(q);bad['chapter_context']['panels'][0]['location']['entity']='foreign';self.assertRaises(ValueError,W.scope,s,r,p,bad)
    def test_no_private_scope(self):
        from types import SimpleNamespace as NS
        with patch.object(W.MA,'active',side_effect=W.MA.Refused('no exact source scope')),patch.object(W.PC,'exact') as read,patch.object(W.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=W.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(W.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,W.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(W.roles(['story-source','story-reading','plan-2']));self.assertTrue(W.roles(['story-source','story-reading','plan-2','data','chapter-source-record']));self.assertFalse(W.roles(['story-source','story-reading','plan-2','data']))
if __name__=='__main__':unittest.main(verbosity=2)
