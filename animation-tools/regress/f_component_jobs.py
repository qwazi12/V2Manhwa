"""Synthetic numeric component source controls, no artwork or provider."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import component_jobs as C,design_dispatch as DD,design_returns as DR,pack as P
from character import fixture as FX,skeleton as SK,sheet as SH
H='1'*64
def pin(i,k='data',sha=H):return dict(id=i,kind=k,version=1,fp='2'*64,sha256=sha)
def data():
    actor='actor-test';state='test-state';entity='synthetic:person';b=FX.BODIES['tall'];n=0
    def art(id,role=None,side=None,face=None):
        nonlocal n;n+=1;z=dict(id=id,sha256='%064x'%(100+n))
        if role:z['role']=role
        if side:z.update(side=side,face=face)
        return z
    D=dict(subject=actor,assets=[art(v,r) for v,r in SH.VIEWS.items()]+[art('neutral','expression:neutral')])
    S=dict(character=actor,fixture=False,height=b['height'],id='sheet',version=1,offsets=FX.offsets(b),widths=FX.widths(b),
           palette={'neutral':{k:list(v) for k,v in FX.COLOURS.items()}},costume=[],hands=[art(side+face,side=side,face=face) for side in 'LR' for face in ('palm','back')])
    K=SK.build(S,H,1)
    foot=[dict(role='foot:'+s+':'+v,raw=pin('foot-'+s+'-'+v,DD.RAW_KIND,'%064x'%(500+i))) for i,(s,v) in enumerate((s,v) for s in 'LR' for v in ('sole','profile'))]
    O=dict(canonical_entity=entity,actor=actor,state=state,holds=[],design_set=D,character_sheet=S,bindings=foot)
    A=dict(facts=[dict(id='hair',subject=entity,kind='fact',field='hair',value=dict(status='absent',material=None),spans=[{'chapter':1}])])
    I=dict(format=C.INTENT,model=dict(provider='codex',model='synthetic-model',version='v1',adapter='future-adapter',tool='synthetic-tool',executable_sha256=H),
           canvas=[512,512],active_state=state,views=list(C.VIEWS),hair=dict(status='absent',material=None,source_fact='hair'),props=[])
    pins={k:pin(k) for k in ('sheet','skeleton','recipe','intent','source_record')}
    refs=[pin('img-'+x['id'],DD.RAW_KIND,x['sha256']) for x in D['assets']+S['hands']]+[x['raw'] for x in foot]
    return S,K,D,O,A,I,pins,refs
class Tests(unittest.TestCase):
    def test_every_native_body_part_and_side(self):
        S,K,D,O,A,I,pins,refs=data();d=C.recipe(S,K,D,O,A,I,pins,refs)
        body=[j for j in d['jobs'] if j['role'].startswith('component-body:')]
        self.assertEqual(len(body),len(K['parts'])*4)
        self.assertEqual({j['component']['part'] for j in body},set(K['parts']))
        self.assertTrue(all(j['side']==P.side_of(j['component']['part']) and DR.draws(j)['side']==j['side'] for j in body))
        self.assertFalse(d['art_approved']);self.assertFalse(d['provider_authorized']);self.assertEqual(len(d['jobs']),len(body)+4)
    def test_forbidden_missing_or_wrong_source(self):
        for mutate in (lambda s,k,d,o,a,i,p,r:r.pop(),lambda s,k,d,o,a,i,p,r:k['parts'].pop(next(iter(k['parts']))),lambda s,k,d,o,a,i,p,r:i['views'].pop(),lambda s,k,d,o,a,i,p,r:a['facts'].clear(),lambda s,k,d,o,a,i,p,r:s['hands'].pop()):
            args=data();mutate(*args)
            with self.assertRaises(ValueError):C.recipe(*args)
    def test_distinct_direction_and_no_mirrored_hand(self):
        d=C.recipe(*data());hands=[j for j in d['jobs'] if j['role'].startswith('component-body:Lindex')]
        self.assertTrue(hands)
        self.assertTrue(all(any(r['id'].startswith('hand:L') for r in j['component']['source_roles']) and not any(r['id'].startswith('hand:R') for r in j['component']['source_roles']) for j in hands))
        self.assertEqual(len({j['id'] for j in d['jobs']}),len(d['jobs']))
    def test_explicit_hair_source(self):
        S,K,D,O,A,I,pins,refs=data();I['hair']=dict(status='present',material='head',source_fact='hair')
        with self.assertRaises(ValueError):C.recipe(S,K,D,O,A,I,pins,refs)
        A['facts'][0]['value']=dict(status='present',material='head')
        d=C.recipe(S,K,D,O,A,I,pins,refs);self.assertEqual(sum(j['role'].startswith('component-hair:') for j in d['jobs']),4)
    def test_original_hair_current_owner_intent_not_fake_fact(self):
        S,K,D,O,A,I,pins,refs=data();entity='original:'+'1'*32+':subject';O['canonical_entity']=entity
        q=dict(id='owner-intent',kind='original-design-intent',version=1,fingerprint='4'*64,sha256='5'*64);r=dict(id='source',kind='original-story-source-record',version=1,fingerprint='6'*64,sha256='7'*64)
        original=dict(intent=q,source_record=r,subjects=[dict(canonical_entity=entity,kind='character',state=O['state'],height_m=S['height'],metric={'height_m':S['height']},palette=copy.deepcopy(S['palette']['neutral']),hair={'status':'absent','description':'shaved head'})])
        for x in D['assets']+S['hands']:x['authored']=dict(intent=q,source_record=r)
        I['hair']['source_fact']=q['id'];d=C.recipe(S,K,D,O,{},I,pins,refs,original=original)
        self.assertEqual(d['component_basis']['original_intent'],q);self.assertFalse(d['art_approved'])
        I['hair']['material']='head';I['hair']['status']='present'
        with self.assertRaises(ValueError):C.recipe(S,K,D,O,{},I,pins,refs,original=original)

if __name__=='__main__':unittest.main()
