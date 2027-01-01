"""Exact symbolic world source/authoring scope; no actual film or motion approval."""
import sys,unittest,tempfile,copy
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import continuity_authority as A,continuity_directives as CD,plan_world as PW
from plan import planner,story,continuity_obligations as CO
from studio import signer as SG
from manifest import Manifest
from gateset import Ctx
from finish import production_cels as PC
from world import continuity_record as CR
from unittest.mock import patch
import keys
class Tests(unittest.TestCase):
    def fixture(self,text):
        p=planner.make(story.text_source(text),delivery_rates=(24,48,60));l=CO.derive(p)
        ticks=int(Fraction(240)/Fraction(*p['timing']['hz'])*p['timing']['frames'])
        s=dict(hz=240,samples_n=ticks+1,source={'plan_sha256':p['plan_sha256']},people=[{'id':i} for i in l['actors']],things=[{'id':i} for i in l['props']])
        pins={k:{'sha256':CD.digest(PW.canon(v))} for k,v in (('plan',p),('stage',s),('ledger',l))}
        u=dict(format=CD.FORMAT,plan_sha256=pins['plan']['sha256'],stage_sha256=pins['stage']['sha256'],ledger_sha256=pins['ledger']['sha256'],actors={a:[dict(i=[0,ticks],condition='healthy',breathing=True,source='independently authored fixture condition and attention, not a measured human',fallback_attention={'kind':'point','point_m':[1,1,2]},idle_intent='standing with individual intention',still_reason='quiet authored interval')] for a in l['actors']},props={},air=None)
        return p,s,l,u,pins
    def test_exact_scope(self):
        for text in ('In a station, a clerk waits. A guard nods.','In a yard, a cook waits by a cup.'):
            p,s,l,u,pins=self.fixture(text);v=A.coverage(p,s,l,u,pins)
            self.assertEqual(v['scope'],[0,s['samples_n']-1]);self.assertFalse(v['force_material_visual_approved']);self.assertGreater(v['checked_source_native_actor_ticks'],0)
    def test_missing_or_wrong_actor(self):
        p,s,l,u,pins=self.fixture('In a station, a clerk waits. A guard nods.')
        a=next(iter(u['actors']))
        for f in ('condition','fallback_attention'):
            bad=copy.deepcopy(u)
            if f=='condition':bad['actors'][a][0]['condition']='dead'
            else:bad['actors'][a][0].pop(f)
            with self.assertRaises(ValueError):A.coverage(p,s,l,bad,pins)
        del u['actors'][a]
        with self.assertRaises(A.Hold):A.coverage(p,s,l,u,pins)
    def test_current_registered_review_guard(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();trust,people=keys.make(h/'keys',{'author':'owner','review':'reviewer'});h=h/'project';h.mkdir()
            m=Manifest(h/'manifest.json','fixture',trust=trust)
            def put(i,k,d,parents=(),guards=(),draft=False):
                f=h/(i+'.json');f.write_bytes(PW.canon(d));m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=draft);return f
            p,s,l,u,_=self.fixture('In a station, a clerk waits. A guard nods.')
            put('plan','plan-2',p);put('stage','stage',s,['plan'])
            req=dict(format=CR.SOURCE_RULES,plan=PC.pin(m.d['artifacts']['plan']),obligations=l,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False)
            put('req',CR.SOURCE_REQUIREMENTS,req,['plan']);put('ledger',CR.LEDGER,l,['plan'],['req'],True);put('raw','data',u)
            ids={k:PC.pin(m.d['artifacts'][k]) for k in ('plan','stage','ledger','raw')}
            body=dict(format=A.FORMAT,project_identity=m.source_scope()['identity'],roles=ids,scope=A.coverage(p,s,l,u,ids))
            def sig(who,author=None):
                k=people[who];v=dict(by=k.principal,key_id=k.id,event='verify-'+who,time='2027-01-01T04:00:00Z')
                v['sig']=k.sign(SG.canon(A.fact(body,m.project,v,author)));return v
            a=sig('author');r=sig('review',a);put('review','data',dict(subject=body,author=a,reviewer=r))
            m.source('fixture',True,by=people['author'],note='disposable source metadata')
            f=put('authoring',CR.AUTHOR,u,['plan','stage','ledger','raw'],['review'],True)
            project=dict(name='fixture',stages=[dict(id='req-stage',makes=[dict(id='req',kind=CR.SOURCE_REQUIREMENTS)])])
            # Substitute only upstream full plan/stage approval witness,
            # not exact symbolic replay, source grant, or author signatures.
            with patch.object(PC,'approved'):
                self.assertEqual(A.gate(Ctx(ROOT,project,f,m=m,id='authoring'))[0]['verdict'],'PASS')
                m=Manifest(m.path,m.project,trust=m.trust)
                f=put('no-guard',CR.AUTHOR,u,['plan','stage','ledger','raw'],[],True)
                self.assertEqual(A.gate(Ctx(ROOT,project,f,m=m,id='no-guard'))[0]['verdict'],'NEEDS REVIEW')
    def test_signed_distinct_reviewer(self):
        with tempfile.TemporaryDirectory() as t:
            trust,people=keys.make(Path(t),{'author':'owner','review':'reviewer','owner2':'owner'})
            body=dict(format=A.FORMAT,project_identity={'fixture':'local'},roles={'raw':dict(id='raw',version=1,fp='a'*64,sha256='b'*64)},scope={'authority':'SYMBOLIC_ONLY'})
            def sign(who,author=None):
                k=people[who];s=dict(by=k.principal,key_id=k.id,event='event-'+who,time='2027-01-01T04:00:00Z')
                s['sig']=k.sign(SG.canon(A.fact(body,'fixture',s,author)));return s
            a=sign('author');r=sign('review',a);doc=dict(subject=body,author=a,reviewer=r)
            self.assertTrue(A.signatures(doc,body,'fixture',trust,{}))
            for bad in (dict(doc,reviewer=sign('owner2',a)),dict(doc,reviewer=a),dict(doc,subject=dict(body,scope={})),dict(doc,reviewer=dict(r,event='foreign'))):
                with self.assertRaises(ValueError):A.signatures(bad,body,'fixture',trust,{})
if __name__=='__main__':unittest.main(verbosity=2)
