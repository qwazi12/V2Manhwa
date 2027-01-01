"""STORY COVERAGE GATE: every source panel is used by a shot or left out on purpose, with the reason written down.
COV-01  a panel the narration script relies on is in a shot (or excluded with a reason)                      FAIL if not
COV-02  every other panel of the chapter is in a shot or excluded with a reason                               FAIL if not
COV-03  an exclusion has a real reason (8 characters or more) and names a panel that exists                   FAIL if not
COV-04  a shot names only panels that exist                                                                   FAIL if not
COV-05  a panel carried by a shot it is not drawn from says which shot, as what, the line or action, and why  FAIL if not
COV-06  a carried panel keeps its place: its shot is not before the panel before it nor after the one after   FAIL if not
COV-07  a shot has room for the words it carries (its own quoted line plus carried lines, 3 words a second)   NEEDS REVIEW if not
A panel is accounted for in exactly one of three ways: a shot is staged from it (rows), a shot carries its line or action (carried),
or it holds no story (excluded). Leaving a story panel out to make the gate pass is not one of them.
coverage(panels, script_panels, rows, excluded, carried) -> records. rows: [{'id','panel','sec','what'}], panel is 'NEW' or ids separated by commas.
carried: {panel: dict(shot='2S', as_='dialogue|thought|caption|reaction|action|sound|context', line='the words or the action', why='the reason')}
python3 plan/coverage.py     (chapter 34: needs MANHWA_PROJECT; reads plan/chapter34.py and its EXCLUDED table)"""
import re
RULES='cov-2'; KINDS=('dialogue','thought','caption','reaction','action','sound','context'); WPS=3.0
def words(t): return len(re.findall(r"[A-Za-z0-9']+",t))
def rec(rule,verdict,shot,exp,obs): return dict(rule=rule,verdict=verdict,shot=shot,frames=None,expected=exp,observed=obs)
def used(rows): return {p.strip() for r in rows for p in str(r['panel']).split(',') if re.fullmatch(r'\d{3}_\d{3}',p.strip())}
def coverage(panels,script_panels,rows,excluded,carried=None):
    panels=set(panels); U=used(rows); R=[]; X={k:v for k,v in excluded.items()}; C=dict(carried or {}); ids=[r['id'] for r in rows]; good={}
    for k,c in sorted(C.items()):
        why=[] if isinstance(c,dict) else ['not a record']; c=c if isinstance(c,dict) else {}
        if k not in panels: why.append('not a panel of the chapter')
        if k in U: why.append('already staged by a shot')
        if k in X: why.append('also listed as excluded')
        if c.get('shot') not in ids: why.append(f"shot {c.get('shot')!r} is not in the plan")
        if c.get('as_') not in KINDS: why.append(f"carried as {c.get('as_')!r}, not one of {', '.join(KINDS)}")
        if len(str(c.get('line','')).strip())<3: why.append('no line or action given')
        if len(str(c.get('why','')).strip())<12: why.append('no reason given')
        if why: R.append(rec('COV-05','FAIL',k,'a carried panel names its shot, what it is carried as, the line or action, and the reason','; '.join(why)))
        else: good[k]=c
    first={}
    for n,r in enumerate(rows):
        for p in used([r]): first.setdefault(p,n)
    place=dict(first); place.update({k:ids.index(c['shot']) for k,c in good.items()}); order=sorted(place)
    for k in sorted(good):
        q=order.index(k); before=[place[p] for p in order[:q] if p in first]; after=[place[p] for p in order[q+1:] if p in first]
        if (before and place[k]<before[-1]) or (after and place[k]>after[0]): R.append(rec('COV-06','FAIL',k,'a carried panel keeps its place in the story',f"{k} is carried by {good[k]['shot']}, which is out of order with the panels beside it"))
    load={}
    for k,c in good.items():
        if c['as_'] in('dialogue','thought','caption'): load.setdefault(c['shot'],[]).append(k)
    for sid,ks in sorted(load.items()):
        r=rows[ids.index(sid)]; own=sum(words(x) for x in re.findall(r'"([^"]*)"',str(r.get('what','')))); w=own+sum(words(good[k]['line']) for k in ks); need=w/WPS
        if 'sec' in r and need>float(r['sec'])+1e-6: R.append(rec('COV-07','NEEDS REVIEW',sid,f'room for the words at {WPS:g} words a second',f"{sid} is {float(r['sec']):.2f} s and carries {w} words ({own} of its own, the rest from {', '.join(ks)}): about {need:.1f} s. Lengthen the shot or split the line when the dialogue is timed."))
    for k,v in sorted(X.items()):
        if k not in panels: R.append(rec('COV-03','FAIL',k,'an exclusion names a panel of this chapter',f'{k} is not a panel of the chapter'))
        elif len(str(v).strip())<8: R.append(rec('COV-03','FAIL',k,'an exclusion gives its reason',f'reason given: {str(v).strip()!r}'))
    ok={k for k,v in X.items() if k in panels and len(str(v).strip())>=8}|set(good)
    for p in sorted(U-panels): R.append(rec('COV-04','FAIL',p,'a shot names a panel that exists',f'{p} is used by a shot but is not a panel of the chapter'))
    miss=sorted((set(script_panels)&panels)-U-ok); other=sorted(panels-set(script_panels)-U-ok)
    R.append(rec('COV-01','FAIL' if miss else 'PASS','all','every panel the narration relies on is in a shot or excluded with a reason',('not accounted for: '+', '.join(miss)) if miss else f'{len(set(script_panels)&panels)} narration panels accounted for'))
    R.append(rec('COV-02','FAIL' if other else 'PASS','all','every other panel is in a shot or excluded with a reason',('not accounted for: '+', '.join(other)) if other else f'{len(panels)} panels: {len(U&panels)} staged by shots, {len(good)} carried by a shot, {len(ok)-len(good)} excluded with a reason'))
    return R
if __name__=='__main__':
    import os,sys,json,glob,importlib.util; from pathlib import Path
    P=os.environ['MANHWA_PROJECT']; pid=lambda f:(lambda m:f'{m.group(1)}_{m.group(2)}')(re.search(r'(\d{3})\D*(\d{3})\.png$',os.path.basename(f)))
    panels={pid(f) for f in glob.glob(P+'/crops/*.png')}; script={pid(p+'.png') for b in json.load(open(P+'/script.json')) for p in b['panel_ids']}
    sp=importlib.util.spec_from_file_location('plan',Path(__file__).parent/'chapter34.py'); M=importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    R=coverage(panels,script,M.rows(),getattr(M,'EXCLUDED',{}),getattr(M,'CARRIED',{}))
    for r in R: print(r['rule'],r['verdict'],r['shot'],'|',r['observed'])
    sys.exit(1 if any(r['verdict']=='FAIL' for r in R) else 0)
