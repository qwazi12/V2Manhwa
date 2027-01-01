"""Every private worker mode of studio/run.py must be able to publish its own exact receipt, and nothing else.

Inert metadata only: no worker runs, no picture, sound or film is made or read. Two unrelated stories (a wordless kitchen, a spoken mountain hut) supply
the shots, people and things, so no name or count of one story can be what makes a receipt pass."""
import ast,copy,hashlib,json,os,sys,tempfile,unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(HERE)]
from studio import run as RUN,lineage as L,receipt_binding as RB

h=lambda x:hashlib.sha256(str(x).encode()).hexdigest()
STORIES={'kitchen':dict(shot='K2',fps=24,frame=3,side='L',part='apron',actor='cook',people=2,thing='kettle'),
         'mountain':dict(shot='hut-07',fps=60,frame=11,side='C',part='scarf',actor='guide',people=1,thing='lantern')}

def modes():
    out=set()
    for n in dir(RUN):
        if n.endswith(('_MODES','_MODE')):
            v=getattr(RUN,n);out|={v} if isinstance(v,str) else {x for x in v if isinstance(x,str)}
    return sorted(m for m in out if RB.owns(m))

def workers():
    """the worker file of each mode, from the runner's own closed table"""
    import inspect
    s=inspect.getsource(RUN.coordinator_mode);i=s.index('workers={');T=eval(s[i+8:s.index('}',i)+1],dict(vars(RUN)))
    return {m:w for w,ms in T.items() for m in ms}
WORKER=workers()

