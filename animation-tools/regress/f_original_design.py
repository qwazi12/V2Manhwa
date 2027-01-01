"""Original text creative choices require explicit separate owner intent.
Only data controls, no actual authority, media or provider."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import original_authoring as O
from plan import planner,story
from motion import worker as W
H='a'*64
def data():
    txt='A cook waits in a kitchen.';P=planner.make(story.text_source(txt),delivery_rates=(24,48,60))
    s=dict(id='source',sha256=W.sha(txt.encode()),kind='data',version=1,fingerprint=H);r=dict(id='record',sha256=H,kind='original-story-source-record',version=1,fingerprint=H)
    by=[]
    for k,rows in [('character',P['characters']),('prop',P['props']),('location',P['places'])]:
        for x in rows:
            by.append(dict(plan_subject=x['id'],canonical_entity=O.entity(s['sha256'],x['id']),kind=k,style='owner-authored watercolor look',metric={'height_m':1.7} if k=='character' else {'width_m':4.,'height_m':3.,'depth_m':5.},palette={'neutral':[1,2,3]},state='coat' if k=='character' else None,costume='owner authored coat' if k=='character' else None,hair={'status':'present','description':'owner authored short brown hair'} if k=='character' else None))
    return P,s,r,dict(format=O.FORMAT,source=s,source_record=r,plan={},subjects=by)
class Tests(unittest.TestCase):
    def test_explicit_authoring(self):
        P,s,r,d=data();out=O.validate(d,P,s,r)
        self.assertEqual(set(out),{x['plan_subject'] for x in d['subjects']})
        self.assertTrue(all(x['canonical_entity'].startswith('original:') for x in out.values()))
    def test_missing_metric_or_subject(self):
        for mut in (lambda d:d['subjects'].pop(),lambda d:d['subjects'][0]['metric'].clear(),lambda d:d['subjects'][0].update(canonical_entity='foreign'),lambda d:d['subjects'][0]['palette'].clear()):
            P,s,r,d=data();mut(d)
            with self.assertRaises(ValueError):O.validate(d,P,s,r)
    def test_original_dispatch_needs_exact_text_and_signed_intent_refs_schema(self):
        import importlib.util
        from assets import design_dispatch as DD
        q=importlib.util.spec_from_file_location('design_fixture',ROOT/'regress'/'f_design_dispatch.py');F=importlib.util.module_from_spec(q);q.loader.exec_module(F)
        d,i=F.data();j=d['jobs'][0];src=F.fixture.pin('source','data','3'*64);author=F.fixture.pin('owner-intent','original-design-intent','4'*64)
        d.update(source_mode='typed-text',inputs=[src,author],roles={'source':'source'})
        j['source_spans']=[dict(unit='u1',quote_sha256='5'*64)];j['requirements']['original_authoring']=dict(authority='OWNER_AUTHORED_NOT_CANON_OR_SOURCE_IMAGE',intent=author,subject=dict(canonical_entity=j['scope']['canonical_entity']))
        d['jobs_sha256']=W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'}))
        self.assertTrue(DD.recipe(d,F.fixture.pin('design','design-job-set'),i,F.fixture.pin('intent'),[src,author])['jobs'])
        with self.assertRaises(ValueError):DD.recipe(d,F.fixture.pin('design','design-job-set'),i,F.fixture.pin('intent'),[src])
        del j['requirements']['original_authoring'];d['jobs_sha256']=W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'}))
        with self.assertRaises(ValueError):DD.recipe(d,F.fixture.pin('design','design-job-set'),i,F.fixture.pin('intent'),[src,author])
if __name__=='__main__':unittest.main()
