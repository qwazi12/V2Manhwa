"""Two unrelated authorized two-chapter source-reference metadata fixtures.

Uses existing local header-only source fixture (no pixels generated/decoded),
actual chapter source recipes, signed original catalog permissions and live
replays, independent disposable prior/current source metadata signatures.
No historical art bytes, provider, renderer or release.
"""
import copy,json,os,sys,tempfile,unittest,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f_chapter_project_entry as BASE
from series import catalog as C,chapter_source_record as CSR,registry as REG,research_record as SR,research_continuity as SH,intake,reader_bridge as RB
from assets import environment_reuse_catalog as E
from motion import worker as W
from finish import production_cels as PC
from gateset import Ctx
from manifest import Manifest
import signer as SG,keys
T='2026-12-31T00:00:00Z'

class Tests(unittest.TestCase):
    def setup_series(self,series,who,place,prop,chapters=2):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();self.d=h/'project';self.d.mkdir()
        trust,key=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer','reviewer2':'reviewer'});owner=key['owner']
        actor=series+':'+who.lower();loc=series+':'+place.lower();obj=series+':'+prop.lower()
        specs={loc:dict(entity_kind='location',name=place,state='intact',material='stone',scale_m=[7.,3.,5.],location=loc),
               obj:dict(entity_kind='prop',name=prop,state='resting',material='wood',scale_m=[.4,.8,.6],location=loc)}
        manifests=[]
        def save(path,v):
            b=v if isinstance(v,bytes) else RB.canon(v);path.write_bytes(b);return dict(path=str(path),sha256=RB.sha(b))
        for n in range(1,chapters+1):
            m=BASE.Tests.make_manifest(self,series,n,who);d=self.d/(series+'-'+str(n))
            for k in (1,2):
                p=d/'records'/f'001_{k:03}.json';r=json.loads(p.read_bytes());r['setting']=place;r['elements']=[dict(kind='prop',name=prop)]
                # Explicit fictional source description, not a visual claim.
                claim=f"{place}: state intact, stone, scale [7,3,5] m. {prop}: resting, wood, scale [0.4,0.8,0.6] m, in {place}."
                r['text']=[dict(text=claim)];r['summary']=f'{who} waits in {place} beside {prop}.';save(p,r)
            p=d/'descriptions.json';ds=json.loads(p.read_bytes())
            for row in ds:row['ocr_text']=claim;row['lines']=[dict(text=claim)];row['visual_description']=f'{who} waits in {place} beside {prop}.'
            save(p,ds);p=d/'script.json';script=json.loads(p.read_bytes())
            for row in script:row['text']=f'{who} waits in {place} beside {prop}.'
            save(p,script);manifests.append(intake.manifest(d,records=d/'records'))
        m1=manifests[0];cat=C.new(series);doc=(series+' fixture local original source grant').encode();C.permit(cat,'grant','owner',T,RB.sha(doc))
        secret=b'exact fixture private opaque source locator';locmap={};
        for M in manifests:locmap.update(C.from_manifest(cat,M,'test-supplier',T,'grant',secret))
        metadata={}
        for i,(entity,z) in enumerate(specs.items()):
            for field in ['state','material','scale_m']+(['location'] if z['entity_kind']=='prop' else []):
                C.add_fact(cat,f'f{i}-{field}',entity,field,z[field],[C.span(cat,1,m1['panels'][0]['id'])])
            name='asset-'+str(i);a=dict(format=E.FORMAT,series_id=series,edition=m1.get('edition'),variant=m1.get('variant'),chapter=1,entity=entity,entity_kind=z['entity_kind'],asset_id=name,version=1,state=z['state'],material=z['material'],scale_m=z['scale_m'],location=z['location'])
            p=self.d/(name+'.json');ref=save(p,a);token=C.locator(ref['path'],secret);locmap[token]=ref['path'];C.add_asset(cat,name,entity,ref['sha256'],[C.span(cat,1,m1['panels'][0]['id'])],token,state=z['state'],kind=E.KINDS[z['entity_kind']]);metadata[entity]=ref
        own=C.permission_facts(cat,cat['permissions'][0]);own.update(signer=owner.principal,key_id=owner.id,event=uuid.uuid4().hex,time=T);own=dict(own,sig=owner.sign(SG.canon(own)))
        common=dict(catalog=save(self.d/'catalog.json',cat),locator_map=save(self.d/'locators.json',locmap),permission_records={'grant':dict(document=save(self.d/'permission.txt',doc),signature=save(self.d/'signature.json',own))},at=T)
        reg=REG.Registry(self.d/'registry',series);prior_refs=[];sources=[]
        for n,M in enumerate(manifests,1):
            reg.register_chapter(M);ev=[dict(chapter=n,panel=p['id'],kind=k,sha256=p[k]['sha256']) for p in M['panels'] for k in ('crop','record')]
            G,_=reg.put(dict(id=actor,kind='character',name=who,status='source-confirmed',level=1,evidence=ev),mode='set');self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
            for i,(entity,z) in enumerate(specs.items()):
                G,_=reg.put(dict(id=entity,kind=z['entity_kind'],name=z['name'],status='source-confirmed',state=z['state'],evidence=ev,descriptor={k:z[k] for k in ('material','scale_m','state','location')}),mode='set');self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
                if n==1:
                    ref=metadata[entity];G,_=reg.add_asset(entity,dict(asset_id='asset-'+str(i),kind=E.KINDS[z['entity_kind']],state=z['state'],files=[dict(role='reference-metadata',path=ref['path'],sha256=ref['sha256'])]));self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
                    # Registry label alone is NOT independently signed source
                    # approval; actual prior record signed separately below.
                    G,_=reg.approve(entity,'asset-'+str(i),'fixture registry only','metadata reference only',state=z['state']);self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
            reg.save();r=copy.deepcopy(reg.d);mf=save(self.d/f'manifest-{n}.json',M);scope=dict(format='chapter-reading-scope-1',version=1,series_id=series,chapter=n,variant=M.get('variant'),edition=M.get('edition'),ordered_panels=[z['id'] for z in M['panels']],manifest_sha256=M['manifest_sha256'],registry_sha256=r['registry_sha256'],registry_as_of_chapter=n,prior_manifests=copy.deepcopy(prior_refs),cast_bindings=[dict(panel=z['id'],figure=0,entity=actor) for z in M['panels']]);prior_refs.append(dict(chapter=n,**mf))
            source=dict(**common,manifest=mf,registry=save(self.d/f'registry-{n}.json',r),scope=save(self.d/f'scope-{n}.json',scope))
            package,status,refs=CSR.collect(source,self.d,trust=trust,checked_at=T);self.assertEqual(status['status'],'AUTHORIZED_LOCAL_SOURCE')
            self.assertEqual(package['request']['chapter_context']['unresolved'],[],package['request']['chapter_context']['unresolved'])
            sources.append((save(self.d/f'package-{n}.json',package),save(self.d/f'spec-{n}.json',CSR.spec(source)),refs))
        m=Manifest(self.d/'studio-manifest.json',project='env-reuse-'+series,trust=trust);project=dict(name=m.project,source=dict(origin='disposable exact original source '+series),stages=[])
        path_ids={}
        def regfile(i,p,kind='data',parents=(),draft=False):
            path=Path(p).resolve()
            if path in path_ids:return path_ids[path]
            m.register(i,kind,str(path.relative_to(self.d)),parents=parents,draft=draft);path_ids[path]=i;return i
        def put(i,kind,value,parents=(),draft=True):
            p=self.d/(i+'.json');p.write_bytes(value if type(value) is bytes else W.canon(value)+b'\n');m.register(i,kind,p.name,parents=parents,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
        for n,(pkg,sp,refs) in enumerate(sources,1):
            si=regfile('spec'+str(n),sp['path']);pi=regfile('pkg'+str(n),pkg['path']);inps=[si,pi]
            for j,x in enumerate(refs):
                aid=regfile('raw-'+str(n)+'-'+str(j),x['path']);inps.append(aid)
            self.assertEqual(len(set(inps)),len(inps));A=m.d['artifacts']
            rows={i:dict(version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256'],path=str(m.file(i)),kind=A[i]['kind'],draft=A[i]['draft'],draws=A[i].get('draws'),parents=A[i]['parents']) for i in inps}
            data=CSR.derive(rows,si,pi,trust=trust,checked_at=T);ri='source'+str(n);rctx=put(ri,CSR.KIND,data,inps,draft=False);self.assertEqual(CSR.gate(rctx)[0]['verdict'],'PASS')
            z=SR.data(m.file(pi).read_bytes(),data,PC.pin(m.d['artifacts'][ri]),PC.pin(m.d['artifacts'][pi]));q=put('research'+str(n),SR.KIND,z,[ri,pi],draft=False);self.assertEqual(SR.gate(q)[0]['verdict'],'PASS',SR.gate(q))
        oldid='research'+str(chapters-1);curid='research'+str(chapters)
        old=E.CEL.read(m.file(oldid));cur=E.CEL.read(m.file(curid));history=SH.compare(cur,old);self.assertEqual(history['status'],'MATCH',history)
        put('history',SH.KIND,dict(history,current_research=PC.pin(m.d['artifacts'][curid]),previous_research=PC.pin(m.d['artifacts'][oldid])),[curid,oldid],draft=True)
        hctx=Ctx(ROOT,project,m.file('history'),m=m,id='history');self.assertEqual(SH.gate(hctx)[0]['verdict'],'PASS',SH.gate(hctx))
        m.source(project['source']['origin'],True,owner);self.assertTrue(m.source_ok())
        asset_ids={i:path_ids[Path(a['path']).resolve()] for i,a in metadata.items()}
        def stage(mode,i,ids,*,diagnostic=True):
            out=E.declaration(mode,i);project['stages'].append(dict(id=i+'-stage',run=['{py}',E.WORKER,mode],inputs=list(ids),guard_inputs=[],makes=[out],cwd='.',diagnostic=diagnostic))
            folder=self.d/'.staging'/('env-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
            E.stage_metadata(m,ROOT,project,ids,[],folder,out,mode=mode,diagnostic=diagnostic,code_only=False)
            return put(i,out['kind'],(folder/out['path']).read_bytes(),ids,draft=diagnostic)
        return m,project,key,asset_ids,stage,put,old,cur,history

    def signatures(self,m,key,artifact,roles):
        d=E.CEL.read(m.file(artifact));m.record(artifact,roles[0],'PASS',E.review_evidence(roles[0],d),E.SIG_RULE,by=key['owner']);m.record(artifact,roles[1],'PASS',E.review_evidence(roles[1],d),E.SIG_RULE,by=key['reviewer'])

    def test_two_authorized_series_location_and_prop(self):
        for spec in [('cedar','Mira','Atrium','Lantern'),('river','Niko','Depot','Crate')]:
            m,p,k,assets,stage,put,old,cur,h=self.setup_series(*spec)
            for j,(entity,aid) in enumerate(assets.items()):
                prior='prior-'+str(j);cand='candidate-'+str(j);adopt='adopt-'+str(j)
                q=stage(E.PRIOR,prior,['research1',aid]);self.assertEqual(E.gate(q)[0]['verdict'],'PASS',E.gate(q));self.signatures(m,k,prior,(E.PO,E.PR))
                q=stage(E.CANDIDATE,cand,[prior,'history','research1','research2']);self.assertEqual(E.gate(q)[0]['verdict'],'PASS',E.gate(q));d=E.CEL.read(q.file);self.assertEqual(d['current_scope']['entity_id'],entity);self.assertEqual(d['status'],'CURRENT_INDEPENDENT_REFERENCE_REVIEW_REQUIRED');self.assertFalse(d['approval_transferred'])
                self.signatures(m,k,cand,(E.CO,E.CR))
                q=stage(E.ADOPTION,adopt,[cand]);self.assertEqual(E.gate(q)[0]['verdict'],'PASS',E.gate(q));v=E.CEL.read(q.file)
                self.assertEqual(v['status'],'CURRENT_REFERENCE_METADATA_READOPTED_ONLY');self.assertFalse(v['geometry_approved']);self.assertFalse(v['art_approved']);self.assertFalse(v['media_read_authorized']);self.assertFalse(v['production_release'])

    def test_older_origin_reused_only_after_fresh_predecessor_context(self):
        m,p,k,assets,stage,put,old,cur,h=self.setup_series('delta','Ari','Court','Chest',chapters=3)
        aid=next(iter(assets.values()));q=stage(E.PRIOR,'prior',['research2',aid]);d=E.CEL.read(q.file);self.assertEqual(d['scope']['reference']['chapter'],1);self.assertEqual(d['approved_context_chapter'],2)
        self.signatures(m,k,'prior',(E.PO,E.PR))
        # Adding and separately authorizing another local documentary root
        # cannot invalidate the same exact prior relevant source subset.
        put('new-root','data',{'format':'new-disposable-document'},draft=False);m.source(p['source']['origin'],True,k['owner'])
        self.assertEqual(E.gate(Ctx(ROOT,p,m.file('prior'),m=m,id='prior'))[0]['verdict'],'PASS')
        q=stage(E.CANDIDATE,'candidate',['prior','history','research2','research3']);self.assertEqual(E.gate(q)[0]['verdict'],'PASS')
        self.signatures(m,k,'candidate',(E.CO,E.CR));q=stage(E.ADOPTION,'adopt',['candidate']);self.assertEqual(E.gate(q)[0]['verdict'],'PASS')
        d=E.CEL.read(q.file);self.assertEqual(d['current_context']['reference']['chapter'],1);self.assertFalse(d['approval_transferred']);self.assertFalse(d['art_approved'])
    def test_stale_wrong_entity_or_changed_context(self):
        m,p,k,assets,stage,put,old,cur,h=self.setup_series('pines','Lena','Hall','Vessel');entity=next(i for i in assets if i.endswith('vessel'));aid=assets[entity];raw=m.file(aid).read_bytes()
        # Correct catalog/registry prior source but no independent owner/reviewer
        # record is not an approved prior source-reference proof.
        ctx=stage(E.PRIOR,'prior',['research1',aid]);self.assertEqual(E.gate(ctx)[0]['verdict'],'PASS')
        with self.assertRaisesRegex(ValueError,'signature'):stage(E.CANDIDATE,'unsigned',['prior','history','research1','research2'])
        self.signatures(m,k,'prior',(E.PO,E.PR));q=stage(E.CANDIDATE,'candidate',['prior','history','research1','research2'])
        self.assertEqual(E.gate(q)[0]['verdict'],'PASS')
        with self.assertRaisesRegex(ValueError,'signature'):stage(E.ADOPTION,'no-current-review',['candidate'])
        # Wrong metadata entity cannot exploit same name/scale.
        d=W.exact_json(raw,'prior ref');d['entity']='pines:hall'
        self.assertRaises(ValueError,E.prior,old,W.canon(d))
        bad=copy.deepcopy(cur);e=next(x for x in bad['known_entities'] if x['id']==entity);e['reuse_candidates'][0]['version']+=1
        self.assertRaises(ValueError,E.candidate,old,bad,SH.compare(bad,old),raw)
        bad=copy.deepcopy(cur);e=next(x for x in bad['known_entities'] if x['id']==entity);e['claims']['material']='steel'
        self.assertRaises(E.Hold,E.candidate,old,bad,SH.compare(bad,old),raw)
        # Explicit source-supported current material supersession still
        # invalidates old asset context, even though continuity is MATCH.
        bad=copy.deepcopy(cur);e=next(x for x in bad['known_entities'] if x['id']==entity);e['claims']['material']='steel';world=bad['world_reference']['catalog_as_of']
        oldfact=next(x for x in world['facts'] if x['kind']=='fact' and x['subject']==entity and x['field']=='material');world['facts'].remove(oldfact);world['superseded'].append(oldfact)
        ev=next(x for x in e['evidence'] if x['chapter']==2 and x['kind']=='crop')
        world['facts'].append(dict(id='material-change',kind='fact',subject=entity,field='material',value='steel',supersedes=oldfact['id'],established=2,spans=[dict(chapter=2,item=ev['panel'],sha256=ev['sha256'],at=None)]))
        world['answer_sha256']=C.sha_obj({a:b for a,b in world.items() if a!='answer_sha256'});hh=SH.compare(bad,old);self.assertEqual(hh['status'],'MATCH',hh)
        self.assertRaisesRegex(E.Hold,'material missing or changed',E.candidate,old,bad,hh,raw)

        bad=copy.deepcopy(cur)
        for x in bad['chapter_visual_context']:
            for a in x['elements']:
                if a['entity']==entity:a['entity']=None;a['candidates']=[]
        self.assertRaises(E.Hold,E.candidate,old,bad,SH.compare(bad,old),raw)
        # Prior metadata approval signature cannot be copied as current.
        d=E.CEL.read(q.file);m.record('candidate',E.CO,'PASS',E.review_evidence(E.PO,E.CEL.read(m.file('prior'))),E.SIG_RULE,by=k['owner']);m.record('candidate',E.CR,'PASS',E.review_evidence(E.CR,d),E.SIG_RULE,by=k['reviewer'])
        self.assertRaises(ValueError,stage,E.ADOPTION,'foreign-review',['candidate'])
        # Source metadata exact bytes change after approval: actual current
        # independently authorized source replay must refuse.
        self.signatures(m,k,'candidate',(E.CO,E.CR));path=m.file(aid);path.write_bytes(raw+b' ')
        self.assertEqual(E.gate(Ctx(ROOT,p,m.file('candidate'),m=m,id='candidate'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
