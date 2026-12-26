"""AUDIT DIAGNOSTIC. No drawing, no render, no paid calls. Runs every deterministic worker on the chapter 34 sample, times it, then plants faults and records who catches them.
python3 audit/diagnose.py OUT.json    (needs MANHWA_PROJECT only for the two chapter.py probes)"""
import sys,json,subprocess,time,copy,tempfile,os,hashlib,re; from pathlib import Path
R=Path(__file__).resolve().parent.parent; PY=sys.executable; T=Path(tempfile.mkdtemp()); out=[]
def run(name,cmd,cwd=R,ok=None):
    t=time.time(); p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True); o=p.stdout+p.stderr; good=(p.returncode==0) if ok is None else (ok in o)
    r=dict(step=name,cmd=' '.join(str(c).replace(str(R),'.').replace(str(T),'TMP') for c in cmd[1:]),exit=p.returncode,seconds=round(time.time()-t,2),ran=True,passed=good,tail=[l[:160] for l in o.strip().splitlines()[-3:]]); out.append(r); print(f"{'ok ' if good else 'BAD'} {r['seconds']:6.1f}s  {name}",flush=True); return o,p.returncode
G=R/'grey3d'
# ---- 1. normal chain
run('plan gate self-test',[PY,'test_plan_gate.py'],R/'gate')
run('world engine self-test (planted faults + physics)',[PY,'test_world.py'],R/'world')
run('world gate on the courtyard',[PY,'qa.py','ch34-courtyard.json'],R/'world')
b0=(G/'bake.json').read_bytes(); run('bake: scene -> positions of every joint every frame',[PY,'bake.py'],G); same=hashlib.sha256(b0).hexdigest()==hashlib.sha256((G/'bake.json').read_bytes()).hexdigest()
out.append(dict(step='bake is reproducible (same bytes twice)',ran=True,passed=same)); (G/'bake.json').write_bytes(b0)
run('joint range check',[PY,'joint_check.py'],G); run('movement check',[PY,'check3d.py'],G,ok='PASS: no faults'); run('camera gate',[PY,'camera_gate.py','shots34','scene34',str(T/'cam')],G,ok='GATE: PASS')
ob,_=run('blocking gate, all shots',[PY,'gates/blocking.py','all']); run('contact events',[PY,'gates/interaction_check.py']); orr,_=run('regression library',[PY,'regress/run.py']); run('all gates, one report',[PY,'gates/run_all.py'])
run('chapter plan totals',[PY,'plan/chapter34.py'])
# ---- 2. planted faults
B=json.loads(b0); F=B['frames']
def bake(fn): b=copy.deepcopy(B); fn(b['frames'],b); p=T/f'{fn.__name__}.json'; p.write_text(json.dumps(b)); return p
def catchers(p):
    """every FAIL line each checker prints; a fault is caught when a checker prints a FAIL it did not print for the untouched scene"""
    c={}
    for n,cmd,cwd in[('joint_check',[PY,'joint_check.py',p],G),('blocking',[PY,'gates/blocking.py','all',p],R),('interaction',[PY,'gates/interaction_check.py',p],R),('regress(current scene)',[PY,'regress/run.py',p],R)]:
        q=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True); o=q.stdout+q.stderr; c[n]=set(re.sub(r'\[[0-9, ]+\]','[frames]',l.strip())[:150] for l in o.splitlines() if 'FAIL' in l or 'Traceback' in l or 'Error' in l)      # frame numbers removed, so a renumbered old fault is not counted as a new catch
    return c
base=catchers(G/'bake.json')
def drop_frames(f,b): del f[400:410]                                   # ten frames missing in the middle
def shift_after_cut(f,b):                                             # hero stands 2 m away for the whole of the last shot: positions disagree across the cut
    for x in f:
        if x['n'].split()[0]=='W':
            for k,v in x['J']['hero'].items():
                if isinstance(v,list) and len(v)==3: v[0]+=2.0
def hand_off(f,b):                                                    # the supporting hand lets go after the catch
    for x in f:
        if x['n'].split()[0]=='W': x['J']['hero']['Rhand'][1]+=.6
