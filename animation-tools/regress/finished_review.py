"""Finished-film continuity and audiovisual review gates.
Two unrelated stories, native metadata only. Signers are disposable test
people and every answer says so; no film, picture or sound is made or opened.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import json,gateset as GS,policy as PL
from manifest import Manifest
from film import finished_review as FR,semantic_manual_review as MR
from finish import department_duties as DD
from grey3d.motion3_clock import MotionClock
import f_semantic_manual_review as F0
from f_semantic_on_record import case
from plan import schema as X
sys.path.insert(0,str(R/'studio'))
LENS=json.loads((R/'plan/camera.json').read_text())['lens']
FAM=('continuity','audiovisual-review')
def heard(p,M):
    C=MotionClock(M['hz'],M['samples_n']);e=p['actions'][0]['id']
    return dict(format='sound-plan-2',sample_rate=48000,rates=[24,48,60],seconds_exact=[C.duration.numerator,C.duration.denominator],slots=[],unheard=[dict(event=e,reason='too slow to sound')],cues=[dict(id='c1',kind='step',i=40,event=e,source=dict(seconds_min=.2))]),dict(format='audio-intent-1',narration='wordless',effects=True,reason='test')
def split(k,rate):
    """The same story cut into three shots: every clock and roster stays valid."""
    p,s,q,M,_=case(k,rate);p=copy.deepcopy(p);N=M['samples_n']-1;n=p['timing']['frames'];a,b=n//3//2*2,2*n//3//2*2;cut=[0,a,b,n];base=p['shots'][0]
    acts=[x for z in p['shots'] for x in z.get('actions') or []];beats=[x for z in p['shots'] for x in z.get('beats') or []]
    p['shots']=[dict(copy.deepcopy(base),id='s%d'%i,f=[cut[i],cut[i+1]],start_i=cut[i],**(dict(size='medium',angle='eye',move='dolly in',purpose='reaction',lens=LENS['medium']) if i==1 else {}),actions=acts if i==0 else [],beats=beats) for i in range(3)]
    p['plan_sha256']=X.sha({k:v for k,v in p.items() if k!='plan_sha256'});per=N//n;st=240//rate
    s=dict(format='shots-1',shots=[dict(id='s%d'%i,i=[cut[i]*per,cut[i+1]*per]) for i in range(3)])
    F=[dict(n=i//st,i=i,shot=z['id']) for z in s['shots'] for i in range(*z['i'],st)]
    return p,s,dict(format='render-1',rates={str(rate):dict(fps=[rate,1],frames_n=len(F),frames=F)}),M
class Tests(unittest.TestCase):
    def film(self,t,k,sound=True):
        real=Manifest.register
        def reg(m,i,kind,path,*a,**kw):
            if kind=='film' and sound:kw['parents']=[*kw['parents'],'sound','intent']
            r=real(m,i,kind,path,*a,**kw)
            if kind=='motion' and sound:
                P=m.root;p=json.loads((P/'plan.json').read_text());M=json.loads((P/'motion.json').read_text())
                for n,kd,d in zip(('sound','intent'),('sound-plan','audio-intent'),heard(p,M)):
                    (P/(n+'.json')).write_text(json.dumps(d));real(m,n,kd,n+'.json')
            return r
        with patch.object(Manifest,'register',reg):return F0.Tests().setup(Path(t),k)
    def answers(self,q):return F0.Tests().answers(q)
    def proven(self):
        import studio.lineage as LN
        return patch.object(LN,'proven',return_value=True)
    def test_every_frame_and_cut_is_owed_all_rates(self):
        for k in (0,1):
            for rate in (24,48,60):
                with self.subTest(k=k,rate=rate):
                    q=split(k,rate);owed,_=FR.continuity_units(*q,rate);snd=heard(q[0],q[3]);av,_=FR.audiovisual_units(*q,rate,*snd,'a'*64)
                    n=q[2]['rates'][str(rate)]['frames_n']
                    for rows in ([x for x in owed if x['kind']=='finished-state'],[x for x in av if x['kind']=='av-listening'],[x for x in av if x['kind']=='av-picture-with-sound']):
                        self.assertEqual(sorted({f for x in rows for f in range(*x['frames'])}),list(range(n)))
                        if 'samples' in rows[0]:self.assertEqual([x['samples'][0] for x in rows[1:]],[x['samples'][1] for x in rows[:-1]]);self.assertTrue(all(x['samples'][1]-x['samples'][0]<=96000 for x in rows))
                    cuts=[x for x in owed if x['kind']=='finished-cut'];self.assertEqual([x['frames'][0]+1 for x in cuts],[z['i'][0]*rate//240 for z in q[1]['shots'][1:]]);self.assertEqual(len([x for x in av if x['kind']=='av-cut']),2)
                    self.assertTrue(all(x['rate']==rate for x in owed+av));self.assertTrue({'av-cue','av-unheard'}<={x['kind'] for x in av})
    def test_return_after_absence_is_owed(self):
        for k in (0,1):
            p,s,q,M=split(k,24);self.assertFalse([x for x in FR.continuity_units(p,s,q,M,24)[0] if x['kind']=='finished-return'])
            who=sorted(p['presence'])[0]
            with patch.object(FR,'in_scene',side_effect=[{who},set(),{who}]):got=[x for x in FR.continuity_units(p,s,q,M,24)[0] if x['kind']=='finished-return']
            self.assertEqual([x['entity'] for x in got],[who]);self.assertEqual(got[0]['frame_ids'],[s['shots'][0]['i'][1]//10-1,s['shots'][2]['i'][0]//10])
            z=copy.deepcopy(p);z['shots'][1]['off_camera']=[who];self.assertNotIn(who,FR.in_scene(z,z['shots'][1]));self.assertIn(who,FR.in_scene(z,z['shots'][0]))
    def test_conditional_duty_only_when_owed(self):
        p,s,q,M=split(1,24)
        def rows(state,shots=None):return [dict(duty='lighting-change',owed=state,because=['test'],plan_records=['world'],shots=shots)]
        def kinds(r):
            with patch.object(DD,'derive',return_value=r):owed,held=FR.continuity_units(p,s,q,M,24)
            return [x['shot'] for x in owed if x['kind']=='duty-lighting-change'],held
        self.assertEqual(kinds(rows(DD.OWED)),(['s0','s1','s2'],[]));self.assertEqual(kinds(rows(DD.OWED,['s1'])),(['s1'],[]));self.assertEqual(kinds(rows(DD.NOT_OWED)),([],[]))
        with self.assertRaises(ValueError):kinds(rows(DD.OWED,['s1','elsewhere']))
    def test_unknown_duty_holds(self):
        with tempfile.TemporaryDirectory() as t,self.proven(),patch.object(DD,'derive',return_value=[dict(duty='occlusion',owed=DD.HELD,because=['cannot be read'],plan_records=[],shots=None)]):
            m,c,people,E=self.film(t,0);q=MR.manual_request(c,'continuity');self.assertEqual([x['id'] for x in q['unwaivable']],['duty/occlusion']);MR.submit(c,'continuity',q,self.answers(q),people['reviewer'])
            with patch.object(GS,'witness_rows',return_value=E):
                F=FR.continuity(c);self.assertEqual([x['entity'] for x in F if x['verdict']!='PASS'],['duty/occlusion'])
    def test_wrong_sound_refused(self):
        q=split(0,24);snd,intent=heard(q[0],q[3])
        for bad in (dict(snd,seconds_exact=[99,1]),dict(snd,cues=None),dict(snd,slots=[dict(id='v',kind='narration',i=[10,20])]),dict(snd,cues=[dict(snd['cues'][0],i=10**6)])):
            with self.assertRaises(ValueError):FR.audiovisual_units(*q,24,bad,intent,'a'*64)
        spoken=FR.audiovisual_units(*q,24,dict(snd,slots=[dict(id='v',kind='narration',i=[10,20])]),dict(intent,narration='spoken'),'a'*64)[0];self.assertEqual(len([x for x in spoken if x['kind']=='av-speech']),1)
    def test_no_review_holds(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,self.proven():
                m,c,people,E=self.film(t,k)
                for fam in FAM:
                    for live in (None,E):
                        with patch.object(GS,'witness_rows',return_value=live):F=FR.gate(c,fam)
                        self.assertTrue(F and all(x['verdict']=='NEEDS REVIEW' and not x['units'] for x in F),F[:1]);self.assertEqual({x['evidence']['kind'] for x in F if not x['entity'].startswith('duty/')},{'proxy' if live else 'declared'})
    def test_sound_source_missing_holds(self):
        with tempfile.TemporaryDirectory() as t,self.proven():
            m,c,people,E=self.film(t,0,sound=False)
            with patch.object(GS,'witness_rows',return_value=E):F=FR.audiovisual(c)
            self.assertEqual([(x['entity'],x['verdict'],x['evidence']['kind']) for x in F],[('audiovisual/source','NEEDS REVIEW','declared')])
            with self.assertRaises(ValueError):MR.manual_request(c,'audiovisual-review')
    def test_signed_review_of_every_unit_passes(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,self.proven():
                m,c,people,E=self.film(t,k)
                for fam in FAM:
                    q=MR.manual_request(c,fam);r=MR.submit(c,fam,q,self.answers(q),people['reviewer']);self.assertFalse(r['machine_gate_approved'] or r['release'])
                    self.assertTrue(all(x['verdict']!='PASS' for x in FR.gate(c,fam)))      # a signature without this run's own decode is nothing
                    a=m.d['artifacts']['film'];route=GS.routed('film',fam)
                    with patch.object(GS,'witness_rows',return_value=E):F=FR.gate(c,fam)
                    self.assertEqual({x['entity'] for x in F if x['verdict']=='PASS'},{x['id'] for x in q['units']})
                    GS.shaped(F,dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],PL.POLICY['gates']['film'][fam],allowed_checkers=route[1])
                    other=FAM[1-FAM.index(fam)]
                    if fam==FAM[0]:
                        with patch.object(GS,'witness_rows',return_value=E):self.assertFalse([x for x in FR.gate(c,other) if x['verdict']=='PASS'])   # one review never answers the other
    def test_refusals(self):
        with tempfile.TemporaryDirectory() as t,self.proven():
            m,c,people,E=self.film(t,1)
            for fam in FAM:
                q=MR.manual_request(c,fam);good=self.answers(q);before=m.path.read_bytes()
                def bad(**kw):r=copy.deepcopy(good);r[0].update(kw);return r
                for name,rows,who,req in (('owner',good,'source',q),('producer',good,'producer',q),('missing',good[1:],'reviewer',q),('rate',bad(rate='60'),'reviewer',q),('scope',bad(scope_sha256='f'*64),'reviewer',q),('unexamined',bad(examined=False),'reviewer',q),('foreign',bad(id='x'),'reviewer',q),('stale film',good,'reviewer',dict(q,film=dict(q['film'],version=9))),('other gate',good,'reviewer',dict(q,family='shot'))):
                    with self.subTest(fam=fam,fault=name),self.assertRaises(ValueError):MR.submit(c,fam,req,rows,people[who])
                self.assertEqual(m.path.read_bytes(),before)
                # A bare signed PASS with no unit answers is refused outright.
                m.record('film',MR.ALL_GATES[fam],'PASS',[dict(rule='SEM-HUMAN',verdict='PASS',observed='looks good')],MR.RULES,by=people['reviewer'])
                with patch.object(GS,'witness_rows',return_value=E):F=FR.gate(c,fam)
                self.assertTrue(any(x['verdict']=='FAIL' for x in F));self.assertFalse([x for x in F if x['verdict']=='PASS'])
    def test_signed_defect_stays(self):
        for fam in FAM:
            with tempfile.TemporaryDirectory() as t,self.proven():
                m,c,people,E=self.film(t,0);q=MR.manual_request(c,fam);rows=self.answers(q);rows[0].update(verdict='FAIL',defects=[dict(frame=rows[0]['frames'][0],observed='planted defect')])
                MR.submit(c,fam,q,rows,people['reviewer'])
                with self.assertRaises(ValueError):MR.submit(c,fam,q,self.answers(q),people['reviewer'])
                with patch.object(GS,'witness_rows',return_value=E):self.assertIn('FAIL',[x['verdict'] for x in FR.gate(c,fam)])
    def test_wired_into_delivery(self):
        import manifest as MF,owner_playback as OP
        g=PL.POLICY['gates']['film']
        for fam in FAM:
            self.assertEqual(g[fam],FR.RULES[fam]);self.assertNotIn(fam,PL.POLICY['human']);self.assertIn(fam,MF.DELIVERY_GATES);self.assertIn('film/finished_review.py',GS.routed('film',fam)[1])
            thin=dict(PL.POLICY,gates=dict(PL.POLICY['gates'],film={k:v for k,v in g.items() if k!=fam}));self.assertFalse(MF.delivery_kind('film',thin))
        self.assertTrue(MF.delivery_kind('film',PL.POLICY));self.assertEqual(set(MR.GATES),{'sequence','shot'})
if __name__=='__main__':unittest.main(verbosity=2)
