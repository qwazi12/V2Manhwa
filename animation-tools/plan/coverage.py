"""STORY COVERAGE GATE: every source panel is used by a shot or left out on purpose, with the reason written down.
COV-01  a panel the narration script relies on is in a shot (or excluded with a reason)                      FAIL if not
COV-02  every other panel of the chapter is in a shot or excluded with a reason                               FAIL if not
COV-03  an exclusion has a real reason (8 characters or more) and names a panel that exists                   FAIL if not
COV-04  a shot names only panels that exist                                                                   FAIL if not
coverage(panels, script_panels, rows, excluded) -> records. rows: [{'id','panel'}], panel is 'NEW' or ids separated by commas.
python3 plan/coverage.py     (chapter 34: needs MANHWA_PROJECT; reads plan/chapter34.py and its EXCLUDED table)"""
import re
RULES='cov-1'
def rec(rule,verdict,shot,exp,obs): return dict(rule=rule,verdict=verdict,shot=shot,frames=None,expected=exp,observed=obs)
def used(rows): return {p.strip() for r in rows for p in str(r['panel']).split(',') if re.fullmatch(r'\d{3}_\d{3}',p.strip())}
def coverage(panels,script_panels,rows,excluded):
    panels=set(panels); U=used(rows); R=[]; X={k:v for k,v in excluded.items()}
    for k,v in sorted(X.items()):
        if k not in panels: R.append(rec('COV-03','FAIL',k,'an exclusion names a panel of this chapter',f'{k} is not a panel of the chapter'))
        elif len(str(v).strip())<8: R.append(rec('COV-03','FAIL',k,'an exclusion gives its reason',f'reason given: {str(v).strip()!r}'))
    ok={k for k,v in X.items() if k in panels and len(str(v).strip())>=8}
    for p in sorted(U-panels): R.append(rec('COV-04','FAIL',p,'a shot names a panel that exists',f'{p} is used by a shot but is not a panel of the chapter'))
    miss=sorted((set(script_panels)&panels)-U-ok); other=sorted(panels-set(script_panels)-U-ok)
    R.append(rec('COV-01','FAIL' if miss else 'PASS','all','every panel the narration relies on is in a shot or excluded with a reason',('not accounted for: '+', '.join(miss)) if miss else f'{len(set(script_panels)&panels)} narration panels accounted for'))
    R.append(rec('COV-02','FAIL' if other else 'PASS','all','every other panel is in a shot or excluded with a reason',('not accounted for: '+', '.join(other)) if other else f'{len(panels)} panels: {len(U&panels)} in shots, {len(ok)} excluded with a reason'))
    return R
if __name__=='__main__':
    import os,sys,json,glob,importlib.util; from pathlib import Path
    P=os.environ['MANHWA_PROJECT']; pid=lambda f:(lambda m:f'{m.group(1)}_{m.group(2)}')(re.search(r'(\d{3})\D*(\d{3})\.png$',os.path.basename(f)))
    panels={pid(f) for f in glob.glob(P+'/crops/*.png')}; script={pid(p+'.png') for b in json.load(open(P+'/script.json')) for p in b['panel_ids']}
    sp=importlib.util.spec_from_file_location('plan',Path(__file__).parent/'chapter34.py'); M=importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    R=coverage(panels,script,M.rows(),getattr(M,'EXCLUDED',{}))
    for r in R: print(r['rule'],r['verdict'],r['shot'],'|',r['observed'])
    sys.exit(1 if any(r['verdict']=='FAIL' for r in R) else 0)
