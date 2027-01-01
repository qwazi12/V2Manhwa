"""Two unrelated exact reader metadata fixtures, no source images, keys,
models or production approvals. All historical/current values synthetic."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from plan import readings as RD,story,schema as X
from series import panel_state_scope as PS,catalog as CAT
from plan.source_population_work import canon

def reseal(q):
    c=q['chapter_context'];c['response_contract']['required']=RD.chapter_requirements(c)
    c['context_sha256']=X.sha({k:v for k,v in c.items() if k!='context_sha256'})
    q['request_sha256']=X.sha({k:v for k,v in q.items() if k!='request_sha256'})
    assert RD.chapter_contract(q,q['text'])==c
    return canon(q)
def fixture(series,name,place,prop,old,new,field,oldprop,newprop):
    # Four distinct occurrences of one continuing character and prop. One
    # missing current state, one old state, one new and one competing claim.
    chunks=[f'{name or "An unnamed person"} waits at the {place}.' for _ in range(4)]
    text='\n\n'.join(chunks);q=RD.request(text);U=story.text_source(text)['units'];panels=[];mapping=[];aid=series+':actor';pid=series+':prop'
    for i,u in enumerate(U):
        p=f'page001_panel_{i+1:03}';a=X.sha([series,'analysis',i]);c=X.sha([series,'crop',i]);h=X.sha([series,'record',i])
        span=dict(panel=p,at=u['at'],field='summary',record_sha256=a,source_kind='panel-analysis-claim',text=u['text'])
        act=dict(who=name,action_now='waits',confidence='certain')
        if i==3:act[field]='conflicting state'
        pr=dict(kind='prop',name=prop)
        if i==2:pr['condition']=newprop
        panels.append(dict(panel=p,short=p[-7:],order=i,role='art',dimensions=[400,300],description_record_sha256=h,crop_sha256=c,analysis_sha256=a,description={},analysis=dict(characters=[act],elements=[pr]),figures=[dict(index=0,label=name,entity=aid,candidates=[aid])],elements=[dict(index=0,label=prop,kind='prop',entity=pid,candidates=[pid])],location={'label':place},spans=[span],credit_only=False));mapping.append(dict(unit=u['id'],at=u['at'],panel=p,spans=[u['at']]))
    def ev(i):p=panels[i];return dict(chapter=2,panel=p['panel'],kind='crop',sha256=p['crop_sha256'])
    def entry(i,kind,name,evidence,**kw):
        d=dict(id=i,kind=kind,name=name,aliases=[],status='source-confirmed',descriptor={},unknowns=[],evidence=evidence,assets=[],state=None,owner=None);d.update(kw);d['sha256']=X.sha(d);return d
    entries={aid:entry(aid,'character',name,[ev(i) for i in range(4)]),pid:entry(pid,'prop',prop,[ev(i) for i in range(4)])}
    def span(i):
        if i is None:return dict(chapter=1,item='page001_panel_001',sha256=X.sha([series,'historic crop']),at=None)
        z=ev(i);return dict(chapter=2,item=z['panel'],sha256=z['sha256'],at=None)
    def fact(id,entity,field,value,i,super=None):return dict(id=id,kind='fact',subject=entity,field=field,value=value,spans=[span(i)],established=1 if i is None else 2,supersedes=super)
    # Both historical and superseded values are references, while state
    # observed in an earlier current panel still belongs to that panel.
    prior=fact('initial',aid,field,old,None);first=fact('first',aid,field,old,0,'initial');after=fact('after',aid,field,new,2,'first');last=fact('last',aid,field,new,3,'after')
    priorp=fact('prop-before',pid,'condition',oldprop,0);afterp=fact('prop-next',pid,'condition',newprop,2,'prop-before')
    if field=='costume':
        entries['old-costume']=entry('old-costume','costume',None,[ev(0)],state='variant-old',owner=aid)
        entries['new-costume']=entry('new-costume','costume',None,[ev(2)],state='variant-new',owner=aid)
    a=dict(format=CAT.ASOF,series_id=series,chapter=2,facts=[last,afterp],superseded=[prior,first,after,priorp],assets=[],blocked=[],refused=[],conflicts=[]);a['answer_sha256']=CAT.sha_obj(a)
    ctx=dict(format='chapter-reading-context-1',series_id=series,chapter=2,variant=None,edition=None,source_sha256=q['source_sha256'],input_sha256={'manifest':'d'*64,'registry':'e'*64,'scope':'f'*64},manifest_sha256='d'*64,registry_sha256='e'*64,ordered_panels=[p['panel'] for p in panels],panels=panels,reader_unit_map=mapping,registry_context=entries,world_reference=dict(format='authorized-series-context-1',catalog_as_of=a),world_authority='synthetic metadata only',narration={'script':[],'segments':[]},unresolved=[],authority='fixture source context only',reader_guidance='No visual or source authorization in test')
    ctx['response_contract']=dict(format='chapter-reading-coverage-1',required=[],instruction='Echo request_sha256 and chapter_context_sha256. Return chapter_coverage with exact kind/id/sha256 and status for every required row. Read spans need substantive exact records; unresolved source/context stays blocked. Context-only acknowledges evidence, not verified visual facts.')
    q['chapter_context']=ctx;reseal(q);return q
def find(d,i,kind):return next(x for x in d['occurrences'] if x['key']['panel'].endswith(f'{i+1:03}') and x['key']['kind']==kind)
def codes(r):return {x['code'] for x in r['requirements']}
class Tests(unittest.TestCase):
    def test_unrelated_state_changes_never_fold_missing_panels_into_variants(self):
        for args in [('cedar','Nia','station','cup','gray coat','blue coat','costume','intact','cracked'),('elm',None,'orchard','basket','cut hand','healed hand','injury','empty','torn')]:
            q=fixture(*args);raw=reseal(q);d=PS.scope(raw);self.assertEqual(d['status'],'HOLD');self.assertFalse(d['production_eligible']);self.assertEqual(len(d['occurrences']),8)
            self.assertTrue(all(r['selected_state'] is None and not r['design_reuse_authorized'] for r in d['occurrences']))
            first,missing,changed,conflict=(find(d,i,'character') for i in range(4))
            self.assertEqual([z['value'] for z in first['panel_claims'] if z['field']==args[6]],[args[4]])
            self.assertIn('PANEL_STATE_NOT_ESTABLISHED',codes(missing));self.assertFalse(missing['panel_claims'])
            self.assertEqual([z['value'] for z in changed['panel_claims'] if z['field']==args[6]],[args[5]])
            self.assertIn('STATE_TRANSITION_OR_DISTINCT_DEPICTION_REVIEW',codes(changed));self.assertIn('COMPETING_SAME_PANEL_STATE_CLAIMS',codes(conflict))
            self.assertIn('PANEL_STATE_NOT_ESTABLISHED',codes(find(d,1,'prop')));self.assertEqual({z['value'] for z in find(d,2,'prop')['panel_claims']},{args[-1]})
            if args[1] is None:self.assertIn('ANONYMOUS_IDENTITY_REQUIRES_CURRENT_OCCURRENCE_REVIEW',codes(changed))
            else:
                self.assertEqual([z['value'] for z in first['panel_claims'] if z['field']=='costume_registry_state'],['variant-old'])
                self.assertEqual([z['value'] for z in changed['panel_claims'] if z['field']=='costume_registry_state'],['variant-new'])
            self.assertTrue(PS.verify(raw,canon(d)))
    def test_raw_observation_without_catalog_state_is_other_scope_only(self):
        q=fixture('amethyst','Sol','greenhouse','pot','wet sleeve','dry sleeve','clothing','empty','broken')
        ctx=q['chapter_context'];ctx['world_reference']=None
        p=ctx['panels'][0];p['analysis']['characters'][0]['clothing']='wet sleeve'
        d=PS.scope(reseal(q));first=find(d,0,'character');second=find(d,1,'character')
        self.assertEqual([v['value'] for v in first['panel_claims']],['wet sleeve'])
        self.assertFalse(second['panel_claims']);self.assertEqual([v['source']['panel'] for v in second['other_scope_references']],['page001_panel_001','page001_panel_004'])
        self.assertIn('PANEL_STATE_NOT_ESTABLISHED',codes(second));self.assertIsNone(second['selected_state'])
        p['analysis']['characters'][0]['confidence']='uncertain';d=PS.scope(reseal(q));self.assertIn('UNRESOLVED_OCCURRENCE_IDENTITY',codes(find(d,0,'character')))
        self.assertFalse(any(v['source']['panel']=='page001_panel_001' for v in find(d,1,'character')['other_scope_references']))
    def test_duplicate_unbound_and_stale_foreign_scope_never_selects_state(self):
        q=fixture('clay','Oren','yard','bell','red coat','white coat','costume','quiet','dented')
        b=copy.deepcopy(q);p=b['chapter_context']['panels'][0];x=copy.deepcopy(p['figures'][0]);x['index']=1;p['figures'].append(x)
        out=PS.scope(reseal(b));rows=[r for r in out['occurrences'] if r['key']['panel']==p['panel'] and r['key']['kind']=='character'];self.assertEqual(len(rows),2);self.assertTrue(all('UNRESOLVED_OCCURRENCE_IDENTITY'in codes(r) and not r['panel_claims'] for r in rows))
        b=copy.deepcopy(q);p=b['chapter_context']['panels'][2];p['figures'][0]['entity']=None;out=PS.scope(reseal(b));self.assertIn('UNRESOLVED_OCCURRENCE_IDENTITY',codes(find(out,2,'character')))
        b=copy.deepcopy(q);b['chapter_context']['registry_context']['old-costume']['evidence'][0]['sha256']='1'*64
        with self.assertRaisesRegex(PS.Refused,'stale'):PS.scope(reseal(b))
        b=copy.deepcopy(q);b['chapter_context']['registry_context']['old-costume']['evidence'][0]['chapter']=3
        with self.assertRaisesRegex(PS.Refused,'future'):PS.scope(reseal(b))
        b=copy.deepcopy(q);a=b['chapter_context']['world_reference']['catalog_as_of'];a['series_id']='foreign';a['answer_sha256']=CAT.sha_obj({k:v for k,v in a.items() if k!='answer_sha256'})
        with self.assertRaisesRegex(PS.Refused,'foreign'):PS.scope(reseal(b))
        raw=reseal(q);d=PS.scope(raw);d['occurrences'][0]['selected_state']='invented'
        with self.assertRaises(PS.Refused):PS.verify(raw,canon(d))
        with self.assertRaises(PS.Refused):PS.verify(raw+b' ',canon(PS.scope(raw)))
if __name__=='__main__':unittest.main(verbosity=2)
