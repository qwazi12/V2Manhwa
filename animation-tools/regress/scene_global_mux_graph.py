# Actual source assembly/metric declarations; inert unexecuted downstream frontier. No media or approvals.
import sys,tempfile,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from regress.scene_pipeline_requests import base
from studio import run as RUN,department_graph as DG,role_output as RO,production_contract as PC,policy as PL
from motion import scene_runtime as RT,scene_ordinary_motion as MO
from studio import scene_ordinary_plan as OP,native_obligation_intent as NOI
from film import scene_global_mux as M,scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
from finish import scene_global_audio_production as A,scene_global_audio_mix as AM,scene_local_audio_intent as LAI,scene_local_effects_master as LM,sound_master as SM
from world import scene_global_state_admission as GS
def build(h,k,single=False):
 p,args,current=base(h,k,single=single)
 owner={o['id']:s['id'] for s in p['stages'] for o in PC.source_outputs(s,h,PL.POLICY,R)}
 def pre(o,worker,mode,ids,guards=()):
  i=o['id'];st=dict(id=i,department='final',run=['{py}',worker,mode],needs=list(dict.fromkeys(owner[x] for x in [*ids,*guards])),inputs=ids,makes=[o])
  if guards:st['guard_inputs']=list(guards)
  p['stages'].append(st);owner[i]=i;return i
 def stub(i,kind,ids=()):
  return pre(dict(id=i,kind=kind,path=RO.scoped(i,'metadata.json')),'regress/scene_pipeline_requests.py','fixture-test-only',list(ids))
 def request(i,mode,ids,r=None):
  q=dict(id=i,mode=mode,needs=list(dict.fromkeys(owner[x] for x in ids)),inputs=ids,params={'output_id':i}|({'fps':r} if r else {}))
  d=DG.extend(p,[q],h);p.update(d['project']);owner[i]=i;return i
 work=args['metric_work']['pin']['id'];audio=args['audio_intent']['pin']['id'];state=[];visual=[work];la=[];effects=[];locals={}
 for n,b in enumerate(args['metric_returns']):
  s=str(n);mr=b['record']['pin']['id'];rr=request('runtime-review-'+s,RT.REVIEW,[mr]);rt=request('runtime-'+s,RT.PLAN,[rr]);plan=request('ordinary-plan-'+s,OP.MODE,[rt]);local_state=[plan]
  # Art/physical upstream frontier is declared only; no machine witnesses or media.
  seed=[stub(f'frontier-{s}-{j}','data',[plan]) for j in range(21)]
  mot=pre(MO.declaration(MO.MOTION,'motion-'+s),MO.WORKER,MO.MOTION,[plan,*seed[:7]])
  cam=pre(MO.declaration(MO.CAMERA,'camera-'+s),MO.WORKER,MO.CAMERA,[plan,mot,*seed[:3]],seed[3:4])
  shot=pre(dict(id='shots-'+s,kind='shot-plan',path=RO.scoped('shots-'+s,'shot-plan.json')),'finish/shot_plan.py','fixture-test-only',[plan,mot])
  noi_roles=[stub(f'noi-{s}-{kind}',kind,[plan,mot]) for kind in ('xsheet','picture-plan','sound-plan')]
  ni='noi-'+s;d=DG.extend(p,[dict(id=ni,mode=NOI.KIND,needs=[owner[i] for i in [plan,mot,*noi_roles]],inputs=[plan,mot,*noi_roles],params={'output_id':ni,'scoped':True})],h);p.update(d['project']);owner[ni]=ni;noi=ni
  clips=[]
  for r in (24,48,60):
   i=f'local-{s}-{r}';clips.append(pre(dict(id=i,kind='video',path=RO.scoped(i,f'visual-{r}.mov'),fps=r),'film/visual_video.py','visual-video',[mot,shot,seed[0]]))
  render=pre(dict(id='render-'+s,kind='rendered',path=RO.scoped('render-'+s,'observed-render.json')),'render/observed_render.py','observed-render',[mot,cam,*clips,*seed[:2]])
  visual.extend([plan,mot,cam,shot,noi,render,*clips]);locals[s]=clips
  join=pre(GS.J.declaration('state-'+s,scoped=True),GS.J.WORKER,GS.J.KIND,[plan,mot,cam,*seed[:len(GS.J.ROLES)]])
  state.append(join)
  li=request('audio-intent-'+s,LAI.MODE,[rt,audio])
  ef=[stub(f'sound-{s}-{j}',kind,[plan]) for j,kind in enumerate([v for v in SM.BASE.values() if v not in ('audio-intent','sound-worker-pcm')]+['sound-worker-pcm']*3)]
  lm=pre(LM.declaration('effects-'+s),LM.WORKER,LM.MODE,[li,*ef]);la.extend([li,lm]);effects.append(ef[-1])
 state=request('whole-state',GS.MODE,[work,*state])
 va=request('whole-visual',V.MODE,visual)
 aa=request('whole-audio',A.MODE,['story-source','story-reading',audio,*la])
 pcm=request('whole-pcm',AM.PCM,[aa,*effects]);am=request('whole-audio-master',AM.MASTER,[aa,pcm])
 for ri,r in enumerate((24,48,60)):
  clip=request(f'whole-clip-{r}',VM.CLIP,[va,*[x[ri] for x in locals.values()]],r)
  vm=request(f'whole-visual-master-{r}',VM.MASTER,[va,clip],r)
  vr=request(f'whole-visual-review-{r}',VR.MODE,[va,clip,vm],r)
  fixed=[va,vm,clip,vr,state,aa,am,pcm]
  adm=request(f'mux-admission-{r}',M.ADMISSION,fixed,r)
  out=request(f'mux-output-{r}',M.OUTPUT,[*fixed,adm],r)
  dec=request(f'mux-decoded-{r}',M.DECODED,[*fixed,adm,out],r)
 return p
