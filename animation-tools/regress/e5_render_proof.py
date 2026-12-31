"""E5 render proof and private intermediates. WIP AT HANDOFF: THIS SUITE HAS NEVER BEEN RUN. Expect failures in the suite itself.
Made-up records only; byte strings stand in for files, in temporary folders. No picture, video or sound is made, decoded or
encoded, and no renderer is run. Every fault is re-sealed where a seal would otherwise catch it first, so the rule named is the
rule that catches it. Still to write (names are already in the REGISTRY of render/proof.py and render/intermediate.py):
  proof: test_control_holds, test_control_shots, test_request_edited, test_input_twice, test_unapproved_now, test_authority_control,
         test_authority_unapproved, test_scene_not_on_record, test_executable_changed_now, test_frame_extra, test_frame_twice,
         test_frame_retimed, test_other_native_clock, test_other_cels, test_cel_drawn_for_other_sample, test_output_missing,
         test_output_wrong_size, test_outputs_not_given, test_same_cels_other_pixels, test_self_reported_labels,
         test_private_path_in_proof, test_emit_refuses_landmarks, test_other_settings, test_observer_is_backend, test_decoded_differs,
         test_observed_partly
  intermediates: test_im_root_holds_repo, test_im_media_in_repo, test_im_link_in_store, test_im_root_is_link, test_im_stranger,
         test_im_control_records, test_im_root_named_in_record, test_im_pinned_missing, test_im_plan_no_scope, test_im_plan_edited
  and the mutation check (none was done)."""
import ast,copy,hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'render'),str(R/'studio'),str(R/'gates'),str(R/'grey3d')]
import proof as PP, intermediate as IM
from rendered import digest

W,H=320,180
def sha(b): return hashlib.sha256(b).hexdigest()
def stand_in(key,w=W,h=H):
    """bytes standing in for a rendered file: a picture header of the right size and then a hash. Not a picture: nothing can decode it."""
    return b'\x89PNG\r\n\x1a\n'+(13).to_bytes(4,'big')+b'IHDR'+w.to_bytes(4,'big')+h.to_bytes(4,'big')+b'\x08\x02\x00\x00\x00'+hashlib.sha256(b'stand-in'+key.encode()).digest()
def name(i,kind): return dict(id=i,kind=kind,version=1,fingerprint=sha(b'fp'+i.encode()),sha256=sha(b'file'+i.encode()))

