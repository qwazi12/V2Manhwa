"""Exact canonical chapter finite environment source/document scope, no media."""
import copy,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import chapter_environment_intrinsic as E
from regress import chapter_scene_metric_scope as F
from regress.chapter_environment_work import reseal
from plan import schema as X,readings as RD,story
from motion import worker as W
class Tests(unittest.TestCase):
    def test_two_canonical_environment_document_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for series,who,verb,places,props in [('cedar','Mira','walks',['workshop','yard','workshop'],['lamp','crate','cup']),('elm','Niko','waits',['orchard','orchard'],['basket','pail'])]:
                source=F.Tests().source(Path(t).resolve(),series,who,verb,places,props)[:5]
                q=source[0];p=q['chapter_context']['panels'][0];p['analysis']['weather']='rain';p['analysis']['lighting']='dim';p['analysis_sha256']=X.sha(p['analysis'])
                for sp in p['spans']:
                    if sp['source_kind']=='panel-analysis-claim':sp['record_sha256']=p['analysis_sha256']
                reseal(q);f,rg=F.F.envelopes(q,who,verb,places,props);rd=RD.compare(q['text'],f,rg,chapter_request=q)['reading'];src=story.text_source(q['text'],'typed story');ct=E.C.source_scope(q,src,rd);source=(q,src,rd,ct,E.C.jobs(ct));roster=E.source_roster(*source);docs={}
                for n,(scene,z) in enumerate(roster.items()):
                    P=z['plan'];sid=P['places'][0]['surfaces'][0]['id'];width=4+n;obj='floor-'+str(n)
                    G=dict(objects=[dict(id=obj,static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={sid:dict(object=obj,local=[[-width,0,-width],[-width,0,width],[width,0,width],[width,0,-width]],friction=dict(value=.5,source='synthetic independently supplied friction'),source='synthetic calibrated finite support')},anchors={'spawn':dict(surface=sid,polygon_xz=[[-.3,-.3],[.3,-.3],[.3,.3],[-.3,.3]],role='entry',source='synthetic calibrated placement region')})
                    mat=P['places'][0]['surfaces'][0]['material'];mat=mat if mat not in (None,'','unknown','not stated','unresolved') else 'tile'
                    A=dict(surface_materials={sid:mat},palette={mat:[40+n,80,120]},panel_states=[dict(panel=p['panel'],crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],source_claims_sha256=E.sha(dict(environment=p['environment_claims'],facts=p['source_environment_facts'],events=p['source_environment_events'],elements=p['elements'])),weather=next((v['value'] for v in p['environment_claims'] if v['field']=='weather'),None),lighting=next((v['value'] for v in p['environment_claims'] if v['field']=='lighting'),None),sky=None) for p in z['environment']['panels']])
                    for k,d in ((E.GEOMETRY,G),(E.APPEARANCE,A)):
                        docs[scene+k]=W.canon(dict(format=k,anchor=z['anchor'],basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='synthetic independent documentary calibration only',measurements=d))
                rows=E.scope(*source,docs);self.assertEqual(len(rows),len(roster));self.assertTrue(all(not x['physical_state_verified'] and not x['actual_visibility_verified'] for x in rows));self.assertEqual(rows[0]['panel_states'][0]['weather'],'rain');self.assertEqual(rows[0]['panel_states'][0]['lighting'],'dim');self.assertEqual(rows[0]['panel_states'][0]['unknown_fields'],['sky-unknown']);self.assertTrue(all(not p['actual_state_verified'] and not p['physical_field_verified'] for r in rows for p in r['panel_states']))
                binding=dict(format=E.rules(E.BIND),documentary_approved=True,production_release=False,scenes=rows)
                for r in rows:
                    scene=r['anchor']['scene'];P=roster[scene]['plan'];kit=dict(format=E.LA.FORMAT,**r['set_geometry']);check=E.check_kit(binding,scene,P,kit);self.assertFalse(check['actual_background_layout_approved']);self.assertEqual(check['surface_materials'],r['surface_materials'])
                    bad=copy.deepcopy(kit);bad['objects'][0]['p'][0]+=1;self.assertRaises(ValueError,E.check_kit,binding,scene,P,bad)
                for fault in ('foreign','missing','plane','material','panel','duplicate','method','palette','weather','light'):
                    b=copy.deepcopy(docs);key=next(iter(b));a=next(i for i in b if i.endswith(E.APPEARANCE));x=W.exact_json(b[key],'geometry');y=W.exact_json(b[a],'appearance')
                    if fault=='foreign':x['anchor']['canonical_location']='foreign'
                    elif fault=='plane':next(iter(x['measurements']['surfaces'].values()))['local'][0][1]=1
                    elif fault=='method':x['method']='guessed'
                    elif fault=='material':y['measurements']['surface_materials']={}
                    elif fault=='panel':y['measurements']['panel_states'][0]['analysis_sha256']='f'*64
                    elif fault=='palette':next(iter(y['measurements']['palette'].values()))[0]=256
                    elif fault=='weather':y['measurements']['panel_states'][0]['weather']='off'
                    elif fault=='light':y['measurements']['panel_states'][0]['lighting']='bright'
                    b[key]=W.canon(x);b[a]=W.canon(y)
                    if fault=='missing':b.pop(a)
                    elif fault=='duplicate':b[a]=b[key]
                    with self.subTest(fault=fault):self.assertRaises(ValueError,E.scope,*source,b)
    def test_registered_private_boundary(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as POL,gateset as GS,media_authority as MA
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();files=[]
            for i in range(2):
                p=h/f'cal{i}.json';p.write_text('{}');files.append(str(p))
            source=dict(id='work',run=['{py}',E.C.WORKER,E.C.WORK],inputs=['authority'],makes=[E.C.declaration(E.C.WORK,'work')]);roots=dict(id='docs',kind='data',files=files);ids=RUN.stage_artifact_ids(roots,h);review=dict(id='review',needs=['work','docs'],run=['{py}',E.WORKER,E.REVIEW],inputs=['work']+ids,makes=[E.declaration(E.REVIEW,'review')]);bind=dict(id='bind',needs=['review'],run=['{py}',E.WORKER,E.BIND],inputs=['review'],makes=[E.declaration(E.BIND,'bind')]);stages=[source,roots,review,bind]
            for st,k,parents,g in ((review,E.REVIEW,[source,roots],'chapter-env-documentary-review'),(bind,E.BIND,[review],'chapter-env-documentary-binding')):
                self.assertEqual(RUN.coordinator_mode(st),k);self.assertTrue(RUN.chapter_environment_intrinsic_inputs(st,parents,st['inputs'],h));self.assertEqual(DG.declaration(k,st['id'],{'output_id':st['id']}),(E.WORKER,'background',st['makes']));self.assertIs(GS.routed(k,g)[0],E.gate);self.assertEqual(POL.POLICY['gates'][k][g],E.rules(k));self.assertIn(k,RUN.MEDIA_MODES);self.assertIn(k,RUN.CODE_GUARD_MODES);self.assertIn(k,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],k)
                for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
                bad=copy.deepcopy(parents);bad[0]['diagnostic']=True;self.assertRaises(ValueError,RUN.chapter_environment_intrinsic_inputs,st,bad,st['inputs'],h)
                with patch.object(E.TREE,'selected_tree',side_effect=AssertionError('private read without scope')) as read:
                    c=NS(m=NS(d={'artifacts':{'x':dict(kind=k,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x');self.assertEqual(E.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,E.stage_metadata,None,None,None,[],[],None,{},mode=k,approved_media=True);read.assert_not_called()
            p=h/'project.json';p.write_bytes(W.canon(dict(name='private',stages=[review,bind])))
            with patch.object(RUN,'load',side_effect=AssertionError('private graph read before scope')) as read:
                for approved in (False,True):
                    r,status=RUN.run(p,h/'out',approved_media=approved);self.assertEqual(status,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
            self.assertFalse(E.roles(E.REVIEW,[E.C.WORK,'chapter-local-environment-work','data','data']));self.assertFalse(E.roles(E.BIND,['chapter-local-environment-work']))
    def test_distinct_current_scope_review_mock(self):
        d=dict(format=E.rules(E.REVIEW),source_event='fixture-only',scenes=[{'scene':'one'}]);m=NS(d={'source':{'by':'owner','key_id':'owner-key'}})
        o=dict(by='owner',key_id='owner-key',event='o',evidence=E.decision(E.OWNER,d));r=dict(by='reviewer',key_id='reviewer-key',event='r',evidence=E.decision(E.REVIEWER,d))
        with patch.object(E,'signed',side_effect=[o,r]):self.assertEqual(E.verify_reviews(m,{},d),dict(owner_event='o',review_event='r'))
        for bad in (dict(r,by=' OWNER '),dict(r,key_id='owner-key'),dict(r,evidence=E.decision(E.REVIEWER,dict(d,scenes=[])))):
            with patch.object(E,'signed',side_effect=[o,bad]):self.assertRaises(ValueError,E.verify_reviews,m,{},d)
if __name__=='__main__':unittest.main(verbosity=2)
