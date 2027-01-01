import sys,tempfile,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import numeric_skeleton,S,ST
from plan import planner,story
TEXTS=('A guard waits in a stone corridor. The guard slips. The guard recovers.','In a wooden hall, a clerk waits. The clerk slips. The clerk steadies himself.')
def fixture(root,k):
    p=planner.make(story.text_source(TEXTS[k]),seconds=5,delivery_rates=(24,48,60));assert not p['unresolved'];a=next(r for r in p['actions'] if r['verb']=='slip');who=a['actor'];surf=p['places'][0]['surfaces'][0]['id'];name='tall' if k==0 else 'small';r=numeric_skeleton(root,name)
    l=dict(people={who:dict(skeleton=name,at=[0,0],surface=surf,facing=0 if k==0 else 90)},surfaces={surf:dict(object='floor',friction=dict(value=.8,source='synthetic exact metric fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='floor',static=True,p=[0,0 if k==0 else .18,0],q=[1,0,0,0])],requests={})
    t=p['timing']['actions'][a['id']];lo,hi=[x*10 for x in t['f']];start=t['effect']*10;end=t['phases']['contact'][1]*10
    l['requests'][a['id']]=dict(part='R' if k==0 else 'L',motion_phases=dict(unweight=[lo,start],slide=[start,end],lost=[end,hi]),params=dict(distance=.03 if k==0 else .02,direction=0 if k==0 else 90))
    st=ST.from_plan(p,l);assert not ST.problems(st),ST.problems(st)
    return p,st,{name:r}
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        for k in (0,1):
            h=Path(t).resolve()/str(k);h.mkdir();p,st,r=fixture(h,k);m,why=S.solve(st,r);print('solve',k,why if m is None else [(x['id'],x['a'],x['i'],x['load']) for x in m['contacts'] if x['mode']=='slide'],flush=True)