def remove_person(f,b):                                               # a character vanishes for one shot
    for x in f:
        if x['n'].split()[0]=='U': x['J'].pop('younghoon',None)
for fn,want in[(drop_frames,'incorrect frame count'),(shift_after_cut,'inconsistent positions across a cut'),(hand_off,'broken contact'),(remove_person,'missing character in a shot')]:
    k=catchers(bake(fn)); c={n:sorted(v-base[n])[:3] for n,v in k.items() if v-base[n]}; out.append(dict(step='FAULT: '+want,planted=fn.__name__,caught_by=c,passed=bool(c),ran=True)); print(('caught ' if c else 'MISSED ')+want,c,flush=True)
# stale approval: the lock used by the first shot test
sys.path.insert(0,str(R/'gate')); from lock import need_pass
img=T/'x.png'; img.write_bytes(b'one'); (T/'approved').mkdir(); (T/'approved/x.json').write_text(json.dumps(dict(sha256=hashlib.sha256(b'one').hexdigest())))
try: need_pass(img,'x',T); a=True
except SystemExit: a=False
img.write_bytes(b'two')
try: need_pass(img,'x',T); b=False
except SystemExit: b=True
out.append(dict(step='FAULT: stale approval, gate/lock.py',passed=a and b,ran=True,note='accepts the approved file, refuses it after one byte changes'))
src={n:(R/'film'/n).read_text() for n in('comp.py','chapter.py','sound.py')}
out.append(dict(step='FAULT: stale approval, film assembly',ran=True,passed=False,note='film/comp.py and film/chapter.py never read a gate verdict or a hash (need_pass used: %s). A failed or changed sheet is assembled like any other.'%any('need_pass' in s for s in src.values())))
# missing asset
if os.environ.get('MANHWA_PROJECT'):
    sys.path.insert(0,str(R/'film')); import chapter as C
    keep=C.C; C.C=T/'empty'; (T/'empty/sheets').mkdir(parents=True); miss=C.frames('3A') is None; C.C=keep
    s=dict(C.SH['3D']); old=dict(C.CREF); C.CREF['ancestor']=[T/'nope.jpg']; n,p,im=C.prompt(s,1); C.CREF.update(old)
    out.append(dict(step='FAULT: missing drawing, film/chapter.py',ran=True,passed=False,note=f'frames() returns nothing ({miss}); comp then writes a grey placeholder card and finishes with exit 0'))
    out.append(dict(step='FAULT: missing character reference, film/chapter.py',ran=True,passed=False,note=f'the reference is dropped without a word; the drawing request goes out with {len(im)} pictures and no likeness reference'))
out.append(dict(step='FAULT: missing drawing, film/comp.py',ran=False,passed=None,note='not executed (would start a render). By reading: cell() calls cv2.imread(...).astype with no check, so it would stop with an AttributeError, not a named error.'))
# frame counts of delivered files against the plan
def nframes(p):
    q=subprocess.run(['ffprobe','-v','error','-count_packets','-select_streams','v:0','-show_entries','stream=nb_read_packets','-of','csv=p=0',str(p)],capture_output=True,text=True); return int(q.stdout.strip() or 0)
sys.path.insert(0,str(G)); from shots34 import SHOTS
want=round(sum(s['t'][1]-s['t'][0] for s in SHOTS)*24); got=nframes(R/'film/film-silent.mp4'); out.append(dict(step='frame count, sample film vs shot plan',ran=True,passed=want==got,note=f'plan {want}, file {got}'))
d=R/'film/ch/draft1.mp4'
if d.exists():
    sp=__import__('importlib.util').util.spec_from_file_location('plan',R/'plan/chapter34.py'); M=__import__('importlib.util').util.module_from_spec(sp); sp.loader.exec_module(M); want=round(sum(r['sec'] for r in M.rows())*24); got=nframes(d)
    out.append(dict(step='frame count, whole-chapter rough cut vs plan',ran=True,passed=want==got,note=f'plan {want}, file {got}; nothing in the pipeline compares them'))
json.dump(out,open(sys.argv[1],'w'),indent=1); print(sum(1 for r in out if r.get('passed')),'of',len(out),'passed')
