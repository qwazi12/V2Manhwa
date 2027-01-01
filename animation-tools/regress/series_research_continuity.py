"""Two independent consecutive authorized local synthetic episode pairs.
Source crop files are the existing non-decodable header-only metadata fixtures;
no real media, provider, internet or real keys. Catalog assertions have literal
source text in their panel description/analysis records, not inferred pixels.
"""
import copy,json,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import project_factory as PF,run as RUN,signer as SG
from series import research_continuity as SH,research_record as SR,catalog as C,chapter_source_record as CSR,intake,registry as REG,reader_bridge as RB
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS,keys
from f_chapter_project_entry import Tests as MFIX
T='2026-12-31T00:00:00Z'
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner'})
    def save(self,p,raw):
        b=raw if isinstance(raw,bytes) else RB.canon(raw);p.write_bytes(b);return dict(path=str(p),sha256=RB.sha(b))
    def pair(self,series,who,field,old,new):
        home=self.h/series;home.mkdir();self.d=home
        manifests=[]
        for n,value in [(1,old),(2,new)]:
            m=MFIX.make_manifest(self,series,n,who);d=home/f'{series}-{n}';claim=f'{who} states: {field} is {value}.';p=d/'descriptions.json';ds=json.loads(p.read_bytes());ds[0]['ocr_text']=claim;ds[0]['lines']=[dict(text=claim)];self.save(p,ds);p=d/'records/001_001.json';rec=json.loads(p.read_bytes());rec['text']=[dict(text=claim)];self.save(p,rec);manifests.append(intake.manifest(d,records=d/'records'))
        m1,m2=manifests;actor=series+':'+who.lower();c=C.new(series);doc=(series+' fixture exact original grant').encode();C.permit(c,'grant','owner',T,RB.sha(doc));loc=C.from_manifest(c,m1,'test-supplier',T,'grant',b'fixture local secret scope');loc.update(C.from_manifest(c,m2,'test-supplier',T,'grant',b'fixture local secret scope'))
        f1='claim-1';f2='claim-2';C.add_fact(c,f1,actor,field,old,[C.span(c,1,m1['panels'][0]['id'])]);C.add_fact(c,f2,actor,field,new,[C.span(c,2,m2['panels'][0]['id'])],supersedes=f1);C.add_event(c,'event-1',actor,[C.span(c,1,m1['panels'][1]['id'])]);C.add_event(c,'event-2',actor,[C.span(c,2,m2['panels'][1]['id'])],causes=['event-1'])
        sig=C.permission_facts(c,c['permissions'][0]);own=self.people['owner'];sig.update(signer=own.principal,key_id=own.id,event=uuid.uuid4().hex,time=T);sig=dict(sig,sig=own.sign(SG.canon(sig)))
        common=dict(catalog=self.save(home/'catalog.json',c),locator_map=self.save(home/'locators.json',loc),permission_records={'grant':dict(document=self.save(home/'permission.txt',doc),signature=self.save(home/'grant-signature.json',sig))},at=T);reg=REG.Registry(home/'registry',series);prev=None;out=[]
        for n,m,value in [(1,m1,old),(2,m2,new)]:
            reg.register_chapter(m);p=m['panels'][0];ev=[dict(chapter=n,panel=p['id'],kind=k,sha256=p[k]['sha256']) for k in ('crop','record')]
            for ident,label,kind,desc in [(actor,who,'character',{field:value}),(series+':room','room','location',{})]:
                G,_=reg.put(dict(id=ident,kind=kind,name=label,status='source-confirmed',level=1 if kind=='character' else None,evidence=ev,descriptor=desc),mode='set');self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
            reg.save();r=copy.deepcopy(reg.d);mf=self.save(home/f'manifest-{n}.json',m);scope=dict(format='chapter-reading-scope-1',version=1,series_id=series,chapter=n,variant=m.get('variant'),edition=m.get('edition'),ordered_panels=[z['id'] for z in m['panels']],manifest_sha256=m['manifest_sha256'],registry_sha256=r['registry_sha256'],registry_as_of_chapter=n,prior_manifests=([dict(chapter=1,**prev)] if prev else []),cast_bindings=[dict(panel=z['id'],figure=0,entity=actor) for z in m['panels']]);prev=mf
            source=dict(**common,manifest=mf,registry=self.save(home/f'registry-{n}.json',r),scope=self.save(home/f'scope-{n}.json',scope));pkg,status,refs=CSR.collect(source,home,trust=self.trust,checked_at=T);self.assertEqual(status['status'],'AUTHORIZED_LOCAL_SOURCE');out.append(dict(source=self.save(home/f'chapter-{n}-package.json',pkg),chapter_source=dict(spec=self.save(home/f'chapter-{n}-spec.json',CSR.spec(source)),original_refs=refs)))
        return home,out
    def actual(self,series,who,field,old,new):
        home,pair=self.pair(series,who,field,old,new);spec=dict(format=PF.FORMAT,name=series,source=dict(format='chapter-package',ref=pair[1]['source']),chapter_source=pair[1]['chapter_source'],prior_chapter=pair[0],fps=[24,48,60]);raw=PF.canon(spec);P=PF.create(raw,W.sha(raw),home)['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']==SH.KIND)+1]
        for s in P['stages']:
            if s['id'] in ('chapter-source','series-research','prior-chapter-source','prior-series-research',SH.KIND):s.pop('diagnostic',None)
        path=home/'series-history.json';path.write_bytes(W.canon(P));out=home/'series-history-out'
        with patch.object(MF.SG,'TRUST',Path(self.trust)):
            r,_=RUN.run(path,out,quiet=True);m=Manifest(out/'manifest.json',project=series,trust=self.trust);self.assertNotIn(SH.KIND,m.d['artifacts']);m.source(P['source']['origin'],True,by=self.people['owner']);r,_=RUN.run(path,out,quiet=True)
        m=Manifest(out/'manifest.json',project=series,trust=self.trust);states={x['stage']:x for x in r['stages']}
        for k in ('chapter-source','series-research','prior-chapter-source','prior-series-research',SH.KIND):
            log=out/'logs'/f'{k}.log';self.assertIn(states[k]['state'],('RAN','CURRENT'),(states[k],log.read_text()[-3000:] if log.is_file() else ''))
        self.assertTrue(r['release']['blocked']);d=json.loads(m.file(SH.KIND).read_bytes());self.assertFalse(m.d['artifacts'][SH.KIND]['draft']);self.assertEqual(d['status'],'MATCH',d);self.assertEqual(SH.gate(GS.Ctx(ROOT,P,m.file(SH.KIND),m=m,id=SH.KIND))[0]['verdict'],'PASS');self.assertEqual({x['id'] for x in d['retained']},{'claim-1','event-1'});self.assertEqual(d['updates'][0]['old_value'],old);self.assertEqual(d['updates'][0]['new_value'],new);self.assertEqual(d['updates'][0]['disposition'],'EXPLICIT_CURRENT_SOURCE_SUPERSESSION');self.assertEqual(d['chapter'],2);self.assertEqual(d['previous_chapter'],1)
        prev=json.loads(m.file('prior-series-research').read_bytes());cur=json.loads(m.file('series-research').read_bytes());self.assertEqual(SH.compare(prev)['previous_chapter'],None);self.assertRaisesRegex(ValueError,'previous',SH.compare,cur)
        # Actual gate refuses producer-altered history and guard-only prior.
        a=m.d['artifacts'][SH.KIND];pa=[x['id'] for x in a['parents']];q=out/'forged-history.json';bad=copy.deepcopy(d);bad['updates'][0]['new_value']='invented';q.write_bytes(W.canon(bad)+b'\n');m.register('forged-history',SH.KIND,q.name,parents=pa,draft=False);self.assertEqual(SH.gate(GS.Ctx(ROOT,P,q,m=m,id='forged-history'))[0]['verdict'],'FAIL')
        q=out/'guard-prior.json';q.write_bytes(m.file(SH.KIND).read_bytes());m.register('guard-prior',SH.KIND,q.name,parents=['series-research'],guard_parents=['prior-series-research'],draft=False);self.assertEqual(SH.gate(GS.Ctx(ROOT,P,q,m=m,id='guard-prior'))[0]['verdict'],'FAIL')
        return m,P,prev,cur,pair
    def test_actual_two_chapter_routes(self):
        for series,who,field,old,new in [('cedar','Mira','ability','spark','steady spark'),('river','Niko','relationship','rival','ally')]:
            m,P,prev,cur,pair=self.actual(series,who,field,old,new)
            # Same registered previous source package bytes changed => current
            # continuity cannot reuse its old historical approval.
            p=Path(pair[0]['source']['path']);p.write_bytes(p.read_bytes()+b' ');self.assertEqual(SH.gate(GS.Ctx(ROOT,P,m.file(SH.KIND),m=m,id=SH.KIND))[0]['verdict'],'FAIL')
    def test_history_faults(self):
        # Use real canonical source replay from independently constructed local
        # chapter packets; pure comparison faults don't require a render.
        home,pair=self.pair('pines','Lena','role','apprentice','keeper');docs=[]
        for n,ref in enumerate(pair,1):
            pkg=Path(ref['source']['path']).read_bytes();_,q=__import__('series.source_text',fromlist=['source_text']).source_text(pkg,'chapter-package');ctx=q['chapter_context'];pin=dict(id='package'+str(n),version=1,fp='a'*64,sha256=W.sha(pkg));src=dict(format=CSR.FORMAT,status='SOURCE_REPLAY_MATCH',context_sha256=ctx['context_sha256'],request_sha256=q['request_sha256'],package=dict(id=pin['id'],version=1,fingerprint=pin['fp'],sha256=pin['sha256']),series_id='pines',chapter=n);docs.append(SR.data(pkg,src,dict(id='source'+str(n)),pin))
        prev,cur=docs
        def reseal(d):a=d['world_reference']['catalog_as_of'];a['answer_sha256']=C.sha_obj({k:v for k,v in a.items() if k!='answer_sha256'});return d
        b=copy.deepcopy(cur);a=b['world_reference']['catalog_as_of'];next(z for z in a['superseded'] if z['id']=='claim-1')['value']='rewritten';self.assertTrue(any(x['code']=='HISTORICAL_FACT_OR_EVENT_REWRITTEN' for x in SH.compare(reseal(b),prev)['faults']))
        b=copy.deepcopy(cur);next(e for e in b['known_entities'] if e['kind']=='character')['claims']['unknown-power']='invented';self.assertIn('UNSUPPORTED_REGISTRY_DESCRIPTOR_UPDATE',{x['code'] for x in SH.compare(b,prev)['holds']})
        b=copy.deepcopy(cur);b['edition']='foreign';self.assertRaisesRegex(ValueError,'foreign',SH.compare,b,prev)
        b=copy.deepcopy(cur);b['variant']='foreign';self.assertRaisesRegex(ValueError,'foreign',SH.compare,b,prev)
        b=copy.deepcopy(cur);next(e for e in b['known_entities'] if e['kind']=='character')['status']='inferred';self.assertIn('HISTORICAL_SOURCE_CONFIRMATION_DOWNGRADED',{x['code'] for x in SH.compare(b,prev)['holds']})
        self.assertRaisesRegex(ValueError,'future',SH.compare,prev,cur)
        b=copy.deepcopy(cur);b['chapter']=3;b['world_reference']['catalog_as_of']['chapter']=3;self.assertRaisesRegex(ValueError,'gap',SH.compare,reseal(b),prev)
        # Exact known source role remains allowed; an unbound participant or
        # misclassified prop does not silently become part of the canon.
        self.assertEqual(SH.compare(cur,prev)['status'],'MATCH')
        b=copy.deepcopy(cur);a=b['world_reference']['catalog_as_of'];z=next(z for z in a['facts'] if z['id']=='event-2');z['recipient']='pines:room';self.assertEqual(SH.compare(reseal(b),prev)['status'],'MATCH')
        z['recipient']='pines:someone';self.assertIn('UNRESOLVED_EXACT_CATALOG_ENTITY_ROLE',{x['code'] for x in SH.compare(reseal(b),prev)['holds']})
        z['recipient']=None;z['props']=['pines:room'];self.assertIn('UNRESOLVED_EXACT_CATALOG_ENTITY_ROLE',{x['code'] for x in SH.compare(reseal(b),prev)['holds']})
        # A same-value fork is not a unique relationship-change sequence even
        # when the catalog's active-value conflict list is empty.
        b=copy.deepcopy(cur);a=b['world_reference']['catalog_as_of'];z=copy.deepcopy(next(z for z in a['facts'] if z['id']=='claim-2'));z['id']='claim-fork';a['facts'].append(z);self.assertIn('AMBIGUOUS_BRANCHING_SOURCE_SUPERSESSION',{x['code'] for x in SH.compare(reseal(b),prev)['holds']})
        b=copy.deepcopy(cur);a=b['world_reference']['catalog_as_of'];z=copy.deepcopy(a['facts'][0]);z.update(id='late-claim',kind='fact',subject='pines:lena',field='unseen',value='not current',supersedes=None,spans=copy.deepcopy(prev['world_reference']['catalog_as_of']['facts'][0]['spans']),established=1);z.pop('causes',None);a['facts'].append(z);self.assertIn('LATE_HISTORICAL_DISCOVERY_NOT_A_CURRENT_EVENT',{x['code'] for x in SH.compare(reseal(b),prev)['holds']})
if __name__=='__main__':unittest.main(verbosity=2)