class Tests(unittest.TestCase):
 def test_source_canonical_full_raw_dependency_tables(self):
  from studio import media_authority as MA,studio_app as APP
  with tempfile.TemporaryDirectory() as t:
   for k,single in ((0,False),(1,False),(1,True)):
    h=Path(t).resolve()/f'{k}-{single}';h.mkdir();p=build(h,k,single)
    by,out,edges,closure,selected,guards=PC.project_structure(p,PL.POLICY,R,h)
    n=1 if single else 2
    self.assertEqual(sum(RUN.coordinator_mode(s)==NOI.KIND for s in by.values() if s.get('run')),n)
    self.assertEqual(len({out[f'noi-{i}'][0]['path'] for i in range(n)}),n)
    for i in range(n):
     self.assertEqual({x['kind'] for _,x in selected[f'noi-{i}'].values()},set(NOI.ROLES.values()))
     self.assertEqual(len(guards[f'camera-{i}']),1)
    for r in (24,48,60):
     for kind in M.MODES:
      name={M.ADMISSION:'admission',M.OUTPUT:'output',M.DECODED:'decoded'}[kind];sid=f'mux-{name}-{r}';s=by[sid]
      self.assertEqual(RUN.coordinator_mode(s),kind);self.assertEqual(s['makes'][0]['fps'],r)
      self.assertTrue(M.roles(kind,[x['kind'] for _,x in selected[sid].values()]));self.assertFalse(guards[sid])
      self.assertEqual(set(s['inputs']),set(selected[sid]))
      self.assertTrue(RUN.scene_global_mux_inputs(s,list(by.values()),s['inputs']))
     prior=by[f'mux-admission-{r}'];ids=prior['inputs'];bad_rate=next(q for q in (24,48,60) if q!=r)
     def req(ids,needs=None):return dict(id='new-mux-'+str(r),mode=M.ADMISSION,needs=ids if needs is None else needs,inputs=ids,params={'output_id':'new-mux-'+str(r),'fps':r})
     foreign=[x.replace(f'whole-clip-{r}',f'whole-clip-{bad_rate}') for x in ids]
     self.assertRaises(ValueError,DG.extend,p,[req(foreign)],h)
     missing=[x for x in ids if x!='whole-state'];self.assertRaises(ValueError,DG.extend,p,[req(missing)],h)
     self.assertRaises(ValueError,DG.extend,p,[req(missing,ids)],h)
    modes=[s for s in by.values() if s.get('run') and RUN.coordinator_mode(s) in M.MODES]
    self.assertEqual(len(modes),9)
    self.assertEqual(len(MA.roster(p,[s['id'] for s in modes],RUN.coordinator_mode,RUN.MEDIA_MODES)),9)
    self.assertRaises(APP.Held,APP.verify_data_graph,p)
    bad=copy.deepcopy(p);b=next(s for s in bad['stages'] if s['id']=='noi-0');b['makes'][0]['path']='foreign-intent.json'
    with self.assertRaises(ValueError):RUN.coordinator_mode(b)
if __name__=='__main__':unittest.main(verbosity=2)
