"""Independent original single-scene fixtures on the canonical source-local
scene assembly/job/join/metric route. No source rewrite, media or live read.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from plan import story_scene_assembly as SA,story_scene_jobs as SJ,story_scene_join as SC,story_scene_record as SR,story_scene_jobs_record as JR,story_scene_join_record as CR,readings as RD,story,planner as PP
from series import scene_asset_source as SAS
from motion import worker as W,stage as ST,layout_requirements as Q
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA
from manifest import Manifest
from gateset import Ctx
from regress.layout_requirements import fixture
from regress.typed_story_scene_assembly import pair as multi_pair,A as MULTI_A,B as MULTI_B
import keys
T='2027-01-01T06:00:00Z'
def one_source(name,place,prop,other=None,*,uncued=False,no_location=False):
    text=(f'{name} waits.' if no_location else f'In a {place}, {name} waits.')+f' {name} looks at a {prop}.'
    if other:text+=f' {other} nods.' if uncued else f' In the {place}, {other} waits. {other} nods.'
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,actor,places=(),target=None):put(i,'event',u,q,verb=v,actor=p+actor,places=[[w,p+x] for w,x in places],**({'target':p+target} if target else {}))
        if not no_location:ent('room',1,'a '+place,'place',place)
        ent('person',1,name,'person',name);ev('wait',1,'waits','wait','person',[] if no_location else [['in','room']])
        ref('again',2,name,'person');ent('prop',2,'a '+prop,'thing',prop);ev('look',2,'looks','look','person',[['at','prop']],'prop')
        if other:
            ent('other',3,other,'person',other)
            if uncued:ev('nod',3,'nods','nod','other')
            else:
                ref('room3',3,'the '+place,'room');ev('wait2',3,'waits','wait','other',[['in','room']])
                ref('other4',4,other,'other');ev('nod',4,'nods','nod','other')
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg);return text,story.text_source(text,'typed story'),C['reading'],C,files,reg
class Tests(unittest.TestCase):
    def test_two_single_scene_sources_and_multi_scene_fence(self):
        for args in [('Ivo','conservatory','clock',None),('Nia','greenhouse','terrarium','Sol')]:
            text,S,R,C,files,reg=one_source(*args);self.assertFalse(R['unresolved'],C);self.assertFalse(SA.requires_scene_assembly(R))
            a=SA.compile(S,R);j=SJ.compile(S,R,a);z=SC.compile(S,R,a,j);self.assertEqual(len(a['scenes']),1);self.assertTrue(a['production_blocking'] and j['production_blocking'] and z['production_blocking'])
            self.assertEqual(a['scenes'][0]['source_units'],[u['id'] for u in S['units']]);self.assertEqual({x['event'] for x in a['global_actions'] if x['role']=='told'},{e['id'] for e in R['events']});self.assertEqual(a['scenes'][0]['global_frames'],[0,a['clock']['plan_frames']]);self.assertEqual(a['clock']['native_samples'],a['clock']['plan_frames']*10+1)
            self.assertEqual(z['cuts'],[]);self.assertEqual(z['recurrences'],[]);self.assertEqual(z['cross_scene_source_order'],[]);self.assertEqual(a['transitions'],[]);self.assertEqual(a['cross_scene_source_relations'],[])
            self.assertNotIn('CROSS_LOCATION_STATE_AND_DIEGETIC_TRANSITION_REVIEW',a['holds']);self.assertIn('SOURCE_LOCAL_WORLD_AND_LIFECYCLE_REVIEW',a['holds']);self.assertIn('MEASURED_NARRATION_ALIGNMENT',a['holds'])
            self.assertTrue(all(a['clock']['exports'][str(f)]*24==a['clock']['plan_frames']*f for f in [24,48,60]))
            # Same source identity, scene-local metric planning and actual
            # native stage data; no shared/copy pose or invented contact.
            scope=SAS.source_scope(S,R,W.sha(text.encode()));self.assertEqual({q['source_entity'] for q in scope['entities']},{e['id'] for e in R['entities']});self.assertTrue(all(x['design_approved'] is False for x in SAS.design_jobs(scope)))
            with tempfile.TemporaryDirectory() as td:
                folder=Path(td).resolve();s=a['scenes'][0];p=s['plan'];K,B,Pr,rigs=fixture(p,folder);sr,pr=W.canon(s['source']),W.canon(p);rq=Q.request(sr,pr);self.assertFalse(rq['holds'],rq['holds'])
                _,_,layout=Q.compare_candidate(rq,sr,pr,W.canon(K),W.canon(B),W.canon(Pr),rigs);stage=ST.from_plan(p,layout['layout']);self.assertFalse(ST.problems(stage));self.assertEqual({r['id'] for r in stage['people']},set(j['scenes'][0]['actor_ids']))
        for text in (MULTI_A,MULTI_B):
            S,R,*_=multi_pair(text);self.assertTrue(SA.requires_scene_assembly(R));a=SA.compile(S,R);self.assertEqual(len(a['scenes']),2);self.assertIn('CROSS_LOCATION_STATE_AND_DIEGETIC_TRANSITION_REVIEW',a['holds'])
    def test_ordinary_single_scene_unlocated_unknown_and_forged_scope_held(self):
        for kw,msg in [({'uncued':True},'unlocated new actor'),({'no_location':True},'named location')]:
            _,S,R,C,*_=one_source('Ivo','conservatory','clock','Sol' if kw.get('uncued') else None,**kw)
            self.assertFalse(R['unresolved'],C)
            with self.assertRaisesRegex(ValueError,msg):SA.compile(S,R)
        _,S,R,*_=one_source('Ivo','conservatory','clock');bad=copy.deepcopy(R);bad['events'][0]['manner']=[]
        with self.assertRaises(ValueError):SA.compile(S,bad)
        bad=copy.deepcopy(R);bad['worker']='fictional-reader'
        with self.assertRaises(ValueError):SA.compile(S,bad)
    def test_exact_factory_opt_in_and_registered_single_scene_chain(self):
        text,S,R,C,files,reg=one_source('Ivo','conservatory','clock')
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();d=h/'project';d.mkdir();out=d/'output';out.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            P=PP.make(S,reading=R,delivery_rates=(24,48,60));rv=RD.review(P,people['reviewer'],'disposable exact independent source review')
            m=Manifest(out/'manifest.json',project='single-source-factory',trust=trust)
            def ref(label,raw):
                f=d/label;raw=raw if type(raw) is bytes else W.canon(raw);f.write_bytes(raw);m.register('src:'+label,'data',os.path.relpath(f,out),draft=False);return dict(path=str(f),sha256=W.sha(raw))
            spec=dict(format=PF.FORMAT,name=m.project,source=dict(format='typed-text',ref=ref('source.txt',text.encode())),fps=[24,48,60],derive_plan=True,reader_pair=dict(first=ref('first.json',files[0]),second=ref('second.json',files[1]),register=ref('register.json',reg)),reading_review=ref('review.json',rv))
            default=PF.create(W.canon(spec),W.sha(W.canon(spec)),d);self.assertIn('plan',default['stage_ids']);self.assertNotIn(SR.KIND,default['stage_ids'])
            att=RA.create(m,'src:source.txt','src:register.json',['src:first.json','src:second.json'],'src:review.json',[people['reader-a'],people['reader-b']],people['reviewer']);spec['reader_attestations']=ref('attest.json',att)
            spec.update(typed_scene_pipeline=True,typed_scene_source_authority=True)
            made=PF.create(W.canon(spec),W.sha(W.canon(spec)),d);project=made['project'];stages={s['id']:s for s in project['stages']}
            self.assertEqual(made['capability']['scene_count'],1);self.assertNotIn('plan',stages);self.assertTrue(all(stages[k]['diagnostic'] for k in (SR.KIND,JR.KIND,CR.KIND)));self.assertFalse(stages[SAS.SOURCE]['diagnostic']);self.assertFalse(stages[SAS.WORK]['diagnostic'])
            path=d/'factory-project.json';path.write_bytes(W.canon(project));PF.RUN.load(path,out)
            m.source(project['source']['origin'],True,people['owner'])
            # Same real ordinary worker metadata and gates. No art or native
            # media. Only disposable source receipt fixture keys are used.
            for k,mod,mode in [('source-normalization',SN,'normalize-source'),('reading-normalization',SN,'normalize-reading'),(SAS.SOURCE,SAS,SAS.SOURCE),(SAS.WORK,SAS,SAS.WORK),(SR.KIND,SR,SR.MODE),(JR.KIND,JR,JR.MODE),(CR.KIND,CR,CR.MODE)]:
                st=stages[k];o=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/(k+'-1');folder.mkdir(parents=True)
                if mod==SN:SN.stage(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,diagnostic=st['diagnostic'])
                elif mod==SAS:SAS.stage_metadata(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,code_only=False)
                else:mod.stage_metadata(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,diagnostic=True,code_only=False)
                p=out/o['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((folder/o['path']).read_bytes());m.register(o['id'],o['kind'],str(p.relative_to(out)),parents=st['inputs'],draft=st['diagnostic'])
                c=Ctx(ROOT,project,p,m=m,id=o['id']);gate=SN.source_gate if k=='source-normalization' else SN.reading_gate if k=='reading-normalization' else mod.gate
                verdict=[x['verdict'] for x in gate(c)];self.assertEqual(verdict,['PASS','PASS'] if k=='reading-normalization' else ['PASS'] if mod in (SN,SAS) else ['PASS','NEEDS REVIEW'],gate(c))
                if mod in (SN,SAS):
                    import gateset as GS,policy as PL
                    result=GS.run_gates(m,o['id'],PL.POLICY,c);self.assertTrue(result and all(x=='PASS' for x in result.values()),result)
            a=W.exact_json(m.file(SR.KIND).read_bytes(),'actual registered scene record');self.assertEqual(len(a['assembly']['scenes']),1);self.assertTrue(a['production_blocking']);self.assertTrue(m.d['artifacts'][SR.KIND]['draft'])
            m.file('src:source.txt').write_text(text+' ');self.assertEqual(CR.gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