def declaration(mode,q):
    """the one output the runner accepts for this mode, from the worker's own declaration where it has one"""
    M=RB.module(WORKER[mode]);id='out-'+q['thing'];item=h(q['part']);r=q['fps'];n=q['frame'];i=n*(240//r);one=dict(fps=r,shot=q['shot'],frames=[i,i+1])
    plain=dict(id=id,kind=mode,path=mode+'.json');draws=dict(actor=q['actor'],side=q['side'],part=q['part'],item=item)
    if mode in ('speech-mouth-frame-proof','face-hand-frame-proof'):return dict(plain,**one)
    if mode in RB.FINISH:return plain
    W=WORKER[mode]
    if W=='finish/production_cel_worker.py':return dict(id=id,kind='production-cel-return-set',path='production-cel-returns.json')
    if W=='finish/cel_independent_observer.py':return M.declaration(mode,id,item) if mode==M.OBS else M.declaration(mode,id)
    if W=='finish/production_cel_delivery.py':return M.declaration(mode,id,None if mode==M.DELIVERY else dict(id=item,actor=q['actor'],side=q['side'],part=q['part'],shot=q['shot'],i=i))
    if W=='render/native_environment_package.py':return M.declaration(id)
    if W=='world/environment_art_returns.py':
        return M.catalog_declaration(id) if mode==M.CATALOG else M.declaration(mode,id,item) if mode==M.OBS else M.declaration(mode,id,item,dict(rate=str(r),frame=n,i=i,shot=q['shot'],source_claims_sha256=h('claims')))
    if W in ('world/native_background_coverage.py','assets/generated_design_observation.py'):return M.declaration(mode,id)
    if W=='assets/component_catalog.py':return plain
    if W=='assets/historical_character_archive.py':return dict(plain,path='historical-character-archive.json') if mode==M.ARCHIVE else M.declaration(mode,id,item)
    if W=='assets/historical_character_observation.py':
        if mode==M.IND:return M.declaration(mode,id,item)
        d=M.declaration(mode,id);return dict(d,path=Path(d['path']).name)
    if W=='assets/historical_character_readoption.py':return dict(plain,path='historical-character-readoption-jobs.json')
    if W=='assets/articulation_acquisition.py':return M.declaration(mode,id,item,h('unit')) if mode==M.AO.VISIBLE else M.declaration(mode,id,item)
    if W=='assets/articulation_amodal_intake.py':return M.declaration(mode,id,item)
    if W in ('render/native_render_media_worker.py','render/ordinary_prop_scene_media.py'):
        job=mode==M.JOB;p=mode+'-'+item+('.json' if job else '.png')
        return dict(id=id,kind=mode,path=p if W.endswith('native_render_media_worker.py') else id+'/'+p,draws=draws,frame=n,logical=q['part'],**one)
    clock=dict(rate=str(r),n=n,i=i,shot=q['shot'])
    if W=='render/ordinary_prop_amodal.py':return M.declaration(mode,id) if mode==M.ALL else M.declaration(mode,id,clock,'prop.'+q['thing'])
    if W=='render/ordinary_prop_scene_bridge.py':return M.declaration(mode,id) if mode==M.RENDERED else M.declaration(mode,id,clock)
    if W=='render/ordinary_prop_actor_semantics.py':return M.declaration(mode,id) if mode==M.SEQUENCE else M.declaration(mode,id,dict(shot=q['shot'],frame=n,i=i,fps=[r,1]))
    if W=='world/native_prop_contact_force.py':return M.declaration(id)
    if W=='render/ordinary_prop_visual_story_review.py':return M.declaration(mode,id)
    if W in ('film/ordinary_prop_playback.py','film/ordinary_prop_master.py'):return M.declaration(mode,id,r)
    if W=='film/ordinary_prop_visual_video.py':return dict(id=id,kind=mode,path=f'prop-visual-{r}.mov',fps=r)
    if W=='assets/design_adoption.py':return dict(id=id,kind=mode,path='character-sheet-recipe.json')
    raise AssertionError('no fixture for '+mode)

def kinds(mode,q):
    """the selected roles; for the finishing evidence these are the exact kinds its worker demands"""
    from finish import mouth_frame_proof as MP,mouth_coverage as MC,optical_mouth as OM,optical_face_hand as OF,face_hand_proof as FP
    n=q['people']
    return {'speech-mouth-frame-proof':list(MP.ROLE),'speech-mouth-coverage':[*MC.BASE,*[MP.KIND]*n],'optical-mouth-coverage':[*OM.BASE,*['skeleton']*n,OM.CL.KIND],
        'mouth-component-calibration':['asset-pack','approved-multiview-asset-pack','multiview-component-catalog','component-materialized'],
        'optical-face-hand-coverage':[*OF.BASE,*['asset-pack','skeleton']*n],'face-hand-frame-proof':[*FP.BASE,*['asset-pack','skeleton']*n],
        'face-hand-coverage':['motion','bloodshot-render-candidate',*[FP.KIND]*(n+1)]}.get(mode)

_STAGE={}
def stage(mode,q):
    k=(mode,q['shot'])
    if k not in _STAGE:_STAGE[k]=find_stage(mode,q)
    return copy.deepcopy(_STAGE[k])
def find_stage(mode,q):
    """a stage the runner itself accepts: role counts are found by asking coordinator_mode, never by loosening it"""
    o=declaration(mode,q);K=kinds(mode,q);why=None
    for n in [len(K)] if K else range(1,20):
        for g in range(4):
            st=dict(id='make-'+q['thing'],run=['{py}',WORKER[mode],mode],inputs=[f'in-{n-k:02d}' for k in range(n)],makes=[o])   # not in sorted order, as a real project is free to list them
            if g:st['guard_inputs']=[f'guard-{k}' for k in range(g)]
            try:
                assert RUN.coordinator_mode(st)==mode
                return st,K or ['some-approved-record']*n
            except ValueError as e:why=e
    raise AssertionError(f'{mode}: the runner accepts no stage: {why}')

def receipt(st,mode,q,files,S,G):
    """what the worker returns. The fixed part is checked against the worker's source in Drift, not taken on trust from the table under test."""
    o=st['makes'][0];fixed,rosters=RB.expected(st['run'][1],mode);have=files[o['path']]
    out=dict(o,sha256=have['sha256'])
    if mode in RB.FINISH+RB.CLIPS:out['bytes']=have['bytes']
    if mode=='returns':out=dict(kind=o['kind'],path=o['path'],sha256=have['sha256'],items=q['people'])
    return dict(copy.deepcopy(fixed),output=out,**(dict(selected=sorted(S,key=lambda r:r['id']),guards=sorted(G,key=lambda r:r['id'])) if rosters else {}))

class Case:
    """one stage with its inputs on record and its file written, as the runner leaves it just before it writes the receipt"""
    def __init__(s,mode,q,root):
        s.mode=mode;s.q=q;s.st,K=stage(mode,q);s.root=Path(root);o=s.st['makes'][0]
        row=lambda i,k:dict(id=i,kind=k,version=1,fp=h('fp'+i+q['shot']),sha256=h('b'+i+q['shot']))
        s.S=[row(i,k) for i,k in zip(s.st['inputs'],K)];s.G=[row('code-a','code'),row('report-b','report')]
        s.dir=s.root/'.store'/s.st['id']/'0123456789abcdef-run1-1';f=s.dir/o['path'];f.parent.mkdir(parents=True);f.write_text(json.dumps(dict(note='inert test metadata',shot=q['shot'])))
        s.files=L.files_in(s.dir);s.w=receipt(s.st,mode,q,s.files,s.S,s.G)
        s.m=SimpleNamespace(project='fixture',root=s.root,d=dict(artifacts={r['id']:dict(r,draft=False) for r in s.S+s.G}))
    def ok(s,**k):
        z=dict(st=s.st,w=s.w,files=s.files,inputs=s.S,guards=s.G);z.update(k);return RB.matches(z['st'],z['w'],z['files'],z['inputs'],z['guards'])
    def publish(s,w=None,execution=None):
        slip=L.write_receipt(s.m,s.st,'0123456789abcdef','run1',1,s.st['inputs'],s.dir,['in-process',s.st['run'][1],s.mode],'2027-01-01T00:00:00Z',guard_ids=[r['id'] for r in s.G],
            execution=execution or RUN.coordinator_execution(s.mode),worker_proof=s.w if w is None else w)
        o=s.st['makes'][0]
        for p in [s.dir,*s.dir.rglob('*')]:p.chmod(0o555 if p.is_dir() else 0o444)
        s.m.d['artifacts'][o['id']]=dict(id=o['id'],kind=o['kind'],version=1,sha256=s.files[o['path']]['sha256'],path=os.path.relpath(s.dir/o['path'],s.root),draft=False,
            note=f"stage {s.st['id']}; receipt {slip}; key 0123456789abcdef",parents=s.S,guard_parents=s.G)
        return o['id']
    def unlock(s):
        for p in [s.dir,*s.dir.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)

class T(unittest.TestCase):
    """The hashes of the checker code that a receipt also carries are fixed here, because hashing them takes seconds for each kind and has nothing to do with
    who wrote what. Real holds the two together with the real hashes."""
    def setUp(self):
        for k,v in dict(checks_of=lambda st:{'fixed':'for this test'}).items():
            p=mock.patch.object(L,k,v);p.start();self.addCleanup(p.stop)
    def each(self,only=None):
        for name,q in STORIES.items():
            for mode in only or modes():
                with self.subTest(story=name,mode=mode),tempfile.TemporaryDirectory() as t:
                    c=Case(mode,q,Path(t).resolve())
                    try:yield c
                    finally:c.unlock()

    def test_every_execution_class_is_known_to_the_writer(self):
        """the original fault: 59 modes returned a class that write_receipt refused as unknown, so none of them could ever publish"""
        every={x for n in dir(RUN) if n.endswith(('_MODES','_MODE')) for x in ([getattr(RUN,n)] if isinstance(getattr(RUN,n),str) else getattr(RUN,n)) if isinstance(x,str)}
        for mode in sorted(every):
            with tempfile.TemporaryDirectory() as t,self.subTest(mode=mode):
                try:L.write_receipt(SimpleNamespace(project='p',d=dict(artifacts={})),dict(id='s',run=['{py}','none',mode],makes=[],inputs=[]),'k','r',1,[],t,['x'],'now',execution=RUN.coordinator_execution(mode),worker_proof={})
                except Exception as e:self.assertNotIn('unknown execution receipt',str(e))

    def test_exact_receipt_publishes_and_reads_back(self):
        n=0
        for c in self.each():
            self.assertTrue(c.ok());i=c.publish();self.assertEqual(L.broken(c.m,i,c.st)[0],'',L.broken(c.m,i,c.st)[1]);n+=1
        self.assertEqual(n,2*len(modes()));self.assertEqual(len(modes()),66)

    def test_wrong_statement_is_refused(self):
        for c in self.each():
            for k in list(c.w):
                with self.subTest(missing=k):self.assertFalse(c.ok(w={x:v for x,v in c.w.items() if x!=k}))
                v=c.w[k]
                if type(v) is bool:
                    for bad in (not v,int(v),None):
                        with self.subTest(key=k,bad=bad):self.assertFalse(c.ok(w=dict(c.w,**{k:bad})))
                elif type(v) is str:
                    with self.subTest(key=k):self.assertFalse(c.ok(w=dict(c.w,**{k:v+'x'})))
            self.assertFalse(c.ok(w=dict(c.w,note='extra')));self.assertFalse(c.ok(w={}));self.assertFalse(c.ok(w=None))
            with self.assertRaises(ValueError):c.publish(w={})
            with self.assertRaises(ValueError):c.publish(execution='in-process-metadata')

    def test_wrong_output_is_refused(self):
        for c in self.each():
            o=c.w['output']
            for k in o:
                bad={'sha256':h('other'),'bytes':o.get('bytes',0)+1,'items':0}.get(k,'foreign')
                with self.subTest(key=k):self.assertFalse(c.ok(w=dict(c.w,output=dict(o,**{k:bad}))))
            self.assertFalse(c.ok(w=dict(c.w,output=dict(o,also='this'))))
            self.assertFalse(c.ok(files=dict(c.files,**{'second.json':dict(sha256=h(1),bytes=1)})));self.assertFalse(c.ok(files={}))

    def test_wrong_inputs_are_refused(self):
        for c in self.each():
            self.assertFalse(c.ok(inputs=c.S[1:]));self.assertFalse(c.ok(inputs=c.S+[c.S[0]]));self.assertFalse(c.ok(inputs=[dict(c.S[0],id='stranger'),*c.S[1:]]))
            self.assertFalse(c.ok(guards=c.G+[c.S[0]]))                                       # the same record both selected and guard-only
            if 'selected' in c.w:
                self.assertFalse(c.ok(inputs=[dict(c.S[0],sha256=h('newer')),*c.S[1:]]));self.assertFalse(c.ok(guards=c.G[1:]))
                self.assertFalse(c.ok(w=dict(c.w,selected=c.w['selected'][1:])));self.assertFalse(c.ok(w=dict(c.w,guards=[])))

    def test_finishing_evidence_needs_its_exact_roles(self):
        for c in self.each(RB.FINISH):
            for n,r in enumerate(c.S):
                S=[dict(x,kind='note') if x is r else x for x in c.S]
                with self.subTest(role=r['kind']):self.assertFalse(c.ok(inputs=S,w=dict(c.w,selected=sorted(S,key=lambda x:x['id']))))

    def test_foreign_stage_is_refused(self):
        for c in self.each():
            self.assertFalse(c.ok(st=dict(c.st,diagnostic=True)));self.assertFalse(c.ok(st=dict(c.st,run=['{py}',c.st['run'][1],'other'])))
            self.assertFalse(c.ok(st=dict(c.st,run=['{py}','finish/elsewhere.py',c.mode])));self.assertFalse(c.ok(st=dict(c.st,makes=c.st['makes']*2)))

    def test_a_draft_or_altered_product_does_not_read_back(self):
        for c in self.each():
            i=c.publish();a=c.m.d['artifacts'][i];a['draft']=True;self.assertEqual(L.broken(c.m,i,c.st)[0],'broken');a['draft']=False
            self.assertEqual(L.broken(c.m,i,c.st)[0],'');a['parents']=[dict(c.S[0],fp=h('moved')),*c.S[1:]];self.assertEqual(L.broken(c.m,i,c.st)[0],'broken')

    def test_old_rendered_picture_class_is_unchanged(self):
        """observed-render keeps its own matcher, and a finishing record still cannot pass as a rendered picture"""
        for mode in ('visual-video','observed-render','native-render-visible-acquisition','ordinary-auxiliary-paint'):self.assertFalse(RB.owns(mode))
        for c in self.each(RB.FINISH):self.assertFalse(L.visual_finish_matches(c.st,c.w,c.files))

class Order(unittest.TestCase):
    """the worker lists its inputs by id; the project may list them in any order"""
    def test_auxiliary_recipe(self):
        from render import ordinary_auxiliary as OA
        K=list(OA.COMMON);ids=[f'in-{k:02d}' for k in range(len(K))];o=dict(id='rec',kind=OA.RECIPE,path='ordinary-auxiliary-recipe.json')
        S=[dict(id=i,kind=k,version=1,fp=h(i),sha256=h(k)) for i,k in zip(ids,K)];F={o['path']:dict(sha256=h('out'),bytes=3)}
        w=dict(format=OA.RECIPE_RULE,mode=OA.RECIPE,release=False,provider_authorized=False,selected=S,guards=[],output=dict(o,sha256=h('out'),bytes=3))
        st=lambda x:dict(id='s',run=['{py}','render/ordinary_auxiliary.py',OA.RECIPE],inputs=x,makes=[o])
        self.assertTrue(L.visual_finish_matches(st(ids),w,F,S,[]));self.assertTrue(L.visual_finish_matches(st(ids[::-1]),w,F,S,[]))
        self.assertFalse(L.visual_finish_matches(st(ids[:-1]+['stranger']),w,F,S,[]));self.assertFalse(L.visual_finish_matches(st(ids[:-1]),w,F,S,[]))

class Floor(unittest.TestCase):
    """187 metadata steps had a completion record nobody read: an empty one, or one naming another step's file, was published and passed on every later read.
    The three shapes here are the three the workers use. coordinator_mode is fixed so that the floor is tested alone; the route suites drive it for real."""
    def open_modes(self):
        every={x for n in dir(RUN) if n.endswith(('_MODES','_MODE')) for x in ([getattr(RUN,n)] if isinstance(getattr(RUN,n),str) else getattr(RUN,n)) if isinstance(x,str)}
        return sorted(m for m in every if RUN.coordinator_execution(m)=='in-process-metadata')
    def case(self,q,two=False):
        M=[dict(id=q['thing']+'-plan',kind='plan-note',path='plan.json',shot=q['shot'])]+([dict(id=q['thing']+'-list',kind='plan-list',path='d/list.json')] if two else [])
        F={o['path']:dict(sha256=h(o['id']),bytes=40+n) for n,o in enumerate(M)}
        I=[dict(id=i,kind='source',version=n+1,fp=h('f'+i),sha256=h('s'+i)) for n,i in enumerate((q['actor'],q['part']))];G=[dict(id='code-x',kind='code',version=1,fp=h(5),sha256=h(6))]
        return dict(id='s',run=['{py}','plan/any.py','the-mode'],inputs=[q['part'],q['actor']],makes=M),F,I,G
    def shapes(self,st,F,I,G):
        o=st['makes'][0];x=F[o['path']];pins=dict(selected=I[::-1],guards=G)
        return dict(row=dict(mode='the-mode',output=dict(o,sha256=x['sha256']),production_release=False,**pins),table=dict(release=False,outputs={o['id']:dict(kind=o['kind'],path=o['path'],**x)},**pins),bare=dict(status='HELD',production_eligible=False,sha256=x['sha256']))
    def run_(self,st,w,F,I,G):
        with mock.patch.object(RUN,'coordinator_mode',lambda s:'the-mode'),mock.patch.object(RUN,'coordinator_execution',lambda m:'in-process-metadata'):return RB.floor(st,w,F,I,G)
    def test_each_shape_accepts_its_own_run_and_nothing_else(self):
        for q in STORIES.values():
            st,F,I,G=self.case(q)
            for name,w in self.shapes(st,F,I,G).items():
                with self.subTest(shape=name):
                    self.assertTrue(self.run_(st,w,F,I,G))
                    self.assertFalse(self.run_(st,w,{'plan.json':dict(sha256=h('newer'),bytes=40)},I,G));self.assertFalse(self.run_(st,w,dict(F,**{'extra.json':dict(sha256=h(1),bytes=1)}),I,G));self.assertFalse(self.run_(st,w,{},I,G))
                    for k in RB.NEVER:
                        for v in (True,1,0,None):self.assertFalse(self.run_(st,dict(w,**{k:v}),F,I,G))
                    self.assertFalse(self.run_(st,dict(w,mode='another'),F,I,G))
                    if 'selected' in w:
                        self.assertFalse(self.run_(st,w,F,I[1:],G));self.assertFalse(self.run_(st,w,F,I,[]));self.assertFalse(self.run_(st,w,F,[dict(I[0],sha256=h('moved')),I[1]],G));self.assertFalse(self.run_(st,w,F,[dict(I[0],version=9),I[1]],G))
            w=self.shapes(st,F,I,G)['row']
            for k in ('id','kind','path','shot','sha256'):self.assertFalse(self.run_(st,dict(w,output=dict(w['output'],**{k:'foreign'})),F,I,G));
            for bad in (None,{},[],'done',dict(w,output=None),dict(w,outputs={}),{k:v for k,v in w.items() if k!='output'}):self.assertFalse(self.run_(st,bad,F,I,G))
    def test_every_file_of_a_step_with_two_has_to_be_named(self):
        for q in STORIES.values():
            st,F,I,G=self.case(q,True);T={o['id']:dict(kind=o['kind'],path=o['path'],**F[o['path']]) for o in st['makes']};one=dict(list(T.items())[:1])
            self.assertTrue(self.run_(st,dict(outputs=T,release=False),F,I,G));self.assertFalse(self.run_(st,dict(outputs=one,release=False),F,I,G))
            self.assertFalse(self.run_(st,dict(sha256=F['plan.json']['sha256']),F,I,G));self.assertFalse(self.run_(st,dict(output=dict(st['makes'][0],sha256=F['plan.json']['sha256'])),F,I,G))
    def test_no_metadata_step_can_publish_an_empty_or_foreign_record(self):
        M=self.open_modes();self.assertGreater(len(M),200)
        for m in M:
            st=dict(id='s',run=['{py}','x',m],inputs=[],makes=[dict(id='o',kind=m,path='o.json')])
            for w in ({},None,dict(mode=m,output=dict(id='o',kind=m,path='o.json',sha256=h('another file')),production_release=False)):
                with self.subTest(mode=m),tempfile.TemporaryDirectory() as t,mock.patch.object(RUN,'coordinator_mode',lambda s:m),mock.patch.object(L,'checks_of',lambda s:{}),mock.patch.object(L.OB,'code_of',lambda p:h(0)):
                    (Path(t)/'o.json').write_text('{}')
                    with self.assertRaises(ValueError):L.write_receipt(SimpleNamespace(project='p',d=dict(artifacts={})),st,'k','r',1,[],t,['x'],'now',execution='in-process-metadata',worker_proof=w)

class Real(unittest.TestCase):
    """nothing patched: one finishing record, one private record and one private clip, through the real writer and the real reader"""
    def test_real_path(self):
        for name,mode in (('kitchen','face-hand-coverage'),('mountain','returns'),('mountain','ordinary-prop-visual-video')):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
                c=Case(mode,STORIES[name],Path(t).resolve())
                try:
                    i=c.publish();self.assertEqual(L.broken(c.m,i,c.st)[0],'')
                    c.m.d['artifacts'][i]['sha256']=h('swapped');self.assertEqual(L.broken(c.m,i,c.st)[0],'broken')
                finally:c.unlock()

class Drift(unittest.TestCase):
    """the table must say what the workers' source says: a worker that changes its receipt has to change the table in the same commit"""
    def returned(self,worker):
        t=ast.parse((HERE/worker).read_text());out=[]
        for f in ast.walk(t):
            if isinstance(f,ast.FunctionDef) and (f.name.startswith('stage') or f.name=='worker' or worker==RB.CLIP_WORKER and f.name=='result'):
                for r in ast.walk(f):
                    if isinstance(r,ast.Return) and isinstance(r.value,ast.Call) and getattr(r.value.func,'id','')=='dict':
                        k={a.arg:a.value for a in r.value.keywords}
                        if 'output' in k:out.append(k)
        return out
    def test_keys_and_constants(self):
        for worker,(attr,named,rosters,says) in [*RB.WORKERS.items(),(RB.CLIP_WORKER,RB.CLIP)]:
            with self.subTest(worker=worker):
                want=set(says)|{'output'}|({'format'} if attr else set())|({'mode'} if named else set())|({'selected','guards'} if rosters else set())
                hit=[k for k in self.returned(worker) if set(k)==want]
                self.assertTrue(hit,'no return of the worker has these keys')
                self.assertTrue(any(all(isinstance(k[x],ast.Constant) and RB.same(k[x].value,v) for x,v in says.items()) for k in hit),'a fixed statement differs')
                if attr:self.assertTrue(any(isinstance(k['format'],ast.Name) and k['format'].id==attr for k in hit))
    def test_every_owned_mode_has_a_row(self):
        for m in modes():self.assertTrue(m in RB.CLIPS or WORKER[m] in RB.WORKERS,m)

if __name__=='__main__':unittest.main()
