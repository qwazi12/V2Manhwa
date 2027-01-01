import sys,tempfile,os,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from plan import story_scene_native_candidate as N,story_scene_asset_binding as AB
from regress.typed_story_scene_assembly import A,B,pair
from studio import production_desk as D
from manifest import Manifest
from motion import worker as W
def build(base,k,module=N):
    out=base/'out';out.mkdir();text=(A,B)[k];S,R,*_=pair(text)
    files=[]
    for i,b in enumerate([text.encode(),W.canon({'format':'foreign-job'}),W.canon({'format':'foreign-global-root'}),W.canon({'format':'foreign-rig'}),W.canon({'format':'foreign-input'})][:5 if module==N else 3]):
        p=base/('source.txt' if i==0 else 'fake-'+str(i)+'.json');p.write_bytes(b);files.append(p)
    srcs=[dict(id='source' if i==0 else 'fake-'+str(i),department='intake',kind='data',files=[str(p)],assets={str(p):{'sha256':W.sha(p.read_bytes()),'is':'disposable source metadata'}}) for i,p in enumerate(files)]
    st=dict(id='scene-work',department='motion' if module==N else 'planning',run=['{py}',module.WORKER,module.MODE],needs=[x['id'] for x in srcs],inputs=['src:'+p.name for p in files],guard_inputs=[],makes=[module.declaration('scene-out')],diagnostic=True,timeout=10)
    P=dict(name='invalid-scene-desk-'+str(k),fps=[24,48,60],source={'origin':'fixture only'},stages=[*srcs,st])
    pf=base/'project.json';pf.write_bytes(W.canon(P));ps=W.sha(pf.read_bytes())
    scope=dict(format=D.PC.FORMAT,project=P['name'],project_sha256=ps,source_mode='typed-text',source_sha256=W.sha(files[0].read_bytes()),audio_mode='wordless',cast=[e['id'] for e in R['entities'] if e['kind']=='character'],rates=[24,48,60],bindings={'source':['source']},auxiliary=['scene-work'])
    sf=base/'scope.json';sf.write_bytes(W.canon(scope));ss=W.sha(sf.read_bytes());dep=st['department']
    conf=dict(format=D.FORMAT,project_sha256=ps,scope_sha256=ss,budget=dict(cap_micro=0,wall_ns=100*10**9),departments={dep:1},quotas={'workers':1,'cpu':1},workers={'one':dict(departments=[dep],capabilities=['python-data'],slots=1,no_paid=True)},jobs={'scene-work':dict(department=dep,capabilities=['python-data'],resources={'cpu':1},quote_micro=0,credits_units=0,estimated_wall_ns=10**9,priority=10,work_mode='CODE_ONLY')})
    cf=base/'config.json';cf.write_bytes(W.canon(conf));cs=W.sha(cf.read_bytes())
    return pf,out,sf,ss,cf,cs
class Tests(unittest.TestCase):
    def test_false_ready_raw_scene_work_refused_before_claim(self):
        for k in (0,1):
            for module in (N,AB):
                with tempfile.TemporaryDirectory() as td:
                    pf,out,sf,ss,cf,cs=build(Path(td),k,module)
                    with self.assertRaisesRegex(D.RUN.Invalid,'typed scene graph: exact selected'):
                        D.Desk(pf,out,sf,ss,cf,cs,clock=lambda:1700000000000000000)
                    self.assertFalse((out/'manager.json').exists())
                    self.assertFalse((out/'manifest.json').exists())
if __name__=='__main__':unittest.main(verbosity=2)