class World:
    """a made-up approved render: 20 native ticks at 240 a second, so 2, 4 and 5 frames at 24, 48 and 60. One actor layer over a background.
    holds=True draws the actor on tens only (a held drawing), so some frames rightly share one picture."""
    def __init__(s,root,rates=(24,48,60),holds=False,size=(W,H)):
        s.M=dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)])
        I=dict(movement=name('movement','movement'),xsheet=name('xsheet','xsheet'),layerplan=name('layerplan','picture-plan'),camera=name('camera','camera'),designs=[name('design','design')])
        fr=lambda r:[dict(n=n,i=n*(240//r),shot='s1') for n in range(20*r//240)]
        q=dict(format='render-1',version='rq-1.0',project='made-up',manifest_rev=7,inputs=I,size=list(size),rates={str(r):dict(fps=[r,1],frames_n=len(fr(r)),frames=fr(r)) for r in rates},layers=['background','a'],may=['draw'],may_not=['movement','timing','camera'])
        q['id']=digest({k:v for k,v in q.items() if k!='manifest_rev'})[:24]; s.q=q
        drawn=lambda i:(i//10*10 if holds else i); cel=lambda d:dict(id=f'cel-a-{d}',sha256=sha(f'cel-a-{d}'.encode())); bg=dict(id='cel-bg',sha256=sha(b'cel-bg'))
        s.L=dict(format='bloodshot-layer-assets-1',request=q['id'],inputs=I,mode='FULL_CANVAS_PREMATTED',rates={r:[dict(f,show={'a':f"a@{drawn(f['i'])}"},layers=[dict(id='background',raster=bg),dict(id='a',raster=cel(drawn(f['i'])),drawn_i=drawn(f['i']))]) for f in Q['frames']] for r,Q in q['rates'].items()})
        cels={l['raster']['id']:l['raster']['sha256'] for r in s.L['rates'].values() for f in r for l in f['layers']}
        s.backend=dict(name='made-up-compositor',version='0.0-test',exe_sha256=sha(b'stand-in executable'))
        A=dict(manifest_rev=7,request=dict(artifact='request',sha256=sha(b'request file'),fingerprint=sha(b'request fp'),version=1,problems=[]),inputs={},scene={r:dict(sha256=sha(b'scene'+r.encode()),problems=[]) for r in q['rates']},backend=dict(s.backend),settings=None)
        for role in PP.REQUEST_ROLES: A['inputs'][I[role]['id']]=dict(role=role,**{k:I[role][k] for k in('kind','version','fingerprint','sha256')},problems=[])
        A['inputs']['design']=dict(role='design',**{k:I['designs'][0][k] for k in('kind','version','fingerprint','sha256')},problems=[])
        A['inputs']['ledger']=dict(role='ledger',kind='bloodshotlayers',version=1,fingerprint=sha(b'fp ledger'),sha256=sha(b'ledger file'),problems=[])
        for i,h in cels.items(): A['inputs'][i]=dict(role='cel',kind='bloodshot-raster',version=1,fingerprint=sha(b'fp'+i.encode()),sha256=h,problems=[])
        s.A=A; s.store=IM.Store(root); s.read=s.store.reader('frame'); s.size=list(size)
        s.p=s.make()
    def key(s,r,n): return json.dumps([[c['layer'],c['sha256']] for c in PP.cels_of(s.L,r,n)])
    def make(s,out=None):
        """what an honest worker hands in: every frame from its own sample, kept under its hash"""
        rates={}
        for r,Q in s.q['rates'].items():
            rows=[]
            for f in Q['frames']:
                b=(out or (lambda r,n:stand_in(s.key(r,n),*s.size)))(r,f['n']); s.store.put('frame',b,'.png'); rows.append(PP.frame_row(f['n'],f['i'],f['shot'],int(r),PP.cels_of(s.L,r,f['n']),sha(b),len(b),s.size))
            rates[r]=rows
        inputs=[dict(role=a['role'],id=i,kind=a['kind'],version=a['version'],fingerprint=a['fingerprint'],sha256=a['sha256'],approval='approved') for i,a in s.A['inputs'].items()]
        return PP.emit(s.q,{k:s.A['request'][k] for k in('artifact','sha256','fingerprint','version')},inputs,{r:v['sha256'] for r,v in s.A['scene'].items()},s.backend,dict(hz=[240,1],samples_n=21),rates,7)
    def observed(s,by='independent-decoder'):
        return dict(observer=dict(name=by,version='1'),frames={r:[dict(n=x['n'],file_sha256=x['output']['sha256'],decoded_sha256=sha(b'pixels'+s.key(r,x['n']).encode()),width=s.size[0],height=s.size[1]) for x in R_['frames']] for r,R_ in s.p['rates'].items()})
    def verify(s,p=None,**k):
        k.setdefault('read',s.read); return PP.verify(s.p if p is None else p,k.pop('q',s.q),k.pop('M',s.M),k.pop('L',s.L),k.pop('A',s.A),**k)
def reseal(p): p['seal']=PP.seal(p); return p
def failing(F): return {x['rule'] for x in F if x['verdict']=='FAIL'}
def verdicts(F,rule): return [x['verdict'] for x in F if x['rule']==rule]

class Proof(unittest.TestCase):
    def setUp(s):
        s.tmp=tempfile.TemporaryDirectory(); s.addCleanup(s.tmp.cleanup); s.root=Path(s.tmp.name)/'private'; s.root.mkdir(); s.w=World(s.root)
    def caught(s,F,rule,also=()):
        """the planted fault is refused, by the rule named and by no other"""
        s.assertEqual(PP.status(F),'REFUSED',[(x['rule'],x['verdict'],x['observed']) for x in F]); s.assertEqual(failing(F),{rule}|set(also),[(x['rule'],x['observed']) for x in F if x['verdict']=='FAIL'])
    def planted(s,change,rule,also=(),**k):
        p=copy.deepcopy(s.w.p); change(p); F=s.w.verify(reseal(p),**k); s.caught(F,rule,also); return F
    def _rate(s,p,r): return p['rates'][r]['frames']
    # ---------------------------------------------------------------- controls
    def test_control_delivered(s):
        F=s.w.verify(exe_sha256=s.w.backend['exe_sha256']); s.assertEqual(failing(F),set(),F); s.assertEqual(PP.status(F),'DELIVERED AS REQUESTED; PICTURE NEEDS REVIEW')
        for r in PP.DELIVERY: s.assertTrue(verdicts(F,r) and set(verdicts(F,r))=={'PASS'},(r,verdicts(F,r)))
        s.assertEqual(verdicts(F,'PP-11'),['NEEDS REVIEW']); s.assertEqual(verdicts(F,'PP-12'),['NEEDS REVIEW']); s.assertEqual(verdicts(F,'PP-13'),['NEEDS REVIEW'])
    def test_control_observed(s):
        F=s.w.verify(observed=s.w.observed()); s.assertEqual(failing(F),set()); s.assertEqual(verdicts(F,'PP-12'),['PASS']); s.assertEqual(verdicts(F,'PP-13'),['NEEDS REVIEW']); s.assertEqual(PP.status(F),'DELIVERED AS REQUESTED; PICTURE NEEDS REVIEW')
    # ---------------------------------------------------------------- planted faults, one per refusal asked for
    def test_reused_for_another_request(s): other=World(s.root,size=(640,360)); s.caught(other.verify(p=s.w.p),'PP-01')
    def test_reused_for_another_rate(s): one=World(s.root,rates=(24,)); s.caught(s.w.verify(p=one.p),'PP-01')
    def test_edited_after_seal(s):
        p=copy.deepcopy(s.w.p); p['rates']['24']['frames'][0]['output']['bytes']+=1; s.caught(s.w.verify(p=p),'PP-01')
    def test_input_not_in_request(s):
        s.planted(lambda p:p['inputs'].append(dict(role='plate',id='stray-plate',kind='bloodshot-raster',version=1,fingerprint=sha(b'x'),sha256=sha(b'y'),approval='approved')),'PP-02')
    def test_input_missing(s): s.planted(lambda p:p['inputs'].remove(next(x for x in p['inputs'] if x['id']=='camera')),'PP-02')
    def test_unapproved_at_render(s): s.planted(lambda p:next(x for x in p['inputs'] if x['id']=='cel-a-10').update(approval='draft'),'PP-03')
    def test_stale_input(s):
        A=copy.deepcopy(s.w.A); A['inputs']['movement'].update(version=2,sha256=sha(b'a new movement')); s.caught(s.w.verify(A=A),'PP-03')
    def test_scene_changed_after_approval(s): s.planted(lambda p:p['scene']['48'].update(sha256=sha(b'a scene with one more layer')),'PP-04')
    def test_other_executable(s): s.planted(lambda p:p['backend'].update(exe_sha256=sha(b'another build')),'PP-05')
    def test_frame_missing(s):
        def cut(p): s._rate(p,'60').pop(2); p['rates']['60']['frames_n']=4
        s.planted(cut,'PP-06')
    def test_other_sample(s): s.planted(lambda p:s._rate(p,'48')[1].update(i=6),'PP-07')
    def test_rate_made_from_another(s): s.planted(lambda p:p['rates']['48'].update(sampled_from='24'),'PP-07')
    def test_output_swapped_after_proof(s):
        h=s.w.p['rates']['24']['frames'][1]['output']['sha256']; s.w.store._place('frame',h,'.png').write_bytes(stand_in('another picture')); s.caught(s.w.verify(),'PP-08')
    def test_frames_duplicated_to_fake_rate(s):
        w=World(s.root); w.p=w.make(lambda r,n:stand_in(w.key('48',n-n%2)) if r=='48' else stand_in(w.key(r,n)))         # 48 a second made of the 24 pictures, each shown twice; every row still claims its own sample
        s.caught(w.verify(),'PP-09')
    def test_self_reported_landmarks(s): s.planted(lambda p:s._rate(p,'24')[0].update(landmarks={'a':{'Lwrist':[10,10]}}),'PP-10')
    def test_backend_fills_decoded_slot(s): s.planted(lambda p:s._rate(p,'24')[0].update(decoded=dict(sha256=sha(b'px'),by=dict(name=p['backend']['name'],version='1'))),'PP-12')
    def test_picture_never_passes(s):
        for F in (s.w.verify(),s.w.verify(observed=s.w.observed()),s.w.verify(read=None)): s.assertEqual(verdicts(F,'PP-13'),['NEEDS REVIEW']); s.assertNotIn('PASS',PP.status(F))
        s.assertEqual(PP.status([]),'REFUSED')

class Intermediates(unittest.TestCase):
    def setUp(s):
        s.tmp=tempfile.TemporaryDirectory(); s.addCleanup(s.tmp.cleanup); s.base=Path(s.tmp.name).resolve(); s.root=s.base/'private'; s.root.mkdir(); s.st=IM.Store(s.root)
        s.b=[stand_in(f'frame {n}') for n in range(4)]; s.refs=[s.st.put('frame',b,'.png') for b in s.b]; s.scene=s.st.put('scene',b'made-up scene text','.txt'); s.proof=s.st.put('proof',b'{"made-up":"proof"}','.json')
    def old(s,seconds=10*86400):
        for d,_,files in os.walk(s.root):
            for x in files: os.utime(Path(d)/x,(1_800_000_000-seconds,1_800_000_000-seconds))
    def plan(s,**k):
        items,odd=s.st.inventory(); a=dict(keep=[s.refs[0]],now=1_800_000_000,kinds=['frame','scene'],older_than_s=86400,max_items=10,max_bytes=10**6); a.update(k); return IM.plan_cleanup(items,odd,**a),items
    def test_im_control_store(s):
        s.assertEqual(s.refs[0],'im:frame:'+sha(s.b[0])); s.assertEqual(s.st.get(s.refs[0]),s.b[0]); s.assertEqual(s.st.put('frame',s.b[0],'.png'),s.refs[0]); s.assertIsNone(s.st.raw('im:frame:'+'0'*64))
        items,odd=s.st.inventory(verify=True); s.assertEqual((len(items),odd),(6,[])); s.assertNotIn(str(s.root),json.dumps(items))
        F=IM.audit(s.st,records=[IM.reference('frame',sha(s.b[0]),len(s.b[0]))],keep=s.refs,listing=['animation-tools/render/proof.py']); s.assertEqual([x['verdict'] for x in F],['PASS']*4,F)
    def test_im_root_in_repo(s):
        s.assertRaises(IM.Unsafe,IM.Store,R.parent); s.assertRaises(IM.Unsafe,IM.guard,R/'render'/'frame.png')
        tree=s.base/'another-repo'; (tree/'.git').mkdir(parents=True); (tree/'renders').mkdir(); s.assertRaises(IM.Unsafe,IM.Store,tree/'renders')
        for bad in ('','private','../private',None): s.assertRaises(IM.Unsafe,IM.Store,bad)
    def test_im_traversal(s):
        for bad in ('im:frame:../../x','im:frame:'+'A'*64,'im:film:'+'0'*64,str(s.root/'frame'),None): s.assertRaises(IM.Unsafe,s.st.raw,bad)
        s.assertRaises(IM.Unsafe,s.st.put,'frame',b'x','/../x.png'); s.assertRaises(IM.Unsafe,s.st.put,'../frame',b'x','.png')
    def test_im_absolute_path_in_record(s):
        for bad in ('/private/renders/f0.png','~/renders/f0.png','C:\\renders\\f0.png','file:///renders/f0.png','renders/../../f0.png','exe=/opt/tool/bin/compositor'): s.assertRaises(IM.Unsafe,IM.public,dict(where=bad))
    def test_im_bytes_swapped(s):
        s.st._place('frame',sha(s.b[2]),'.png').write_bytes(stand_in('another picture')); s.assertRaises(IM.Unsafe,s.st.get,s.refs[2])
    def test_im_control_plan(s):
        s.old(); p,items=s.plan(); s.assertEqual(sorted(a['ref'] for a in p['actions']),sorted(s.refs[1:]+[s.scene])); s.assertEqual((p['dry_run'],p['executes']),(True,False)); s.assertEqual(IM.check_plan(p,items,[s.refs[0]]),[])
    def test_im_plan_not_dry(s): s.old(); s.assertRaises(IM.Unsafe,s.plan,dry_run=False); p,_=s.plan(); s.assertRaises(IM.Unsafe,IM.execute,p)
    def test_im_plan_pinned(s):
        s.old(); p,items=s.plan(); s.assertNotIn(s.refs[0],[a['ref'] for a in p['actions']]); s.assertNotIn(s.proof,[a['ref'] for a in p['actions']]); s.assertTrue(IM.check_plan(p,items,[s.refs[0],s.refs[1]]))
    def test_im_never_deletes(s):
        tree=ast.parse((R/'render/intermediate.py').read_text()); called={n.func.attr if isinstance(n.func,ast.Attribute) else getattr(n.func,'id','') for n in ast.walk(tree) if isinstance(n,ast.Call)}
        s.assertEqual(called&{'unlink','remove','rmdir','rmtree','removedirs','system','run','Popen'},set())
        before=sorted(str(p) for p in s.root.rglob('*') if p.is_file()); s.old(); p,items=s.plan(keep=[]); s.assertEqual(sorted(str(p) for p in s.root.rglob('*') if p.is_file()),before)

if __name__=='__main__': unittest.main(verbosity=2)
