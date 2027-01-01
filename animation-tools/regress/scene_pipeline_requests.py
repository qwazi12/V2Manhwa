"""Closed graph continuation only. Source comparisons/metric source jobs are
actual; approved-shaped metric/asset descriptors are inert static controls,
never enrolled approval, actual media, model or provider inputs.
"""
import sys,tempfile,copy,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import scene_pipeline_requests as X,run as RUN,studio_app as APP,policy as PL
from plan import readings as RD,story
from regress.f5_source_plan_effects import entity,event,ref
from regress.scene_intrinsic_binding import fixture,pin
from series import scene_asset_source as SAS
from assets import scene_actor_intrinsic as AI
from motion import worker as W

from regress.typed_metadata_fixture import source,base as metadata_base

def base(h,k,spoken=False,with_narrator=False,single=False):
    original=None
    if spoken and with_narrator:
        from regress.scene_runtime_sound import original
    return metadata_base(h,k,spoken,with_narrator,single,narrator_source=original)

class Tests(unittest.TestCase):
    def test_two_static_continuations(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=(Path(td)/str(k)).resolve();h.mkdir();p,a,current=base(h,k);before=copy.deepcopy(p);d=X.continuation(p,h,a,current);self.assertEqual(p,before)
                self.assertEqual(d['status'],'STATIC_CONTINUATION_REQUESTED_NO_EXECUTION');self.assertEqual(len(d['scene_bindings']),2)
                self.assertFalse(d['can_execute']);self.assertFalse(d['production_release']);self.assertEqual(len(d['requests']),30+sum(k in d['global_rosters'] for k in ('physical','department_join')))
                st={x['id']:x for x in d['project']['stages']}
                for j in d['scene_bindings']:
                    self.assertEqual(st[j['stage']]['inputs'],[j['plan'],j['metric_return']]);self.assertEqual(st[j['actor_view']]['inputs'],[j['actor_drawing'],j['camera']])
                    self.assertEqual(st[j['physical']]['inputs'],[j['motion']]);self.assertTrue(st[j['department_join']]['diagnostic']);self.assertEqual(len(st[j['department_join']]['inputs']),9)
                    self.assertFalse(st[j['runtime_review']].get('diagnostic',False))
                if 'physical' in d['global_rosters']:
                    ph=st[d['global_rosters']['physical']];self.assertEqual(ph['inputs'],[a['metric_work']['pin']['id'],*[x['physical'] for x in d['scene_bindings']]])
                    self.assertTrue(ph['diagnostic'])
                if 'department_join' in d['global_rosters']:
                    gj=st[d['global_rosters']['department_join']];self.assertIn(d['global_rosters']['physical'],gj['inputs'])
                    for row in d['scene_bindings']:
                        fw=st[row['finishing_work']];self.assertEqual(fw['inputs'],[d['global_rosters']['department_join'],row['department_join']]);self.assertIs(fw['diagnostic'],True)
                        self.assertEqual(RUN.coordinator_mode(fw),'typed-scene-local-finishing-work')
                else:self.assertTrue(any('GLOBAL_DEPARTMENT_JOIN' in x or 'FINAL_DEPARTMENT_JOIN' in x for x in d['holds']))
                for mode in (X.AG.MODE,X.ER.MODE,X.SR.MODE,X.AC.MODE):self.assertEqual(sum(RUN.coordinator_mode(x)==mode for x in d['project']['stages'] if 'run' in x),1)
                # Idempotent exact matching graph continuation; no duplicate work.
                same=X.continuation(d['project'],h,a,current);self.assertEqual(same['requests'],[]);self.assertEqual(same['project'],d['project'])
                from types import SimpleNamespace as NS
                # The metadata snapshot wrapper itself does not touch any file.
                m=NS(project=p['name'],d={'artifacts':current,'source':None})
                missing=X.from_manifest(m,p,h,a);self.assertEqual(missing['status'],'HOLD_MISSING_EXACT_PREREQUISITES')
                self.assertIsNone(missing['project'])
                m.d['source']={'event':W.exact_json(a['metric_work']['raw'],'fixture')['source_event']}
                self.assertEqual(X.from_manifest(m,p,h,a),d)
                # Actual unsigned private graph refuses source tree before read.
                path=h/'project.json';path.write_bytes(W.canon(d['project']))
                with patch.object(RUN,'load',side_effect=AssertionError('source accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized graph execution')):
                    r,s=RUN.run(path,quiet=True,approved_media=True);self.assertEqual(s,3);self.assertTrue(r['release']['blocked'])
                with self.assertRaises(APP.Held):APP.verify_data_graph(d['project'])
                for f in ('missing-scene','missing-model','missing-intent','missing-rig','reorder','swapped-scenes','wrong-role','changed-byte','foreign-pin','altered-intent'):
                    z=copy.deepcopy(a);m=copy.deepcopy(current)
                    if f=='missing-scene':z['metric_returns'].pop()
                    elif f=='missing-model':z['segment_model']=None
                    elif f=='missing-intent':z['audio_intent']=None
                    elif f=='missing-rig':m.pop(d['scene_bindings'][0]['actors'][0]['rig'])
                    elif f=='reorder':z['metric_returns'].reverse()
                    elif f=='swapped-scenes':z['metric_returns'][0]['record'],z['metric_returns'][1]['record']=z['metric_returns'][1]['record'],z['metric_returns'][0]['record']
                    elif f=='wrong-role':z['segment_model']=z['audio_intent']['pin']
                    elif f=='changed-byte':z['metric_returns'][0]['record']['raw']+=b' '
                    elif f=='foreign-pin':m[z['intrinsic']['pin']['id']]['version']+=1
                    else:
                        e=z['audio_intent'];q=W.exact_json(e['raw'],'fixture');q['narration']='spoken';e['raw']=W.canon(q)+b'\n';e['pin']['sha256']=W.sha(e['raw']);m[e['pin']['id']]=e['pin']
                    if f.startswith('missing-'):
                        v=X.continuation(p,h,z,m);self.assertEqual(v['status'],'HOLD_MISSING_EXACT_PREREQUISITES');self.assertIsNone(v['project']);self.assertEqual(v['requests'],[])
                    else:
                        with self.subTest(f=f):self.assertRaises(ValueError,X.continuation,p,h,z,m)
                print(k,len(d['requests']),[j['scene'] for j in d['scene_bindings']])
    def test_one_canonical_scene_continuation(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();p,a,current=base(h,0,single=True)
            d=X.continuation(p,h,a,current);self.assertEqual(len(d['scene_bindings']),1)
            self.assertEqual(len(d['requests']),17+sum(k in d['global_rosters'] for k in ('physical','department_join')))
            self.assertFalse(d['can_execute'])
            st=next(x for x in d['project']['stages'] if x['id']==d['global_rosters']['sound'])
            self.assertEqual(st['inputs'],[d['scene_bindings'][0]['sound']])
    def test_spoken_handoff_exact_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();a=h/'missing';a.mkdir();p,inputs,cur=base(a,0,spoken=True)
            d=X.continuation(p,a,inputs,cur);self.assertEqual(d['status'],'HOLD_MISSING_EXACT_PREREQUISITES');self.assertIsNone(d['project'])
            b=h/'present';b.mkdir();p,inputs,cur=base(b,1,spoken=True,with_narrator=True)
            d=X.continuation(p,b,inputs,cur);self.assertEqual(d['status'],'STATIC_CONTINUATION_REQUESTED_NO_EXECUTION')
            stages={x['id']:x for x in d['project']['stages']};ni=inputs['narrator_timing']['pin']['id']
            self.assertTrue(all(stages[x['sound']]['inputs'][-1]==ni for x in d['scene_bindings']))
            self.assertFalse(d['can_execute']);self.assertFalse((b/'private-canonical-narrator.wav').exists())
            bad=copy.deepcopy(inputs);q=W.exact_json(bad['narrator_timing']['raw'],'inert narrator metadata');q['source_timing']['scenes'].reverse()
            bad['narrator_timing']['raw']=W.canon(q)+b'\n';bad['narrator_timing']['pin']['sha256']=W.sha(bad['narrator_timing']['raw'])
            c=copy.deepcopy(cur);c[ni]=bad['narrator_timing']['pin']
            self.assertRaises(ValueError,X.continuation,p,b,bad,c)
    def test_exact_cli_immutable_metadata_only(self):
        import io,contextlib
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();p,a,current=base(h,1,spoken=True,with_narrator=True)
            def encode(e):
                if e is None:return None
                return dict(pin=e['pin'],raw_utf8=e['raw'].decode())
            req=dict(format=X.REQUEST_FORMAT,source_event=W.exact_json(a['metric_work']['raw'],'fixture')['source_event'],inputs={k:encode(a[k]) for k in ('metric_work','intrinsic','audio_intent','narrator_timing')},current_pins=current)
            req['inputs']['segment_model']=a['segment_model'];req['inputs']['metric_returns']=[dict(scene=r['scene'],record=encode(r['record'])) for r in a['metric_returns']]
            f=h/'project.json';r=h/'request.json';f.write_bytes(W.canon(p));r.write_bytes(W.canon(req));fp=W.sha(f.read_bytes());rp=W.sha(r.read_bytes());original=Path.read_bytes
            media={Path(z).resolve() for st in p['stages'] for z in st.get('files',[])}
            def guarded(path):
                if path.resolve() in media:raise AssertionError('private source bytes read during static CLI')
                return original(path)
            o=h/'continuation.json'
            with patch.object(Path,'read_bytes',guarded),patch.object(RUN,'_run',side_effect=AssertionError('worker executed')):
                with contextlib.redirect_stdout(io.StringIO()) as log:
                    code=APP.main(['continue-scene','--project',str(f),'--project-sha256',fp,'--request',str(r),'--request-sha256',rp,'--output',str(o)])
                self.assertEqual(code,0,log.getvalue());v=W.exact_json(log.getvalue().encode(),'CLI output');self.assertEqual(v['requests'],32);self.assertFalse(v['media_authorized'])
                self.assertEqual(W.sha(o.read_bytes()),v['project_sha256']);self.assertEqual(RUN.load(o,None)[0],W.exact_json(o.read_bytes(),'new immutable graph'))
                before=o.read_bytes()
                self.assertRaises(ValueError,X.write_project,f,fp,r,rp,o)
                self.assertEqual(o.read_bytes(),before)
                self.assertRaises(ValueError,X.write_project,f,'f'*64,r,rp,h/'bad-hash.json')
                self.assertFalse((h/'bad-hash.json').exists())
                child=h/'elsewhere';child.mkdir();self.assertRaises(ValueError,X.write_project,f,fp,r,rp,child/'bad.json')
                link=h/'symlink-target.json';link.symlink_to(h/'missing.json');self.assertRaises(ValueError,X.write_project,f,fp,r,rp,link)
                self.assertTrue(link.is_symlink())
                # Missing source metric scene cannot publish partial graph.
                z=copy.deepcopy(req);z['inputs']['metric_returns'].pop();r2=h/'missing-packet.json';r2.write_bytes(W.canon(z))
                d=X.write_project(f,fp,r2,W.sha(r2.read_bytes()),h/'held.json');self.assertIsNone(d['project_path']);self.assertFalse((h/'held.json').exists())
                # Changed original source event in a newly hashed packet is rejected.
                z=copy.deepcopy(req);z['source_event']='foreign';r3=h/'foreign-packet.json';r3.write_bytes(W.canon(z))
                self.assertRaises(ValueError,X.write_project,f,fp,r3,W.sha(r3.read_bytes()),h/'foreign.json')
                self.assertFalse((h/'foreign.json').exists())
                # Simulated input change during actual static validation: no output
                # is published, and our temporary file is cleaned.
                loader=RUN.load
                def change(*args,**kw):
                    ans=loader(*args,**kw);r.write_bytes(y+b' ');return ans
                y=r.read_bytes()
                with patch.object(RUN,'load',side_effect=RUN.Invalid(['planted static declaration refusal'])):
                    self.assertRaisesRegex(ValueError,'ordinary static continuation graph refused',X.write_project,f,fp,r,rp,h/'invalid.json')
                self.assertFalse((h/'invalid.json').exists())
                with patch.object(RUN,'load',side_effect=change):
                    self.assertRaises(ValueError,X.write_project,f,fp,r,rp,h/'race.json')
                self.assertFalse((h/'race.json').exists());self.assertFalse(list(h.glob('.scene-pipeline-*')))

if __name__=='__main__':unittest.main(verbosity=2)
