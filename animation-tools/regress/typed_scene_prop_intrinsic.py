"""Exact source documentary intrinsic prop authority tests; disposable data/keys only."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from series import scene_asset_source as S,original_source_record as OS
from plan import planner as PP,readings as RD
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA,studio_app,department_graph as DG
from world import scene_prop_intrinsic as I
from motion import worker as W
from manifest import Manifest
import gateset as GS,policy as PL
import keys
class Tests(unittest.TestCase):
    def test_two_actual_documentary_source_bindings(self):
        for n,text in enumerate((A,B)):
            with tempfile.TemporaryDirectory() as tmp:
                h=Path(tmp).resolve();d=h/'project';d.mkdir();out=d/'out';out.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
                m=Manifest(out/'manifest.json',project='scene-prop-intrinsic-'+str(n),trust=trust)
                src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independently reviewed original story source')
                def ref(name,b):
                    f=d/name;b=b if type(b) is bytes else W.canon(b);f.write_bytes(b);m.register('src:'+name,'data',str(f),draft=False);return dict(path=str(f),sha256=W.sha(b))
                spec=dict(format=PF.FORMAT,name=m.project,source=dict(format='typed-text',ref=ref('source.txt',text.encode())),fps=[24,48,60],derive_plan=True,reader_pair=dict(first=ref('first.json',files[0]),second=ref('second.json',files[1]),register=ref('register.json',reg)),reading_review=ref('review.json',review),typed_scene_source_authority=True)
                att=RA.create(m,'src:source.txt','src:register.json',['src:first.json','src:second.json'],'src:review.json',[people['reader-a'],people['reader-b']],people['reviewer']);spec['reader_attestations']=ref('attest.json',att)
                # Synthetic fixture documentary observations only; no real
                # measurement, source permission, art or calibration claim.
                pure=S.source_scope(src,R,W.sha(text.encode()));props={};sources=[];ids=[]
                def root(i,doc):
                    r=ref(i+'.json',doc);sources.append(dict(id=i,department='intake',kind='data',files=[r['path']],assets={r['path']:{'sha256':r['sha256'],'is':'disposable synthetic calibration source'}}));ids.append('src:'+i+'.json');return r['sha256']
                for ix,e in enumerate(pure['entities']):
                    if e['kind']!='prop':continue
                    who=e['source_entity'];common=dict(source_sha256=W.sha(text.encode()),source_entity=who,canonical_entity=e['canonical_entity'],source_anchor=e['source_identity'],basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='disposable numerical fixture only')
                    shape=dict(kind='box',size=[.4+ix*.01,.6,.4]);mass=dict(value=3.+ix*.1,source='disposable independent numeric fixture')
                    mat=dict(id='glass',source='disposable independent material fixture')
                    hmat=root('material-'+who,dict(format=I.MATERIAL,**common,measurements=mat))
                    props[who]=dict(shape=shape,mass=mass,source='disposable fixture exact metric input',material=dict(mat,sha256=hmat))
                    root('geometry-'+who,dict(format=I.GEOMETRY,**common,measurements={k:props[who][k] for k in ('shape','mass','source')}))
                root('intrinsic-roster',dict(format='metric-prop-geometry-1',props=props))
                raw=W.canon(spec);report=PF.create(raw,W.sha(raw),d);project=report['project'];project['stages']+=sources
                r1=dict(id=I.REVIEW,mode=I.REVIEW,needs=[S.WORK,*[q['id'] for q in sources]],inputs=[S.WORK,*ids],params={'output_id':I.REVIEW})
                r2=dict(id=I.BIND,mode=I.BIND,needs=[I.REVIEW],inputs=[I.REVIEW],params={'output_id':I.BIND})
                project=DG.extend(project,[r1,r2],d)['project'];stages={s['id']:s for s in project['stages']}
                path=d/'project.json';path.write_bytes(W.canon(project));PF.RUN.load(path,out);studio_app.verify_data_graph(project)
                m.source(OS.ORIGIN,True,people['owner']);grant=copy.deepcopy(m.d['source'])
                def stage(sid,mode):
                    st=stages[sid];o=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/(sid+'-1');folder.mkdir(parents=True,exist_ok=True)
                    if sid in ('source-normalization','reading-normalization'):SN.stage(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,diagnostic=False)
                    else:PF.RUN.coordinator_call(mode,m,project,st['inputs'],[],folder,declared=o)
                    b=(folder/o['path']).read_bytes();f=out/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=st['inputs'],draft=False);c=GS.Ctx(ROOT,project,f,m=m,id=o['id'])
                    return c,GS.run_gates(m,o['id'],PL.POLICY,c)
                for sid,mode in [('source-normalization','normalize-source'),('reading-normalization','normalize-reading'),(S.SOURCE,S.SOURCE),(S.WORK,S.WORK)]:
                    _,q=stage(sid,mode);self.assertTrue(q and all(v=='PASS' for v in q.values()),q)
                c,q=stage(I.REVIEW,I.REVIEW);self.assertEqual(q['intrinsic-source-data'],'PASS')
                doc=W.exact_json(c.file.read_bytes(),'prop intrinsic review')
                self.assertEqual({x['entity'] for x in doc['fields']},set(props));self.assertFalse(doc['metric_approved']);self.assertFalse(doc['physical_support_verified'])
                # No approved binding before two separate actual current
                # fixture signer decisions. A generic reviewer PASS is not enough.
                with self.assertRaises(ValueError):stage(I.BIND,I.BIND)
                m.record(I.REVIEW,I.OWNER,'PASS',I.decision(I.OWNER,doc),rule_version=I.OWNER_RULE,by=people['owner'])
                m.record(I.REVIEW,I.REVIEWER,'PASS',I.decision(I.REVIEWER,doc),rule_version=I.REVIEWER_RULE,by=people['owner'])
                with self.assertRaises(ValueError):stage(I.BIND,I.BIND)
                m.record(I.REVIEW,I.REVIEWER,'PASS',[dict(rule='generic',verdict='PASS',observed='generic approval without exact scope')],rule_version=I.REVIEWER_RULE,by=people['reviewer'])
                with self.assertRaises(ValueError):stage(I.BIND,I.BIND)
                m.record(I.REVIEW,I.REVIEWER,'PASS',I.decision(I.REVIEWER,doc),rule_version=I.REVIEWER_RULE,by=people['reviewer'])
                c,q=stage(I.BIND,I.BIND);self.assertEqual(q['intrinsic-source-binding'],'PASS',q)
                b=W.exact_json(c.file.read_bytes(),'approved intrinsic documentary binding');self.assertTrue(b['documentary_metric_approved']);self.assertFalse(b['art_approved']);self.assertFalse(b['physical_support_verified']);self.assertFalse(b['production_release']);self.assertEqual(m.d['source'],grant)
                # Independent numerical/source-document replay itself rejects
                # false shape, material hash, canonical identity or omitted
                # calibration, even before any stale-byte check is consulted.
                w=W.exact_json(m.file(S.WORK).read_bytes(),'current design work')
                geom=W.exact_json(m.file('src:intrinsic-roster.json').read_bytes(),'intrinsic roster')
                docs={i:(W.exact_json(m.file(i).read_bytes(),'calibration fixture'),m.d['artifacts'][i]['sha256']) for i in ids if i!='src:intrinsic-roster.json'}
                self.assertEqual(I.scope(w,geom,docs),doc['fields'])
                g=next(i for i,(q,h) in docs.items() if q['format']==I.GEOMETRY);mt=next(i for i,(q,h) in docs.items() if q['format']==I.MATERIAL)
                bad=copy.deepcopy(docs);bad[g][0]['measurements']['shape']['size'][0]*=2
                with self.assertRaisesRegex(ValueError,'shape/mass/source measurements contradict'):I.scope(w,geom,bad)
                bad=copy.deepcopy(docs);bad[g][0]['canonical_entity']='foreign'
                with self.assertRaisesRegex(ValueError,'foreign current original'):I.scope(w,geom,bad)
                bad=copy.deepcopy(geom);who=docs[mt][0]['source_entity'];bad['props'][who]['material']['sha256']='1'*64
                with self.assertRaisesRegex(ValueError,'material bytes/identity differ'):I.scope(w,bad,docs)
                bad=copy.deepcopy(docs);bad.pop(mt)
                with self.assertRaisesRegex(ValueError,'exact separate geometry/mass'):I.scope(w,geom,bad)
                # Wrong shape/identity bytes or stale documentary source
                # cannot retain the signed binding.
                who=next(iter(props));p=m.file('src:geometry-'+who+'.json');bad=W.exact_json(p.read_bytes(),'geometry');bad['measurements']['shape']['size'][0]*=2;p.write_bytes(W.canon(bad))
                self.assertEqual(I.gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
