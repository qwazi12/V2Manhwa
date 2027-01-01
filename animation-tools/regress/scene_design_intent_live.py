"""Actual registered metadata-only source-first owner intent and candidate
work-order routing, with disposable owner/reader/reviewer keys. No media,
provider execution, actual owner consent or production release.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from series import scene_asset_source as S,original_source_record as OS
from assets import scene_design_intent_worker as SI,original_authoring as OA,design_dispatch as DD
from plan import planner as PP,readings as RD
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA,studio_app,department_graph as DG
from motion import worker as W
from manifest import Manifest
import gateset as GS,policy as PL
import keys
class Tests(unittest.TestCase):
    def test_two_registered_source_first_designs_owner_gate(self):
        for n,text in enumerate((A,B)):
            with tempfile.TemporaryDirectory() as tmp:
                h=Path(tmp).resolve();d=h/'project';d.mkdir();out=d/'out';out.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','foreign-owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
                m=Manifest(out/'manifest.json',project='scene-intent-'+str(n),trust=trust)
                src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independently reviewed original source')
                reading=RD.compare(text,files,reg,review=review)['reading'];assert reading['recorded_as']=='live'
                rawsha=W.sha(text.encode());scope=S.source_scope(src,reading,rawsha);jobs=S.design_jobs(scope)
                def ref(name,b):
                    f=d/name;b=b if type(b) is bytes else W.canon(b);f.write_bytes(b);m.register('src:'+name,'data',str(f),draft=False);return dict(path=str(f),sha256=W.sha(b))
                subjects=[]
                for j in jobs:
                    x=j['subject'];k=x['kind'];actor=k=='character';subjects.append(dict(plan_subject=x['source_entity'],canonical_entity=x['canonical_entity'],kind=k,style='disposable owner source creative intent',metric={'height_m':1.7} if actor else {'width_m':2.,'height_m':2.,'depth_m':2.},palette={'head':[20,30,40]},state='coat' if actor else None,costume='disposable owner coat' if actor else None,hair=dict(status='absent',description='disposable owner bald design') if actor else None))
                model=dict(provider='fixture',model='fixture-model',version='1',adapter='fixture-adapter',tool='fixture-tool',executable_sha256='c'*64);dispatch=dict(format=DD.INTENT,model=model,canvas=[128,128],work_jobs=sorted(j['job_id'] for j in jobs if j['subject']['kind']=='character'))
                spec=dict(format=PF.FORMAT,name=m.project,source=dict(format='typed-text',ref=ref('source.txt',text.encode())),fps=[24,48,60],derive_plan=True,reader_pair=dict(first=ref('first.json',files[0]),second=ref('second.json',files[1]),register=ref('register.json',reg)),reading_review=ref('review.json',review),typed_scene_source_authority=True,typed_scene_design_choices=ref('choices.json',dict(format=SI.CHOICES,source_sha256=rawsha,subjects=subjects)),typed_scene_design_dispatch=ref('dispatch.json',dispatch))
                att=RA.create(m,'src:source.txt','src:register.json',['src:first.json','src:second.json'],'src:review.json',[people['reader-a'],people['reader-b']],people['reviewer']);spec['reader_attestations']=ref('attest.json',att)
                b=W.canon(spec);report=PF.create(b,W.sha(b),d);project=report['project'];stages={s['id']:s for s in project['stages']};self.assertTrue(report['production_blocking']);self.assertNotIn('plan',stages)
                path=d/'project.json';path.write_bytes(W.canon(project));PF.RUN.load(path,out);studio_app.verify_data_graph(project)
                self.assertEqual(DG.declaration(SI.MODE,'x',dict(output_id='x'))[2],[SI.declaration('x')]);self.assertEqual(PF.RUN.coordinator_mode(stages[SI.MODE]),SI.MODE)
                m.source(OS.ORIGIN,True,people['owner']);original=copy.deepcopy(m.d['source'])
                def stage(sid,mode,*,owner=False):
                    st=stages[sid];o=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/(sid+'-1');folder.mkdir(parents=True,exist_ok=True)
                    if sid in ('source-normalization','reading-normalization'):SN.stage(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,diagnostic=False)
                    else:PF.RUN.coordinator_call(mode,m,project,st['inputs'],[],folder,declared=o)
                    b=(folder/o['path']).read_bytes();f=out/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=st['inputs'],draft=False);c=GS.Ctx(ROOT,project,f,m=m,id=o['id']);result=GS.run_gates(m,o['id'],PL.POLICY,c)
                    if owner:self.assertEqual(result['original-intent-data'],'PASS',result);self.assertTrue(result[OA.OWNER_GATE].startswith('NOT RUN'),result)
                    else:self.assertTrue(result and all(v=='PASS' or v.startswith('NOT RUN') for v in result.values()),result)
                    return o,W.exact_json(b,'metadata'),f
                for sid,mode in [('source-normalization','normalize-source'),('reading-normalization','normalize-reading'),(S.SOURCE,S.SOURCE),(S.WORK,S.WORK)]:stage(sid,mode)
                o,a,f=stage(SI.MODE,SI.MODE,owner=True);self.assertEqual(a['format'],OA.SCENE_FORMAT);self.assertEqual(a['subjects'],subjects);self.assertFalse(OA.authorized(m,o['id']))
                def sign(by):m.record(o['id'],OA.OWNER_GATE,'PASS',[dict(rule=OA.OWNER_GATE,verdict='PASS',observed='Disposable fixture exact creative choices approval, not art.')],rule_version=OA.OWNER_RULE,by=by)
                def denied_dispatch(tag):
                    st=stages['scene-design-art-jobs'];o2=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/tag;folder.mkdir(parents=True)
                    with self.assertRaises(ValueError):PF.RUN.coordinator_call('design-art-jobs',m,project,st['inputs'],[],folder,declared=o2)
                    self.assertFalse(any(folder.rglob('*')))
                denied_dispatch('unsigned-design-dispatch')
                sign(people['foreign-owner']);self.assertFalse(OA.authorized(m,o['id']));denied_dispatch('foreign-owner-dispatch')
                sign(people['owner']);self.assertTrue(OA.authorized(m,o['id']))
                j,work,_=stage('scene-design-art-jobs','design-art-jobs');self.assertFalse(work['provider_authorized']);self.assertFalse(work['art_approved']);self.assertFalse(work['production_release']);self.assertTrue(work['jobs']);self.assertEqual(m.d['source'],original)
                # A byte mutation of already approved choices/source invalidates
                # the actual author intent and cannot silently re-use signature.
                p=m.file('src:choices.json');p.write_bytes(p.read_bytes()+b' ');self.assertFalse(OA.authorized(m,o['id']))
if __name__=='__main__':unittest.main(verbosity=2)
