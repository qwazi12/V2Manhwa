"""Native-data and disposable-signature tests only. No wave files/audio/codec."""
import copy,sys,tempfile,unittest,runpy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import reviewed_sound as Q,sound_editorial as E,sound_assets as A,local_sfx_mix as L
from manifest import Manifest
import gateset as GS,keys
from world import wind_adapter as WA
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control=runpy.run_path(str(R/'regress'/'sound_editorial.py'))['Tests'];cls.control.setUpClass()
    @classmethod
    def tearDownClass(cls):cls.control.tearDownClass()
    def project(self,h,k,with_request=True,project_name='original source successor'):
        F=self.control.fixtures[k];o=h/'out';o.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(o/'manifest.json',project_name,trust=trust);ids=[]
        def put(i,kind,d=None,parents=(),raw=None,draft=False):
            p=o/(i+('.bin' if i=='blob' else '.txt' if i=='proof' else '.json'));p.write_bytes(E.W.canon(d) if raw is None else raw);m.register(i,kind,p.name,parents=parents,draft=draft);ids.append(i)
        put('source','data',F['source']);put('plan','plan-2',F['plan'],['source'])
        put('rig','skeleton',raw=(self.control.h/('tall.json' if k==0 else 'small.json')).read_bytes());put('stage','stage',F['stage'],['plan']);put('motion','motion',F['motion'],['stage','rig']);put('intent','audio-intent',F['intent'])
        put('shots','shot-plan',F['shots'],['plan','stage','motion','intent'])
        wind=F['wind'];put('wind-source','wind-source',parents=['motion'],raw=wind['raw']);put('wind-contract','wind-contract',wind['contract'],['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wind['pin']),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(F['motion'],wind),['wind-source','wind-contract','wind-pin','motion']);put('sound','sound-plan',F['sound'],['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'])
        ed=E.selected(Q.entries(m,ids));assets=[];assign=[]
        if k==0:
            put('blob','local-sfx-source',raw=b'inert local source dummy; no audio');put('proof','data',raw=b'original fixture documentary rights statement')
            put('rights','data',dict(format='local-sfx-rights-1',asset_sha256=Q.exact_ref('blob',m)['sha256'],basis='USER_ORIGINAL_AUTHORIZED',grantor='fixture owner',title='fixture approval',issued_on='2026-01-01',scope=dict(commercial=True,synchronization=True,redistribution=True,territory='worldwide',expiry=None),attribution=None,proof=Q.exact_ref('proof',m)))
            assets=[dict(id='stone-step',blob=Q.exact_ref('blob',m),rights=Q.exact_ref('rights',m),material=ed['cues'][0]['material'],supplied_by='fixture owner',original_locator='inert fixture only',acquired_on='2026-01-02',duration_samples=9600,onset_sample=100,**{'class':'footstep'})]
            assign=[dict(cue=c['id'],asset='stone-step',asset_offset_samples=100) for c in ed['cues']]
        if with_request:put('request','data',dict(format=Q.REQUEST,editorial_sha256=Q.SG.digest(ed),assets=assets,assignments=assign))
        m.source('original synthetic data-only fixture',True,by=people['owner'])
        return m,ids,put,people,assets
    def reviews(self,m,ids,put,people,assets):
        for asset in assets:
            for k,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                e=A.source_review_row(m,'blob',asset,k);m.record('blob',g,'PASS',[e],rv,by=people[who])
        ed,assets0,rows=Q.work(m,ids,'request')
        D=[dict(id=t['id'],scope_sha256=t['scope_sha256'],decision=t['allowed'][0],evidence='Synthetic test decision on exact native scope; no real sound approval.') for t in Q.obligations(ed,assets0,rows)]
        payload=Q.review_payload(m,ids,'request',ed,assets0,rows,D);S=people['reviewer'];r=dict(format=Q.REVIEW,payload=payload,by=S.principal,key_id=S.id,event='synthetic-review-'+m.d['scope_id'],time='fixture');r['sig']=S.sign(Q.SG.canon(Q.facts(m,'request',payload,r)));parents=list(ids);put('review','data',r,parents);return parents
    def test_actual_native_review(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                m,ids,put,people,assets=self.project(Path(t).resolve(),k);sel=self.reviews(m,ids,put,people,assets)
                D=Q.derive(m,sel,'request','review');self.assertFalse(D['production_eligible']);self.assertEqual(len(D['bindings']),5 if k==0 else 0);self.assertEqual(D['unresolved'],[])
                put('successor',Q.KIND,D,[*sel,'review']);c=GS.Ctx(R,{},m.file('successor'),m=m,id='successor');self.assertEqual(Q.gate(c)[0]['verdict'],'PASS',Q.gate(c))
                direct,ed,_=L.live_catalog(m,'successor');P=L.plan_data(direct,ed);self.assertEqual(len(P['cues']),len(D['bindings']));self.assertFalse(P['production_eligible'])
                # Two separately signed exact assignment decisions, then
                # real metadata gate on reviewed successor, no audio output.
                reviews={}
                for kind,who in [('rights','owner'),('listening','reviewer')]:
                    Sg=people[who];r=dict(format=L.REVIEW,kind=kind,payload=L.review_payload(m,'successor',D,kind),by=Sg.principal,key_id=Sg.id,event=kind+'-'+m.d['scope_id'],time='fixture')
                    r['sig']=Sg.sign(L.SG.canon(L.review_facts(m,'successor',D,kind,r)));i=kind+'-assignment';put(i,'data',r,['successor']);reviews[kind]=i
                M=L.derive(m,'successor',reviews);put('mix-intent',L.KIND,M,['successor',*reviews.values()]);lc=GS.Ctx(R,{},m.file('mix-intent'),m=m,id='mix-intent')
                self.assertEqual([f['verdict'] for f in L.gate(lc)],['PASS','PASS'],L.gate(lc));self.assertFalse(M['production_eligible'])
                # Actual runner upstream production still blocked by missing
                # real production authorities; do not mistake fixture gate.
                bad=copy.deepcopy(D);bad['dispositions'].pop();put('successor',Q.KIND,bad,[*sel,'review']);self.assertEqual(Q.gate(c)[0]['verdict'],'FAIL')
    def test_unresolved_and_stale(self):
        with tempfile.TemporaryDirectory() as t:
            m,ids,put,people,assets=self.project(Path(t).resolve(),1);ed,a,rows=Q.work(m,ids,'request');bad=copy.deepcopy(ed);bad['object_events']=[dict(id='unknown landing',reason='no acoustic witness')];tasks=Q.obligations(bad,a,rows)
            self.assertFalse(next(x for x in tasks if x['id']=='object:unknown landing')['allowed'])
            decisions=[dict(id=x['id'],scope_sha256=x['scope_sha256'],decision=x['allowed'][0] if x['allowed'] else 'NO_SOUND',evidence='fixture unsupported acoustic event cannot be waived') for x in tasks]
            with self.assertRaisesRegex(ValueError,'cannot be waived'):Q.review_payload(m,ids,'request',bad,a,rows,decisions)
            sel=self.reviews(m,ids,put,people,assets)
            # Change then re-register an exact original source: old source and
            # signed scope cannot authorize reviewed successor.
            p=m.file('source');p.write_bytes(p.read_bytes()+b' ');m.register('source','data',p.name)
            with self.assertRaises(ValueError):Q.derive(m,sel,'request','review')
if __name__=='__main__':unittest.main()
