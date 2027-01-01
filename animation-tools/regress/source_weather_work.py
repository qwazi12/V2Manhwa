"""Source-only actual independent reader fixtures; no actual permission/media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from plan import story,planner as P,schema as X,readings as RD
from world import source_weather_work as W
from regress.f5_weather_subject import source
from regress.f5_source_plan_effects import reading
from regress import chapter_metadata_fixture as F
from regress.source_fixture_helpers import pin, write_text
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
        def put(path,d):
            if path.parent.name=='records' and 'summary' in d:d=dict(d,summary=d['summary'].rstrip('.')+'; '+clauses[int(path.stem[-3:])-1]+'.')
            if path.name=='descriptions.json':d=[dict(z,visual_description=z['visual_description'].rstrip('.')+'; '+w+'.') for z,w in zip(d,clauses)]
            return F.put(path,d)
        q=F.fixture(h,series,who,'waits',locations,props,write_json=put)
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
                if len(locations)>2 and locations[0]!=locations[1]==locations[2]:
                    self.assertIn('UNKNOWN_RESIDUAL_WATER_PREHISTORY',d['events'][2]['source_holds'])
                bad=copy.deepcopy(q);bad['chapter_context']['panels'][0]['location']['entity']='foreign';self.assertRaises(ValueError,W.scope,s,r,p,bad)
    def test_no_private_scope(self):
        from types import SimpleNamespace as NS
        with patch.object(W.MA,'active',side_effect=W.MA.Refused('no exact source scope')),patch.object(W.PC,'exact') as read,patch.object(W.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=W.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(W.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,W.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(W.roles(['story-source','story-reading']));self.assertTrue(W.roles(['story-source','story-reading','plan-2']));self.assertTrue(W.roles(['story-source','story-reading','plan-2','data','chapter-source-record']));self.assertFalse(W.roles(['story-source','story-reading','plan-2','data']))
    def test_closed_runner_and_receipt(self):
        from studio import run as RUN,department_graph as DG,policy as POL,media_authority as MA,scene_runtime_receipts as REC
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();raw=dict(id='raw',run=['{py}','plan/schema.py'],makes=[dict(id=i,kind='data',path=i+'.json') for i in ('source','a','b','register')])
            src=dict(id='normalized-source',run=['{py}',RUN.NORMALIZATION_WORKER,'normalize-source'],needs=['raw'],inputs=['source'],makes=[dict(id='s',kind='story-source',path='story-source.json')])
            rd=dict(id='normalized-reader',run=['{py}',RUN.NORMALIZATION_WORKER,'normalize-reading'],needs=['raw','normalized-source'],inputs=['s','source','a','b','register'],makes=[dict(id='r',kind='story-reading',path='story-reading.json')])
            for chapter,k in ((False,False),(False,True),(True,False),(True,True)):
                preds=[copy.deepcopy(raw),copy.deepcopy(src),copy.deepcopy(rd)];ids=['s','r'];kinds=['story-source','story-reading']
                if chapter:
                    from plan import chapter_scene_record as CSR
                    csr=dict(id='csr',run=['{py}',RUN.CHAPTER_SCENE_WORKER,CSR.REPLAY],needs=['raw'],inputs=['source'],makes=[dict(id='chapter',kind='chapter-source-record',path='chapter-source-record.json')])
                    package=h/'chapter-package.json';package.write_text('{}', encoding='utf-8');name=str(package)
                    pkg=dict(id='package',kind='data',files=[name],assets={name:{'sha256':W.W.sha(package.read_bytes()),'is':'inert original chapter source metadata fixture'}})
                    package_id=RUN.stage_artifact_ids(pkg,h)[0];csr['needs']=['package'];csr['inputs']=[package_id]
                    preds.insert(1,pkg);preds.insert(2,csr)
                    preds[3]['needs']=['package','csr'];preds[3]['inputs']=[package_id,'chapter']
                    preds[4]['needs'].append('package');preds[4]['inputs'][1]=package_id
                    ids+=['chapter',package_id];kinds+=['chapter-source-record','data']
                if k:
                    preds.append(dict(id='draft-plan',run=['{py}','plan/schema.py'],diagnostic=True,makes=[dict(id='p',kind='plan-2',path='plan.json')]));ids.append('p');kinds.append('plan-2')
                d=W.declaration('weather');st=dict(id='weather',run=['{py}',W.WORKER,W.MODE],needs=[src['id'],rd['id']]+(['csr','package'] if chapter else [])+(['draft-plan'] if k else []),inputs=ids,diagnostic=True,makes=[d])
                self.assertTrue(RUN.source_weather_inputs(st,preds,ids,h));self.assertEqual(RUN.coordinator_mode(st),W.MODE);self.assertIn(W.MODE,RUN.MEDIA_MODES)
                self.assertEqual(DG.declaration(W.MODE,'weather',{'output_id':'weather'})[2],[d]);self.assertEqual(POL.POLICY['gates'][W.KIND][W.KIND],W.RULES)
                self.assertIs(GS.routed(W.KIND,W.KIND)[0],W.gate);self.assertEqual(MA.roster({'stages':[st]},['weather'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],W.MODE)
                for fault in ('diagnostic','guard','producer','source-draft'):
                    q=copy.deepcopy(st);prev=copy.deepcopy(preds)
                    if fault=='diagnostic':q['diagnostic']=False;self.assertRaises(ValueError,RUN.coordinator_mode,q)
                    elif fault=='guard':q['guard_inputs']=['foreign'];self.assertRaises(ValueError,RUN.coordinator_mode,q)
                    else:
                        if fault=='producer':next(x for x in prev if x['id']=='normalized-source')['run']=['{py}','plan/schema.py']
                        else:next(x for x in prev if x['id']=='normalized-source')['diagnostic']=True
                        self.assertRaises(ValueError,RUN.source_weather_inputs,q,prev,ids,h)
                guards=['src:'+W.WORKER,'src:studio/scene_runtime_receipts.py'];A={z['id']:dict(z,draft=z['kind']=='plan-2') for z in [pin(i,v) for i,v in zip(ids+guards,kinds+['code']*2)]};rec={i:(h/i,a) for i,a in A.items()};buf=b'exact inert source weather receipt control';receipt=REC.build(W.MODE,True,d,buf,rec,ids,guards);files={d['path']:dict(sha256=W.W.sha(buf),bytes=len(buf))}
                self.assertTrue(REC.matches(st,receipt,files,receipt['selected'],receipt['guards'],A))
                bad=copy.deepcopy(A);bad['s']['draft']=True;self.assertFalse(REC.matches(st,receipt,files,receipt['selected'],receipt['guards'],bad))
                project=h/('graph-'+str(chapter)+'-'+str(k)+'.json');write_text(project, W.W.canon(dict(name='private weather',fps=[24,48,60],stages=[*preds,st])))
                RUN.load(project,h/'out')
                with patch.object(RUN,'load',side_effect=AssertionError('private graph read before authority')) as read:
                    for approval in (False,True):
                        reply,status=RUN.run(project,h/'out',approved_media=approval);self.assertEqual(status,3);self.assertEqual(reply['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                    read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
