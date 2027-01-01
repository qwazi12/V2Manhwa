"""Pure data-only actual source/held semantic raster check. No media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from finish import semantic_raster_binding as B,xsheet as XS,production_cels as PC,cel_visual_review as CVR,cel_picture_observation as CO,performance_exposure as PE
from render import native_raster_worker as NW
from f_xsheet_semantic import fixture,H
from cel_visual_review import job as base_job,art,meas
from types import SimpleNamespace

STORIES=('In a park, Ada and Ben wait. They exchange a relieved look.','In a hall, Cora and Dean wait. Cora smiles. Dean looks at Cora.')
def setup(text,role='head'):
    p,M,S=fixture(text);X=XS.build(M,S,motion_sha=H,source_plan=p);E=B.Exposure(X)
    # Actual source change on a common export tick, not hand-authored time.
    b=next(b for b in X['source_semantics']['boundaries'] if b['state']['head']['expression_role']!='neutral')
    a,s,drawn=b['actor'],b['shot'],b['i'];i=drawn;d=next(x for x in X['drawings'][a] if x['i']==drawn and x['shot']==s)
    exact=d['id'];st=E.state(a,s,i,role)
    artref={'id':'approved-art','sha256':H}
    if role=='head':
        owed={st['expression_role'],'eyes-'+st['eyes'],'head-turn','head-tilt'}
        for t in st['transitions']:
            if t['field']=='expression':owed.update((PE.expression_role(t['from_value']),PE.expression_role(t['to_value'])))
            if t['field']=='eyes':owed.update(('eyes-'+t['from_value'],'eyes-'+t['to_value']))
        view={'role':'front','reference':artref}
    else:owed={':'.join((role[0],f,st['pose'])) for f in ('palm','back')};view=None
    perf=dict(authority='SOURCE_BOUND_PAINT_REQUIREMENTS_ONLY',source_plan_seal=p['plan_sha256'],source_plan={'sha256':H},plan_actor=a,asset_actor='canonical-'+a,canonical_entity='source:'+a,actor_binding={'asset_actor':'canonical-'+a,'canonical_entity':'source:'+a},role=role,source_grid_i=i,body_drawn_i=drawn,source_state=st,source_refs={r:artref for r in owed},directional_view=view,mouth_policy=E.sem['mouth_policy'],actual_visual_approval=False)
    j=base_job(role,'C' if role=='head' else role[0],i=i);j.update(actor=a,shot=s,i=i,drawn_i=drawn,drawing=exact,layer=a+'.'+role,source_performance=perf)
    entries={};uses=[]
    layer=dict(kind='part',id=j['layer'],actor=a,side=j['side'],part=role)
    expected=j['expected']|{'drawn_i':drawn};j['expected']=expected
    for rate in ('24','48','60'):
        f=next(f for f in X['rates'][rate]['frames'] if f['i']==i)
        e=dict(rate=rate,n=f['n'],i=i,shot=s,s=f)
        entries[rate,f['n'],layer['id']]=dict(entry=e,layer=layer,part=expected)
        uses.append(dict(rate=rate,frame=f['n'],i=i,shot=s))
    j['uses']=uses;j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')})
    return X,j,entries,{'size':j['canvas']},{'xsheet':X,'camera':{'samples':{s:[{'i':i,'matrix':j['camera']}]}}}
class Tests(unittest.TestCase):
    def test_two_sources_actual_raster_use(self):
        for text in STORIES:
            for role in ('head','Lhand'):
                X,j,e,q,F=setup(text,role);self.assertEqual(B.Exposure(X).bind(j),j['source_performance'])
                self.assertEqual(len(NW.part_uses(q,F,e,j)),3)
    def test_mutated_resealed_job_stale_semantic_refused(self):
        X,j,e,q,F=setup(STORIES[0])
        for field,value in [('source_state',dict(j['source_performance']['source_state'],eyes='closed')),('source_plan_seal','f'*64),('source_refs',{}),('source_grid_i',j['i']-10),('role','Rhand')]:
            b=copy.deepcopy(j);b['source_performance'][field]=value;b['id']=PC.digest({k:v for k,v in b.items() if k not in ('id','uses')})
            with self.assertRaises(ValueError,msg=field):NW.part_uses(q,F,e,b)
        b=copy.deepcopy(j);b['disposition']='TRANSPARENT_ONLY';b.pop('source_performance')
        with self.assertRaisesRegex(ValueError,'disposition contradicts'):B.Exposure(X).bind(b)
        b=copy.deepcopy(j);b.pop('source_performance')
        with self.assertRaisesRegex(ValueError,'lacks current'):NW.part_uses(q,F,e,b)
        with self.assertRaisesRegex(ValueError,'unbound legacy'):B.Exposure({}).bind(j)
        X,j,e,q,F=setup(STORIES[1],'Lhand');b=copy.deepcopy(j);b['source_performance']['source_state']['pose']='grip'
        with self.assertRaisesRegex(ValueError,'state differs'):NW.part_uses(q,F,e,b)
    def test_exact_workorder_pack_and_request(self):
        X,*_=setup(STORIES[0]);e=B.Exposure(X)
        pin=lambda k,i:dict(id=i,kind=k,version=1,fingerprint=H,sha256=H)
        q=dict(inputs={k:pin(k,k) for k in ('movement','camera','xsheet','layerplan')})
        q['inputs']['designs']=[pin('asset-pack','actor-asset')]
        def norm(v):return {('fp' if k=='fingerprint' else k):x for k,x in v.items()}
        d=dict(inputs={r:norm(q['inputs'][k]) for r,k in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]},packs={'actor':norm(q['inputs']['designs'][0])})
        e.workorder(q,d)
        b=copy.deepcopy(d);b['packs']['actor']['id']='same-bytes-foreign-pack'
        with self.assertRaisesRegex(ValueError,'foreign approved asset pack'):e.workorder(q,b)
        b=copy.deepcopy(d);b['inputs']['xsheet']['id']='same-bytes-foreign-exposure'
        with self.assertRaisesRegex(ValueError,'foreign current render request'):e.workorder(q,b)
    def test_reviewer_exact_semantic_roster(self):
        _,j,*_=setup(STORIES[0]);scope=CVR.unit_scope(j,art(j),meas())
        self.assertIn('source-expression-and-eyes',[r['check'] for r in scope])
        self.assertIn('source-look-direction-and-transition',[r['check'] for r in scope])
        self.assertEqual(scope[-1]['exact']['source_performance'],j['source_performance'])
        b=copy.deepcopy(j);b['source_performance']['source_state']['eyes']='closed'
        other=CVR.unit_scope(b,art(b),meas())
        # Even retaining a job ID in a forged object cannot preserve review hashes.
        self.assertTrue(set(x['scope_sha256'] for x in scope).isdisjoint(x['scope_sha256'] for x in other))
        rows=lambda sc:[dict(verdict='NEEDS REVIEW',evidence={'kind':'proxy'},unit_id=r['unit'],visual_scope_sha256=r['scope_sha256']) for r in sc]
        obs=[dict(unit=r['unit'],scope_sha256=r['scope_sha256'],verdict='PASS',observed='data fixture only') for r in scope]
        self.assertEqual(len(CO.evidence(rows(scope),obs)),len(scope))
        with self.assertRaisesRegex(ValueError,'wrong exact'):CO.evidence(rows(other),obs)
        _,j,*_=setup(STORIES[1],'Lhand')
        self.assertIn('source-side-specific-hand-pose',[r['check'] for r in CVR.unit_scope(j,art(j),meas())])
if __name__=='__main__':unittest.main()
