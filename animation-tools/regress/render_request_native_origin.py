"""Independent native render-request source role boundary, data-only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import request_production as R
from assets import scene_ordinary_actor_binding as AB,chapter_scene_ordinary_actor_binding as CAB
from motion import scene_ordinary_motion as SOM,approved_native as AN
from regress.chapter_global_source_scope import numeric,G
from regress.scene_global_visual_admission import docpin,pin
from motion import worker as W

def recrow(i,k,parents=()):return (None,dict(pin(i,k),draft=False,parents=[{'id':j} for j in parents]))
def decl(mid,worker,mode):return dict(id='stage-'+mid,run=['{py}',worker,mode],makes=[dict(id=mid,kind='motion',path=mid+'.json')])
class Test(unittest.TestCase):
    def test_current_selected_source_native_guards_not_project_presence(self):
        for k in (AB.KIND,CAB.KIND):
            rec={'motion':recrow('motion','motion',['binding']),'binding':recrow('binding',k)}
            required=['background-observation',R.PC.RETURN_KIND,'approved-native-state-join','native-obligation-intent','source-performance-requirements','source-reaction-scope']
            if k==CAB.KIND:required+=['approved-chapter-global-source-scope']
            rec.update({z:recrow(z,z) for z in required})
            c=NS(project={'stages':[decl('motion',SOM.WORKER,SOM.MOTION)]});r={'movement':'motion'}
            self.assertEqual(R.native_required_guards(c,rec,r,required),(True,k==CAB.KIND))
            for z in required:self.assertRaises(ValueError,R.native_required_guards,c,rec,r,[q for q in required if q!=z])
            bad=copy.deepcopy(c);bad.project['stages'][0]['run']=['{py}','arbitrary.py','motion'];self.assertRaises(ValueError,R.native_required_guards,bad,rec,r,required)
            rec['binding']=recrow('binding','data');self.assertRaises(ValueError,R.native_required_guards,c,rec,r,required)
        c=NS(project={'stages':[decl('foreign',AN.WORKER,AN.MOTION),decl('legacy','legacy.py','motion')]})
        rec={'legacy':recrow('legacy','motion')};self.assertEqual(R.native_required_guards(c,rec,{'movement':'legacy'},[]),(False,False))
        c.project['stages'][1]=decl('legacy',AN.WORKER,AN.MOTION);self.assertRaises(ValueError,R.native_required_guards,c,rec,{'movement':'legacy'},[])
    def test_exact_canonical_chapter_source_cohort_and_local_panels(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);v=G.scope(*args);v['current_source_scope_verified']=v['source_panel_coverage_verified']=True # inert witness-shape fixture only, no signatures/gate authority
                s=v['scenes'][-1];p=s['plan'];rp=s['runtime'];cohort=[v[k] for k in ('source','normalized','reading','chapter_record','source_work')]
                rec={q['id']:(None,dict(q,draft=False,parents=[])) for q in cohort+[p,rp]};rec[p['id']][1]['parents']=[{'id':rp['id']}]
                rec['motion']=recrow('motion','motion',[p['id'],'binding']);rec['binding']=recrow('binding',CAB.KIND);rec['cg']=recrow('cg',G.KIND)
                up={q['id'] for q in cohort+[p,rp]};m=NS(d={'source':{'event':v['source_event']}},source_ok=lambda:True,_upstream=lambda j:up)
                b=dict(format=CAB.RULES,origin=v['origin'],source_event=v['source_event'],scene=s['scene'],source_panels=s['source_panels'],plan=p,runtime_plan=rp,chapter_record=v['chapter_record'])
                self.assertEqual(R.chapter_scope_identity(m,rec,{'movement':'motion'},'cg',v,b),s)
                for f in ('panel','source','local-plan','runtime','coverage','guard-only','wrong-origin','wrong-binding'):
                    q,bb=copy.deepcopy((v,b));mm=m
                    if f=='panel':bb['source_panels']=['foreign']
                    elif f=='source':q['source']['id']='foreign'
                    elif f=='local-plan':q['scenes'][-1]['plan']['id']='other'
                    elif f=='runtime':bb['runtime_plan']['id']='other'
                    elif f=='coverage':q['source_panel_coverage_verified']=False
                    elif f=='guard-only':mm=NS(d=m.d,source_ok=m.source_ok,_upstream=lambda j:up-{p['id']})
                    elif f=='wrong-origin':bb['origin']='other'
                    elif f=='wrong-binding':bb['chapter_record']['id']='other'
                    with self.subTest(f=f):self.assertRaises((ValueError,KeyError),R.chapter_scope_identity,mm,rec,{'movement':'motion'},'cg',q,bb)
if __name__=='__main__':unittest.main(verbosity=2)
