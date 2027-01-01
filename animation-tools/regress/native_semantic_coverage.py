"""Inert film metadata controls; no real media or visual review."""
import sys,tempfile,copy,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import f_semantic_manual_review as FM
import gateset as GS,policy as PL,registry as REG,obligations as O
from film import semantic_manual_review as MR
from studio import native_semantic_coverage as NS
import semantic_on_record as SEM
import studio.lineage as LN

class Tests(unittest.TestCase):
    def test_current_two_rates_and_foreign_scope(self):
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
                m,c,people,decoder=FM.Tests().setup(Path(t),k);rate=24 if k==0 else 48
                # A real independently unresolved playback question in the
                # inert decoder witness, not a passed owner review.
                a=m.d['artifacts']['film'];finrv=PL.POLICY['gates']['film']['final-decoded'];finroute=GS.routed('film','final-decoded')
                F5=dict(rule='FIN-05',verdict='NEEDS REVIEW',entity='film',unit='frames',unit_id=str(rate),units=decoder[0]['units'],missing_units=[],observed='independent playback still owed',evidence=dict(kind='proxy',checker='film/final_on_record.py'))
                decoder+=GS.shaped([F5],dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),finroute[1][0],finrv,allowed_checkers=finroute[1])
                m.record('film','final-decoded','NEEDS REVIEW',decoder,finrv,tool='final-decoded@'+GS.ident(finroute[1]))
                decoder=m.verdict('film','final-decoded',finrv)['evidence']
                q=MR.manual_request(c,'sequence');MR.submit(c,'sequence',q,FM.Tests().answers(q),people['reviewer'])
                a=m.d['artifacts']['film'];rv=SEM.RULES;route=GS.routed('film','sequence')
                original=GS.witness_rows
                def witness(*args):return decoder if args[-2]=='final-decoded' else raw if args[-2]=='sequence' else None
                with patch.object(GS,'witness_rows',side_effect=lambda *args: decoder if args[-2]=='final-decoded' else None):
                    F=SEM.sequence(c)
                raw=GS.shaped(F,dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1]);found=[dict(f,gate='sequence',not_run='') for f in raw]
                # Registry exact current route code; no simulated observation beyond the explicit inert witness fixture.
                with patch.object(GS,'witness_rows',side_effect=witness):
                    expected,live,met=NS.live_family(m,c.project,c.root,'film',rate,'sequence',PL.POLICY,found)
                    self.assertEqual(len(met),len(q['units']))
                    with self.assertRaises(ValueError):NS.live_family(m,c.project,c.root,'film',60,'sequence',PL.POLICY,found)
                    wrong=copy.deepcopy(found);wrong[0]['human_review']['review_event']='foreign'
                    with self.assertRaises(ValueError):NS.live_family(m,c.project,c.root,'film',rate,'sequence',PL.POLICY,wrong)
                    sel=dict(applicable=True,projection_rate=rate,rates={str(rate):dict(film=dict(id='film',current=True,witnessed=False)),'60':dict(film=None)})
                    p=dict(name=m.project,entities=[],obligations=[],problems=[],waivers=[],files={},seen={});reg=REG.Registry()
                    p,answers,used=NS.current(m,c.project,c.root,dict(native_role_selection=sel),p,reg,PL.POLICY,found)
                    self.assertEqual(len(used),len(raw))
                    out=O.reconcile(p,found,reg,m.trust,m.ledger(),native_semantic=(answers,used))
                    self.assertTrue(any(x['native_semantic_scope']['rate']==60 and x['state']==O.MISSING for x in out['obligations']))
                    # Real registry receipt absence remains an independent hold.
                    actual_gap=bool(reg.gaps.get('SEM-SEQ'))
                    self.assertEqual(out['counts'][O.MET],0 if actual_gap else len(met))
                    if actual_gap:
                        self.assertTrue(any(x['gaps'] and x['rule']=='SEM-SEQ' and x['state']==O.REVIEW for x in out['obligations']))
                    # Isolate the exact scope projection from unrelated test-receipt
                    # prerequisite using a disposable test-only registry gap map.
                    reg.gaps['SEM-SEQ']=[]
                    p,answers,used=NS.current(m,c.project,c.root,dict(native_role_selection=sel),dict(name=m.project,entities=[],obligations=[],problems=[],waivers=[],files={},seen={}),reg,PL.POLICY,found)
                    out=O.reconcile(p,found,reg,m.trust,m.ledger(),native_semantic=(answers,used))
                    self.assertEqual(out['counts'][O.MET],len(met),out['obligations'][:2])
                    self.assertNotEqual(out['verdict'],'PASS')
                    # Partial decoder evidence cannot authorize even a
                    # currently signed exact semantic review.
                    bad=copy.deepcopy(decoder);bad[0]['units'][0][1]-=1
                    with patch.object(GS,'witness_rows',side_effect=lambda *args:bad if args[-2]=='final-decoded' else raw):
                        p,missing,used=NS.current(m,c.project,c.root,dict(native_role_selection=sel),dict(name=m.project,entities=[],obligations=[],problems=[],waivers=[],files={},seen={}),reg,PL.POLICY,found)
                        self.assertFalse(missing);self.assertFalse(used)
                if k==0:
                    q=MR.manual_request(c,'shot');MR.submit(c,'shot',q,FM.Tests().answers(q),people['reviewer'])
                    with patch.object(GS,'witness_rows',side_effect=witness):
                        fs=SEM.shot(c)
                    sr=GS.routed('film','shot');sh=GS.shaped(fs,dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),sr[1][0],rv,allowed_checkers=sr[1])
                    from manifest import finding_id
                    for f in sh:
                        if f['verdict'] in ('FAIL','NEEDS REVIEW'):f['finding']=finding_id(f)
                    found_sh=[dict(f,gate='shot',not_run='') for f in sh]
                    with patch.object(GS,'witness_rows',side_effect=lambda *args:decoder if args[-2]=='final-decoded' else sh if args[-2]=='shot' else None):
                        exp,actual,reviewed=NS.live_family(m,c.project,c.root,'film',rate,'shot',PL.POLICY,found_sh)
                        self.assertEqual(len(reviewed),len(q['units']));self.assertTrue(any(f['verdict']=='NEEDS REVIEW' and f['evidence']['kind']=='declared' for f in actual))
if __name__=='__main__':unittest.main(verbosity=2)
