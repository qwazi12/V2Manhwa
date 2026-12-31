"""RENDER BACKENDS, and the check of what a backend hands back.

A backend is given a verified render request (render/request.py) and the files it names. IT MAY ONLY DRAW. It decides nothing about
movement, timing or camera: where every joint is, which sample every frame shows and through which camera are in the request's files.
Because a backend is other people's code, that is not taken on trust: check() holds what came back to the request.

  flat        a tiny built-in backend for tests: every expected part as a grey stroke on a grey ground. No art, no design, no shading.
  bloodshot   an adapter for the external Bloodshot tool. It writes the job description and the command lines, and runs them ONLY when
              request.permitted() has no objection: the request is on record and approved by the owner's signature, still stands
              against its inputs, and the owner's release-level permission is on record. Otherwise it refuses with every reason and
              runs nothing. The tool is named by the caller; nothing here knows where it is installed.

WHAT COMES BACK   render-result-1 {format, backend, request:{id}, rates:{"24":{frames:[{n, i, image:{path, sha256, width, height},
                    layers:[{id, pixels}], landmarks:{part id:{joint:[px,py]}}}]}}}       paths relative to the result file
RULES (check)
  RB-01 the result is for this request
  RB-02 every rate has exactly the request's frames, each on the request's sample: none missing, none added, none re-timed
  RB-03 every picture is there, unchanged, decodes, and has the request's size
  RB-04 every layer of the request came back on every frame, and no other
  RB-05 every part is where the request's movement and camera put it: a backend that moves a limb, a person or the camera is caught
RB-05 reads landmarks the backend reports. That shows a backend did not CLAIM another movement; that the pixels agree is the picture gate's work
(gates/rendered.py with an independent observer), which this check does not replace."""
import sys,os,json,hashlib,subprocess
from pathlib import Path
import numpy as np, cv2
ROOT=Path(__file__).resolve().parent.parent
for _d in('studio','gates','grey3d','finish','render'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from rendered import finding as _finding,stamp_all,landmark_limit,parent,on_record,Bad
import request as RQ

VERSION=RULES='rb-1.0'; RESULT='render-result-1'; JOB='render-job-1'
GREY=dict(ground=200,near=60,far=150)

def _px(M,p): q=np.array(M,float)@np.append(np.array(p,float),1); return [float(q[0]/q[2]),float(q[1]/q[2])]
def _cameras(camera): return {(s,c['i']):c['matrix'] for s,C in camera['samples'].items() for c in C}
def _bones(plan): return {p['id']:p for A in plan['actors'].values() for p in A['parts']}

# ================================================================ flat
def flat(q,F,out):
    """draw the request as grey strokes into out/; -> render-result-1 (also written to out/result.json). F: request.files()"""
    out=Path(out); W,H=q['size']; cam=_cameras(F['camera']); B=_bones(F['layerplan']); S=F['movement']['samples']; res=dict(format=RESULT,backend='flat',request=dict(id=q['id']),rates={})
    for r,R in q['rates'].items():
        (out/r).mkdir(parents=True,exist_ok=True); rows=[]; E={x['n']:x for x in F['layerplan']['expected'][r]}
        for f in R['frames']:
            im=np.full((H,W),GREY['ground'],np.uint8); px={l:0 for l in q['layers']}; px['background']=W*H; lm={}; M=cam[f['shot'],f['i']]
            for p in sorted((p for p in E[f['n']]['parts'] if p['state']!='out'),key=lambda p:p['order']):          # far to near
                J=S[p['drawn_i']]['actors'][p['actor']]['joints']; b=B[p['id']]; a_,b_=(_px(M,J[j]) for j in b['bone']); lm[p['id']]=dict(zip(b['bone'],(a_,b_)))
                m=np.zeros((H,W),np.uint8); cv2.line(m,tuple(int(round(v)) for v in a_),tuple(int(round(v)) for v in b_),1,max(1,int(round(b['width']*W/4)))); px[p['layer']]=int(m.sum())
                im[m>0]=int(np.interp(p['order'],[0,max(1,len(E[f['n']]['parts']))],[GREY['far'],GREY['near']]))
            ok,png=cv2.imencode('.png',im); name=f"{r}/frame_{f['n']:05d}.png"; (out/name).write_bytes(png.tobytes())
            rows.append(dict(n=f['n'],i=f['i'],image=dict(path=name,sha256=hashlib.sha256(png.tobytes()).hexdigest(),width=W,height=H),layers=[dict(id=l,pixels=px[l]) for l in q['layers']],landmarks=lm))
        res['rates'][r]=dict(frames=rows)
    (out/'result.json').write_text(json.dumps(res)); return res

# ================================================================ what came back, held to the request
WHAT={'RB-01':'a result for this request','RB-02':'exactly the frames of the request, each on its sample','RB-03':'every picture there, unchanged, of the request\'s size','RB-04':'every layer of the request on every frame, and no other','RB-05':'every part where the request\'s movement and camera put it'}
def check(q,F,res,base,artifact=None):
    """findings. q: the request; F: its files as read from the record (request.files); res: render-result-1; base: the folder its paths start from"""
    art=artifact or ('render-result','')
    def f(rule,v,o,ent='film',units=(),unit='result',fault='',at='',**k): return _finding(rule,v,o,WHAT[rule],entity=ent,units=units or ['result'],unit=unit,source='what the backend returned against the render request',checker=('render/backends.py',VERSION),artifact=art,fault=fault,at=at or fault,**k)
    try:
        if not isinstance(res,dict) or res.get('format')!=RESULT or (res.get('request') or {}).get('id')!=q['id']: return [f('RB-01','FAIL','the result is not a render-result-1 for this request',fault='other-request')]
        if set(res.get('rates',{}))!=set(q['rates']): return [f('RB-01','FAIL',f"the result has the rates {sorted(res.get('rates',{}))}; the request asks for {sorted(q['rates'])}",fault='rates')]
        Fn=[f('RB-01','PASS',f"result of backend {res.get('backend')} for request {q['id']}",units=sorted(q['rates']),unit='rates')]; W,H=q['size']; cam=_cameras(F['camera']); B=_bones(F['layerplan']); S=F['movement']['samples']; base=Path(base)
        for r,R in q['rates'].items():
            got=res['rates'][r].get('frames',[]); want=[(x['n'],x['i']) for x in R['frames']]; have=[(x.get('n'),x.get('i')) for x in got]; E={x['n']:x for x in F['layerplan']['expected'][r]}; bad={k:0 for k in WHAT}
            def no(rule,o,ent,n,fault): bad[rule]+=1; Fn.append(f(rule,'FAIL',f'{o} [{r}]',ent,[n],'frames',fault,f'{r}:{n}:{ent}'))
            if have!=want:
                d=len(have)-len(want); no('RB-02',f"{len(have)} frames came back and the request has {len(want)}: {abs(d)} too {'many' if d>0 else 'few'}" if d else f"the frames came back on other samples than the request's: first at frame {next(a[0] for a,b in zip(have,want) if a!=b)}",'film',len(have),'frame-count' if d else 'clock'); continue
            for x in got:
                n=x['n']; im=x.get('image') or {}; p=base/str(im.get('path','')); raw=p.read_bytes() if p.is_file() and base.resolve() in p.resolve().parents else None; pic=None if raw is None else cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
                if raw is None or hashlib.sha256(raw).hexdigest()!=im.get('sha256') or pic is None: no('RB-03','the picture is missing, changed, outside the result folder, or does not decode','film',n,'picture')
                elif pic.shape[:2]!=(H,W) or (im.get('width'),im.get('height'))!=(W,H): no('RB-03',f'the picture is {pic.shape[1]} x {pic.shape[0]}; the request asks for {W} x {H}','film',n,'size')
                L=[l.get('id') for l in x.get('layers',[])]
                for l in sorted(set(q['layers'])-set(L)): no('RB-04',f'layer {l} did not come back on frame {n}',l,n,'layer-missing')
                for l in sorted(set(map(str,L))-set(q['layers'])): no('RB-04',f'layer {l} came back on frame {n} and is not in the request',l,n,'layer-added')
                M=cam[R['frames'][want.index((n,x['i']))]['shot'],x['i']]; lm=x.get('landmarks') or {}; exp={p['id']:p for p in E[n]['parts'] if p['state']!='out'}
                for i in sorted(set(lm)-{p['id'] for p in E[n]['parts']}): no('RB-05',f'{i} is drawn on frame {n} and is no part the request expects there',i,n,'part-added')
                for i,p in exp.items():
                    J=S[p['drawn_i']]['actors'][p['actor']]['joints']
                    for j in B[i]['bone']:
                        w=_px(M,J[j]); g=(lm.get(i) or {}).get(j); lim=landmark_limit(j,H)
                        if not (isinstance(g,list) and len(g)==2 and all(isinstance(v,(int,float)) and v==v for v in g)): no('RB-05',f'no landmark came back for {j} of {i} on frame {n}',i,n,'landmark-missing'); break
                        d=float(np.hypot(g[0]-w[0],g[1]-w[1]))
                        if d>lim: no('RB-05',f"{j} of {i} came back {d:.1f} pixels from where the request's movement and camera put it on frame {n} ({lim:.1f} allowed)",i,n,'moved'); break
            ns=[n for n,_ in want]
            for rule,msg in (('RB-02',f'{len(want)} frames, each on its sample'),('RB-03',f'{len(want)} pictures of {W} x {H}'),('RB-04',f"{len(q['layers'])} layers on every frame"),('RB-05','every landmark within its limit of the request\'s movement')):
                if not bad[rule]: Fn.append(f(rule,'PASS',f'{msg} [{r}]',units=ns,unit='frames',at=r))
        return stamp_all(Fn,art)
    except (KeyError,TypeError,IndexError,AttributeError,ValueError,OSError,StopIteration) as x: return [f('RB-01','FAIL',f'the result could not be checked: {type(x).__name__}: {x}',fault='input')]

def gate(c):
    """for studio/gateset.py (kind of a render result): the render-result-1 file c.file against the ONE request on record as its input, which must still stand"""
    import policy as PL
    me=on_record(c.m,c.id,c.file); no=lambda o:[_finding('RB-01','FAIL',o,WHAT['RB-01'],entity='film',units=['result'],unit='result',artifact=me,checker=('render/backends.py',VERSION),fault='input',at='input')]
    try: _,q=parent(c,RQ.FORMAT)
    except Bad as x: return no(str(x))
    R=RQ.verify(c.m,PL.POLICY,q)
    return no('the request no longer stands: '+'; '.join(R)[:300]) if R else check(q,RQ.files(c.m,q),json.loads(Path(c.file).read_text()),Path(c.file).resolve().parent,me)

# ================================================================ bloodshot
def bloodshot_job(q,m,out,exe,scene='studio_scene'):
    """the job description and the commands for the external tool. Written to out/job.json; nothing is run."""
    out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True); name=lambda d:dict(d,path=str(m.file(d['id']).resolve()))
    job=dict(format=JOB,backend='bloodshot',request=q,inputs=dict({r:name(q['inputs'][r]) for r in RQ.ROLES},designs=[name(d) for d in q['inputs']['designs']]),may=q['may'],may_not=q['may_not'],
             output=dict(folder=str(out),result='result.json',result_format=RESULT),
             commands=[dict(rate=r,argv=[str(exe),'render',scene,str(out/f'raw-{r}.mp4'),'--shutter-samples','1'],env=dict(STUDIO_RENDER_JOB=str(out/'job.json'),STUDIO_RENDER_RATE=r)) for r in q['rates']])
    (out/'job.json').write_text(json.dumps(job)); return job
