"""Exact sealed synthetic research metadata; no source image/media fixtures."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run
from assets import environment_reuse_catalog as E
from series import research_continuity as SH,catalog as C,registry as REG,research_record as SR
from motion import worker as W
def fixture(k):
    series,loc,entity,kind,field,oldvalue,newvalue=(
        ('cedar','atrium','lantern','prop','geometry',{'shape':'box'},{'shape':'cylinder'}) if k==0 else
        ('river','depot','depot','location','layout',{'doors':1},{'doors':2}))
    entity=series+':'+entity;loc=series+':'+loc
    ref=dict(format=E.FORMAT,series_id=series,edition=None,variant=None,chapter=1,entity=entity,entity_kind=kind,asset_id='asset',version=1,state='intact',material='stone',scale_m=[1,2,3],location=loc)
    raw=W.canon(ref);files=[dict(role='reference-metadata',sha256=W.sha(raw))]
    def ev(n,c):
        return [dict(chapter=n,panel='p'+str(n),kind=k,sha256=W.sha(W.canon([series,n,k,c]))) for k in ('crop','record')]
    def span(n):return dict(chapter=n,item='p'+str(n),sha256=ev(n,entity)[0]['sha256'],at=None)
    def fact(id,name,value,n=1,prev=None):
        return dict(id=id,kind='fact',subject=entity,field=name,value=value,supersedes=prev,established=n,spans=[span(n)])
    facts=[fact(f,'{}'.format(f),ref[f]) for f in ('state','material','scale_m')+(('location',) if kind=='prop' else ())]
    facts.append(fact('shape-old',field,oldvalue))
    def e(id,k,n):
        return dict(id=id,kind=k,status='source-confirmed',first_seen=1,unknowns=[],claims={x:ref[x] for x in ('state','material','scale_m','location')} if id==entity else {},state='intact',name=id,owner=None,aliases=[],evidence=[x for j in range(1,n+1) for x in ev(j,id)],registry_sha256=W.sha(W.canon([id,n])),reuse_candidates=([dict(asset_id='asset',state='intact',kind=E.KINDS[k],status='approved',version=1,files=files,asset_sha256=REG.asset_sha(files),derived_from=[list((x['chapter'],x['panel'],x['kind'],x['sha256'])) for x in ev(1,id)])] if id==entity else []))
    def doc(n):
        a=dict(format=C.ASOF,chapter=n,series_id=series,blocked=[],refused=[],conflicts=[],facts=copy.deepcopy(facts),superseded=[],assets=[dict(id='asset',entity=entity,state='intact',kind=E.KINDS[kind],sha256=W.sha(raw),spans=[span(1)])])
        a['answer_sha256']=C.sha_obj(a)
        return dict(format=SR.RULES,chapter=n,series_id=series,edition=None,variant=None,world_reference=dict(format='authorized-series-context-1',catalog_as_of=a,registry_world={}),unresolved=[],known_entities=[e(entity,kind,n)]+([e(loc,'location',n)] if entity!=loc else []),chapter_visual_context=[dict(panel='p'+str(n),location=dict(entity=loc,candidates=[loc]),elements=[dict(entity=entity,kind='prop',candidates=[entity],index=0)] if kind=='prop' else [])])
    old,cur=doc(1),doc(2)
    def change(cur,value,new_field=None):
        a=cur['world_reference']['catalog_as_of']
        if new_field is None:
            prior=next(x for x in a['facts'] if x['id']=='shape-old');a['facts'].remove(prior);a['superseded'].append(prior);a['facts'].append(fact('shape-new',field,value,2,'shape-old'))
        else:a['facts'].append(fact('extra',new_field,value,2))
        a['answer_sha256']=C.sha_obj({x:y for x,y in a.items() if x!='answer_sha256'})
    return old,cur,raw,change,newvalue
class T(unittest.TestCase):
    def test_two_unrelated_current_context_and_changed_shape(self):
        for k in (0,1):
            a,b,r,change,v=fixture(k)
            h=SH.compare(b,a);self.assertEqual(h['status'],'MATCH')
            z=E.candidate(a,b,h,r);self.assertFalse(z['geometry_approved']);self.assertFalse(z['art_approved'])
            self.assertEqual(z['current_scope']['source_state_compatibility']['origin_chapter'],1)
            change(b,v);h=SH.compare(b,a);self.assertEqual(h['status'],'MATCH')
            with self.assertRaisesRegex(E.Hold,'field changed since originating chapter'):E.candidate(a,b,h,r)
    def test_new_unrepresented_source_field_holds(self):
        for k in (0,1):
            a,b,r,change,_=fixture(k);change(b,{'handle':'new'},new_field='attachment' if k==0 else 'surface_geometry')
            h=SH.compare(b,a);self.assertEqual(h['status'],'MATCH')
            with self.assertRaisesRegex(E.Hold,'field roster changed'):E.candidate(a,b,h,r)
    def test_equal_source_restated_not_confused_with_geometry_approval(self):
        for k in (0,1):
            a,b,r,change,_=fixture(k);prior=next(x for x in b['world_reference']['catalog_as_of']['facts'] if x['id']=='shape-old');change(b,copy.deepcopy(prior['value']))
            h=SH.compare(b,a);self.assertEqual(h['status'],'MATCH');z=E.candidate(a,b,h,r)
            p,c=z['prior_scope']['source_state_compatibility'],z['current_scope']['source_state_compatibility']
            self.assertNotEqual(p['sha256'],c['sha256']);self.assertFalse(z['geometry_approved']);self.assertFalse(z['approval_transferred'])
    def test_current_unrepresented_registry_descriptor_change(self):
        for k in (0,1):
            a,b,r,change,_=fixture(k);prior=next(x for x in b['world_reference']['catalog_as_of']['facts'] if x['id']=='shape-old');change(b,copy.deepcopy(prior['value']))
            entity=E.reference(r)['entity'];e=next(x for x in b['known_entities'] if x['id']==entity);e['claims'][prior['field']]=copy.deepcopy(prior['value'])
            h=SH.compare(b,a);self.assertEqual(h['status'],'MATCH')
            with self.assertRaisesRegex(E.Hold,'unrepresented owner/descriptor'):E.candidate(a,b,h,r)
    def test_current_context_not_retroactive_asset_origin(self):
        a,b,r,change,v=fixture(0);change(b,v)
        # Even treating current chapter as prior reviewed context does not
        # launder an incompatible originating source fact.
        with self.assertRaises(E.Hold):E.prior(b,r)
if __name__=='__main__':unittest.main()
