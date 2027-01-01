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

def source(k,single=False):
    a,b,c,d=('Nia','Sol','gallery','workshop') if k==0 else ('Ivo','Uma','station','library')
    text=f'In a {c}, {a} waits.' if single else f'In a {c}, {a} waits. In a {d}, {b} waits.'
    def rows(p):
        return [entity(p+'room',1,'a '+c,'place',c),entity(p+'actor',1,a,'person',a),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),entity(p+'otherroom',2,'a '+d,'place',d),entity(p+'otheractor',2,b,'person',b),event(p+'otherwait',2,'waits','wait',p+'otheractor',places=[['in',p+'otherroom']])][:3 if single else 6]
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text)
    raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for x in raw:RD.register(reg,x,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']
def base(h,k,spoken=False,with_narrator=False,single=False):
    text,src,rd=source(k,single);current={};stages=[];owners={}
    def remember(p):current[p['id']]=p;return p
    def env(i,kind,d):
        raw=W.canon(d)+b'\n';p=remember(pin(i,kind,W.sha(raw)));return dict(pin=p,raw=raw)
    def root(id,raw,kind='data',path=None):
        f=path or h/(id+'.json')
        if path is None:f.write_bytes(raw)
        st=dict(id=id,department='intake',kind=kind,files=[str(f)],assets={str(f):{'sha256':W.sha(f.read_bytes()),'is':'inert static fixture'}})
        # actual ordinary source output IDs, no source registration/read
        o=X.PC.source_outputs(st,h,PL.POLICY,ROOT)[0];p=remember(pin(o['id'],o['kind'],W.sha(f.read_bytes())));owners[p['id']]=id;stages.append(st);return p
    def command(o,run,ids,department='planning',diagnostic=False):
        sid=o['id'];st=dict(id=sid,department=department,run=run,needs=list(dict.fromkeys(owners[i] for i in ids)),inputs=ids,makes=[o],diagnostic=diagnostic)
        stages.append(st);owners[sid]=sid;return sid
    def mod(module,mode,i,ids,diagnostic=False):
        o=module.declaration(mode,i) if module in (SAS,X.LM,X.RT) else module.declaration(i)
        return command(o,['{py}',module.WORKER,mode],ids,diagnostic=diagnostic)
    def placeholder(p):
        remember(p);i=p['id'];command(dict(id=i,kind=p['kind'],path=i+'/'+i+'.json'),['{py}','regress/scene_pipeline_requests.py'],[],department='character-design')
        # Inert non-draft role declaration; no selected untrusted worker
        # input and no actual approvals or producer execution.
        stages[-1].pop('inputs')
    raw=root('raw-story',text.encode());aux=[root('reader-'+str(i),b'{}')['id'] for i in range(3)]
    sp=env('story-source','story-source',src)['pin'];rp=env('story-reading','story-reading',rd)['pin']
    command(dict(id=sp['id'],kind=sp['kind'],path='story-source.json'),['{py}','studio/source_normalization.py','normalize-source'],[raw['id']])
    command(dict(id=rp['id'],kind=rp['kind'],path='story-reading.json'),['{py}','studio/source_normalization.py','normalize-reading'],[raw['id'],sp['id'],*aux])
    wk,wp,act,ap,prop,pp=fixture(text,src,rd);need=lambda q:(_ for _ in ()).throw(ValueError('unexpected prop fixture')) if not q else None
    need(prop is None);wk['normalized']=sp;wk['reading']=rp;wk['source']=raw;act['source']=raw
    aup=wk['source_authority'];remember(aup);remember(wp);remember(ap)
    mod(SAS,SAS.SOURCE,aup['id'],[raw['id'],sp['id'],rp['id']]);mod(SAS,SAS.WORK,wp['id'],[aup['id']])
    arts=[]
    for z in act['actors']:
        for role in AI.ROLES:
            p=z[role];placeholder(p);arts.append(p['id'])
    ip=act['owner_intent'];placeholder(ip);mod(AI,AI.MODE,ap['id'],[aup['id'],wp['id'],ip['id'],*arts])
    intr=X.I.combine(wk,wp,act,ap,prop,pp);ie=env('intrinsic',X.I.KIND,intr);mod(X.I,X.I.MODE,ie['pin']['id'],[wp['id'],ap['id']])
    work=X.M.compile(src,rd,sp,rp,wk,wp,intr,ie['pin']);we=env('metric-work',X.M.KIND,work);mod(X.M,X.M.MODE,we['pin']['id'],[ie['pin']['id'],sp['id'],rp['id']])
    model=root('segment-model',b'',path=W.MODEL.resolve())
    intent=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='Static source test fixture; no audio')
    raw_intent=W.canon(intent)+b'\n';aip=root('audio-intent',raw_intent,'audio-intent');ae=dict(pin=aip,raw=raw_intent)
    A=X.SA.compile(src,rd);rets=[];by={r['source_entity']:r for r in intr['actors']}
    for n,j in enumerate(work['scenes']):
        docs=[root(f'metric-{n}-doc-{x}',b'{}')['id'] for x in range(5)]
        rigs=[x['rig']['id'] for x in j['actor_intrinsics']];arts=[by[x['source_entity']]['articulation']['id'] for x in j['actor_intrinsics']]
        review=remember(pin(f'metric-review-{n}',X.LM.REVIEW));mod(X.LM,X.LM.REVIEW,review['id'],[we['pin']['id'],*docs,*rigs,*arts])
        # Static approved-shaped metadata only: no actual signed gate fixture.
        p=A['scenes'][n]['plan'];ret=dict(format=X.LM.AR,review=review,source_event=work['source_event'],work=we['pin'],proof=dict(scene=j['scene'],intent=X.LM.intent(work,j),source_plan=p,stage=dict(samples_n=j['native_range'][1]-j['native_range'][0]+1)),authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
        re=env('metric-return-'+str(n),X.LM.RETURN,ret);mod(X.LM,X.LM.RETURN,re['pin']['id'],[review['id']]);rets.append(dict(scene=j['scene'],record=re))
    narrator=None
    if spoken and with_narrator:
        from plan import story_scene_record as AA,story_scene_jobs_record as JJ,story_scene_join_record as JO
        from narration import scene_narration_pre_native as PN,scene_narration_review as G
        from regress.scene_runtime_sound import original
        ar=remember(pin('source-assembly',AA.KIND));mod(AA,AA.MODE,ar['id'],[sp['id'],rp['id']],True)
        jr=remember(pin('source-jobs',JJ.KIND));mod(JJ,JJ.MODE,jr['id'],[ar['id']],True)
        jo=remember(pin('source-join',JO.KIND));mod(JO,JO.MODE,jo['id'],[jr['id']],True)
        align=root('alignment-metadata',b'{}',PN.R.SOURCE)
        # Declare a non-existing source-audio fixture path, never create/read
        # audio. Static-only; RUN is poisoned before ordinary source access.
        f=h/'private-canonical-narrator.wav';ast=dict(id='original-narrator',department='sound',kind=G.AUDIO,files=[str(f)],assets={str(f):{'sha256':'f'*64,'is':'not present static fixture'}})
        o=X.PC.source_outputs(ast,h,PL.POLICY,ROOT)[0];ap=remember(pin(o['id'],o['kind'],'f'*64));owners[ap['id']]=ast['id'];stages.append(ast)
        pre=remember(pin('narrator-pre-native',PN.KIND));mod(PN,PN.MODE,pre['id'],[jo['id'],align['id'],aip['id']],True)
        g=remember(pin('reviewed-global',G.KIND));mod(G,G.MODE,g['id'],[pre['id'],ap['id']],True)
        t=original(src,rd,intent,work['source_event']);t.update(local_source_jobs=jr,reviewed_global=g)
        narrator=env('local-timing',X.L.KIND,t);mod(X.L,X.L.MODE,narrator['pin']['id'],[g['id'],jr['id']],True)
    project=dict(name='fixture-source-pipeline-'+str(k),stages=stages,fps=[24,48,60])
    return project,dict(metric_work=we,intrinsic=ie,metric_returns=rets,segment_model=model,audio_intent=ae,narrator_timing=narrator),current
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
