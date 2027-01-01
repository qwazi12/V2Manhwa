"""Actual closed DG static continuation tests with inert metadata pins only."""
import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import chapter_pipeline_requests as B,production_contract as PC,policy as PL,run as RUN
from regress import chapter_scene_intrinsic_metric_work as IF
from regress.source_fixture_helpers import pin,write_text
from motion import worker as W
from plan import schema as X
from assets import c2_metadata as CM,rig_successors as RS,articulation_pipeline as AP,design_adoption as DA

class Graph:
    def __init__(self,h,name):
        self.h=h;self.p=dict(name=name,fps=[24,48,60],stages=[]);self.pins={};self.owners={};self.rawcounter=0
    def raw(self,label,kind='data',digest=None,path=None):
        path=str(path or (self.h/(label+'.json')))
        d=digest or W.sha(label.encode());st=dict(id='given-'+label,department='intake',kind=kind,files=[path],assets={path:{'sha256':d}})
        o=PC.source_outputs(st,self.h,PL.POLICY,ROOT)[0];i=o['id'];self.p['stages'].append(st);self.owners[i]=st['id'];q=pin(i,o['kind'],d);self.pins[i]=q;return q
    def stage(self,i,worker,mode,makes,ids):
        st=dict(id=i,department='planning',needs=list(dict.fromkeys(self.owners[x] for x in ids)),inputs=list(ids),run=['{py}',worker,mode],makes=[makes])
        self.p['stages'].append(st);self.owners[i]=i;q=pin(i,makes['kind']);self.pins[i]=q;return q
    def dummy(self,n):
        a=[]
        for j in range(n):
            self.rawcounter+=1;a.append(self.raw('dummy-'+str(self.rawcounter))['id'])
        return a
    def doc(self,p,d):
        raw=W.canon(d)+b'\n';q=dict(p,sha256=W.sha(raw));self.pins[q['id']]=q;return dict(pin=q,raw=raw)

def fixture(h,args):
    f=IF.Tests();q,S,R,work,wp,actor,ap,prop,pp,geometry,env,ep=f.fixture(h,*args)
    g=Graph(h,args[0])
    # Base declarations are inert, not a source/approval fixture run. New
    # downstream graph uses actual DG mode/static predecessor validation.
    sp=g.raw('canonical-package');work['source']=sp
    for k,kind in [('normalized','story-source'),('reading','story-reading'),('chapter_record','chapter-source-record'),('research','series-research')]:
        i=k.replace('_','-');work[k]=g.stage(i,'studio/project_factory.py','adopt',dict(id=i,kind=kind,path=i+'.json'),g.dummy(1))
    source=g.stage('source-authority',B.C.WORKER,B.C.SOURCE,B.C.declaration(B.C.SOURCE,'source-authority'),g.dummy(5))
    work['source_authority']=source;work['provider_authorized']=False
    wp0=g.stage('source-work',B.C.WORKER,B.C.WORK,B.C.declaration(B.C.WORK,'source-work'),['source-authority']);we=g.doc(wp0,work);wp=we['pin']
    for z in (actor,prop,env):z.update(source_work=wp,source=sp,source_authority=source,chapter_record=work['chapter_record'])
    # Exact actual declared actor package producers; their metadata contents
    # are supplied fixture pins, not real art or independent observations.
    for k,v in actor['actors'][0].items():
        if k not in B.CAB.ROLES:continue
        i=v['id'];mode,worker,mk={
            'sheet':('c2-sheet-approved',RUN.C2_METADATA_WORKER,CM.declaration('c2-sheet-approved',i)),
            'rig':('canonical-skeleton',RUN.RIG_SUCCESSOR_WORKER,RS.declaration('canonical-skeleton',i)),
            'pack':('canonical-asset-pack',RUN.RIG_SUCCESSOR_WORKER,RS.declaration('canonical-asset-pack',i)),
            'adoption':('candidate-design-adoption',RUN.DESIGN_ADOPTION_WORKER,dict(id=i,kind=DA.ADOPT_KIND,path='candidate-design-adoption.json')),
            'articulation':('articulation-adopt',RUN.ARTICULATION_WORKER,AP.declaration('articulation-adopt',i))}[k]
        g.stage(i,worker,mode,mk,g.dummy(1));g.pins[i]=v
    ap0=g.stage('actor',B.A.WORKER,B.A.BIND,B.A.declaration(B.A.BIND,'actor'),g.dummy(1));ae=g.doc(ap0,actor);ap=ae['pin']
    pp0=g.stage('prop',B.P.WORKER,B.P.BIND,B.P.declaration(B.P.BIND,'prop'),g.dummy(1));pe=g.doc(pp0,prop);pp=pe['pin']
    ep0=g.stage('environment',B.E.WORKER,B.E.BIND,B.E.declaration(B.E.BIND,'environment'),g.dummy(1));ee=g.doc(ep0,env);ep=ee['pin']
    return g,(q,S,R,work,wp,actor,ap,prop,pp,geometry,env,ep),dict(source_work=we,actor_binding=ae,prop_binding=pe,environment_binding=ee)