def bloodshot(m,policy,request_id,out,exe,scene='studio_scene',timeout=3600):
    """run the external tool on an approved request -> (result, findings). Raises request.Refused, having run nothing, unless everything is in order."""
    R=RQ.permitted(m,policy,request_id)
    if not exe or not (Path(exe).is_file() and os.access(exe,os.X_OK)): R.append('the external tool was not named, or is not a program that can be run')
    if R: raise RQ.Refused(R)
    q=json.loads(m.file(request_id).read_text()); job=bloodshot_job(q,m,out,exe,scene)
    for c in job['commands']:
        p=subprocess.run(c['argv'],env=dict(PATH='/usr/bin:/bin',**c['env']),capture_output=True,timeout=timeout)
        if p.returncode: raise RQ.Refused([f"the external tool failed at {c['rate']} a second (exit {p.returncode}); nothing it made is accepted"])
    f=Path(job['output']['folder'])/'result.json'
    try: res=json.loads(f.read_text())
    except (OSError,ValueError): raise RQ.Refused(['the external tool wrote no readable result.json; nothing it made is accepted'])
    return res,check(q,RQ.files(m,q),res,f.parent)

def _r(id,controls,faults): return dict(id=id,family='render',purpose=WHAT[id],applies_to=['frame','layer','body-part'],inputs=['render-1','render-result-1','motion-3','camera-1','picture-plan-2'],unit='frames',tolerance='gates/rendered.py LANDMARK' if id=='RB-05' else 'exact',tolerance_source='gates/rendered.py',department='render',severity='blocking',controls=['f8:'+x for x in controls],faults=['f8:'+x for x in faults],checker='render/backends.py')
REGISTRY=[_r('RB-01',['RB-OK'],['RB-OTHER-REQUEST']),_r('RB-02',['RB-OK'],['RB-ONE-MORE','RB-RETIMED']),_r('RB-03',['RB-OK'],['RB-SIZE']),_r('RB-04',['RB-OK'],['RB-LAYER-LOST']),_r('RB-05',['RB-OK','BS-STUB'],['RB-MOVED-LIMB','RB-MOVED-CAMERA'])]