def intent(g,mode):
    d=dict(format='audio-intent-1',effects=True,narration=mode,reason='Independent explicit documentary intent template')
    b=W.canon(d)+b'\n';p=g.raw('audio-intent','audio-intent',W.sha(b));return dict(pin=p,raw=b)

class Tests(unittest.TestCase):
    def test_spoken_source_graph_is_private_and_held(self):
        with tempfile.TemporaryDirectory() as t:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall'],['clock'])]:
                g,data,inputs=fixture(Path(t).resolve(),args)
                a=intent(g,'spoken');m=g.raw('narration-metadata',B.N.R.SOURCE);b=g.raw('original-audio',B.N.AUDIO,path=g.h/'not-read.wav')
                out=B.continuation(g.p,g.h,dict(source_work=inputs['source_work'],audio_intent=a,narration_metadata=m,narration_audio=b),g.pins)
                self.assertEqual([r['mode'] for r in out['requests']],list(B.N.MODES));self.assertFalse(out['can_execute']);self.assertTrue(out['holds']);self.assertFalse((g.h/'not-read.wav').exists())
                self.assertEqual(B.continuation(out['project'],g.h,dict(source_work=inputs['source_work'],audio_intent=a,narration_metadata=m,narration_audio=b),g.pins)['requests'],[])
                bad=dict(m,sha256='f'*64)
                with self.assertRaises(ValueError):B.continuation(g.p,g.h,dict(source_work=inputs['source_work'],audio_intent=a,narration_metadata=bad,narration_audio=b),g.pins)
    def test_grouped_design_tools_and_exact_current_crop_scope(self):
        from assets import chapter_scene_design_dispatch as D
        from studio import gateset as GS,provider_doc_record as PDR
        with tempfile.TemporaryDirectory() as t:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall'],['clock'])]:
                g,data,inputs=fixture(Path(t).resolve(),args);work=data[3]
                a=intent(g,'wordless');roots=[]
                for k in D.TOOL:
                    v=g.raw(k,k)
                    self.assertEqual(v['kind'],k);self.assertIn(k,PL.POLICY['given']);self.assertEqual(GS.routed(k,'source-record')[0],PDR.source)
                choices=[x['job'] for x in D.roster(work) if x['subject']['kind']=='character' and not x['holds']];self.assertTrue(choices)
                jobs={j['job_id']:j for j in work['jobs']}
                wanted={p['crop_sha256'] for j in choices for p in jobs[j]['source_panels']}
                for i,h in enumerate(sorted(wanted)):
                    v=g.raw('crop-'+str(i),'panel',digest=h);roots.append(v['id'])
                # All exact given source crop roots precede the chapter record.
                cp=next(x for x in g.p['stages'] if x['id']=='chapter-record')
                cp['needs'] += [g.owners[i] for i in roots];cp['inputs'] += roots
                give=[x for x in g.p['stages'] if 'files' in x];derived=[x for x in g.p['stages'] if 'run' in x];g.p['stages']=give+derived
                out=B.continuation(g.p,g.h,dict(source_work=inputs['source_work'],audio_intent=a,design_selection=choices),g.pins)
                self.assertEqual([r['mode'] for r in out['requests']],list(D.MODES))
                self.assertEqual(len(out['design_work']),len(choices));self.assertTrue(all(x['candidate_request_count']==len(x['required_roles']) and not x['provider_authorized'] for x in out['design_work']))
                dispatch=out['requests'][1];self.assertEqual(set(dispatch['inputs'][1:]),set(roots));self.assertFalse(out['can_execute'])
                # Missing current crop prevents dispatch; never substitute other art.
                bad=dict(g.pins);bad.pop(roots[0]);v=B.continuation(g.p,g.h,dict(source_work=inputs['source_work'],audio_intent=a,design_selection=choices),bad);self.assertNotIn('grouped_design_jobs',v['global_roles'])
                with self.assertRaises(ValueError):B.continuation(g.p,g.h,dict(source_work=inputs['source_work'],audio_intent=a,design_selection=['foreign']),g.pins)
    def test_chapter_scoped_provider_tools(self):
        from studio import provider_tool_inputs as PTI
        from assets import chapter_scene_design_dispatch as D
        with tempfile.TemporaryDirectory() as t:
            g,data,inputs=fixture(Path(t).resolve(),('oak','Mira','waits',['shop','yard'],['cup','crate']))
            fields=dict(source_work=inputs['source_work'],audio_intent=intent(g,'wordless'))
            tools={}
            for key in PTI.ROOTS:
                path=g.h/(key+'.txt')
                raw=('inert declaration '+key).encode()
                path.write_text(raw.decode("utf-8"),encoding="utf-8")
                tools[key]=dict(path=str(path),sha256=W.sha(raw))
            def source(label,ref,kind,*,given,department):
                self.assertTrue(given)
                p=g.raw(label,kind,ref['sha256'],ref['path'])
                st=g.p['stages'][-1]
                st.update(id='src-'+label,department=department)
                st['assets'][ref['path']]['is']='exact caller-pinned '+label
                g.owners[p['id']]=st['id']
            PTI.attach_chapter(tools,g.h,source)
            out=B.continuation(g.p,g.h,fields,g.pins)
            req=next(x for x in out['requests'] if x['mode']==D.REQUEST)
            self.assertEqual(req['inputs'],['source-work',*(k+':design-tool-'+k for k in D.TOOL)])
            self.assertFalse(out['can_execute'])
            by,outputs,*_=PC.project_structure(g.p,PL.POLICY,ROOT,g.h)
            owners={o['id']:(sid,o) for sid,rows in outputs.items() for o in rows}
            def resolve(current):
                return PTI.chapter_tools(by,owners,g.pins,g.h,current=current)
            env=PTI.environment_tools(resolve(lambda i,k:g.pins[i]))
            for k,p in env.items():
                prefix='environment-tool-' if k in ('provider-model','provider-command') else 'art-'
                self.assertEqual(p['id'],k+':'+prefix+k)
            self.assertEqual(len(env),4)
            with self.assertRaises(ValueError):resolve(lambda i,k:None)
            with self.assertRaises(ValueError):resolve(lambda i,k:dict(g.pins[i],version=999))
            key='environment-tool-provider-command'
            sid=PTI.ROOTS[key]
            i='provider-command:'+key
            for bad in [dict(g.pins,extra=pin('extra','provider-command')),
                        {j:p for j,p in g.pins.items() if j!=i},
                        dict(g.pins,**{i:dict(g.pins[i],sha256='0'*64)})]:
                with self.assertRaises(ValueError):B.continuation(g.p,g.h,fields,bad)
            for field,value in [('department','drawing'),('diagnostic',True)]:
                with patch.dict(by[sid],{field:value}):
                    with self.assertRaises(ValueError):resolve(lambda i,k:g.pins[i])
            for bad in [{j:p for j,p in tools.items() if j!=key},dict(tools,foreign=tools[key]),
                        dict(tools,**{key:tools['art-provider-command']})]:
                with self.assertRaises(ValueError):PTI.attach_chapter(bad,g.h,lambda *a,**kw:None)
                with self.assertRaises(ValueError):
                    PTI.verify_report(dict(factory=dict(chapter_design_tools=tools)),dict(chapter_design_tools=bad))
            Path(tools[key]['path']).unlink()
            with self.assertRaises(ValueError):PTI.attach_chapter(tools,g.h,lambda *a,**kw:None)
    def test_current_local_metadata_to_complete_ordinary_graph(self):
        with tempfile.TemporaryDirectory() as t:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall'],['clock'])]:
                g,data,inputs=fixture(Path(t).resolve(),args);inputs['audio_intent']=intent(g,'wordless')
                # Only static expected output fixture; no actual source gate or
                # independent asset review is claimed. Actual worker still
                # replays current source/asset receipts before using this role.
                w=B.M.compile_scope(*data);w['actual_source_coverage_verified']=True;w['scope_sha256']=X.sha({k:v for k,v in w.items() if k!='scope_sha256'})
                pp=g.stage('metric-work',B.M.WORKER,B.M.MODE,B.M.declaration('metric-work'),['source-work','actor','environment','prop']);inputs['metric_work']=g.doc(pp,w)
                inputs['metric_documents']={z['scene']:[g.raw(z['scene']+'-doc-'+str(i)) for i in range(5)] for z in w['scenes']}
                inputs['segment_model']=g.raw('model','data',W.sha(W.MODEL.read_bytes()),W.MODEL)
                out=B.continuation(g.p,g.h,inputs,g.pins)
                self.assertEqual(len(out['scenes']),len(args[3]));self.assertIn('source_scope',out['global_roles']);self.assertTrue(all('motion' in x and 'camera' in x and 'audio_intent' in x for x in out['scenes']));self.assertFalse(out['production_release'])
                self.assertEqual(B.continuation(out['project'],g.h,inputs,g.pins)['requests'],[])
                with patch.object(RUN,'load',side_effect=AssertionError('private read')) as read:
                    p=g.h/'p.json';write_text(p,W.canon(out['project']));x,c=RUN.run(p,g.h/'out',approved_media=True);self.assertEqual(c,3);read.assert_not_called()
                broken=copy.deepcopy(inputs);broken['metric_documents'].pop(w['scenes'][-1]['scene'])
                self.assertNotIn('source_scope',B.continuation(g.p,g.h,broken,g.pins)['global_roles'])
if __name__=='__main__':unittest.main()
