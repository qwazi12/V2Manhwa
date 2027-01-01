"""No media. Real disposable keys verify exact metadata signature claims only."""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import c2_metadata as M,c2_package as P
from character import common as CM,sheet as SH
from f_c2_package import Tests as PackageFixture
from regress import keys
class Tests(unittest.TestCase):
    def run_case(self,mutate=None):
        R,refs=PackageFixture().args()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();trust,people=keys.make(root/'people',{'owner':'owner','reviewer':'reviewer'});p=P.recipe(R,root,refs)
            vd=dict(verdict='PASS',by='owner',time='2026-12-31T00:00:00Z');D=M.owner_design(p['design_set'],vd)
            S=P.bind_sheet(p,root,dict(path='design-set.json',sha256='1'*64),dict(path='model-sheet.json',sha256='2'*64));a=CM.signed(SH.approval_facts(S),people['owner'],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            v=dict(verdict='PASS',by=people['owner'].principal,key_id=people['owner'].id,event='manifest_event',evidence=[dict(sheet_approval=a)])
            if mutate:mutate(S,D,v,people)
            return M.detached(S,D,v,trust)
    def test_detached_exact(self):self.assertTrue(self.run_case()['sig'])
    def test_forged_detached(self):
        for mutate in (lambda s,d,v,p:v['evidence'][0]['sheet_approval'].update(sig='00'),lambda s,d,v,p:s.update(height=1),lambda s,d,v,p:v.update(event=v['evidence'][0]['sheet_approval']['event']),lambda s,d,v,p:v['evidence'].append(v['evidence'][0]),lambda s,d,v,p:v['evidence'][0].update(sheet_approval=CM.signed(SH.approval_facts(s),p['reviewer'],'2026-12-31T00:00:00Z','wrong_role'))):
            with self.assertRaises(ValueError):self.run_case(mutate)
    def test_actual_manifest_owner_verdict_no_new_source_root(self):
        from manifest import Manifest
        from motion import worker as W
        from studio.art_terminal_verifier import signed
        R,refs=PackageFixture().args()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();project=root/'project';project.mkdir();trust,people=keys.make(root/'people',{'owner':'owner','reviewer':'reviewer'});m=Manifest(project/'manifest.json',project='fixture',trust=trust)
            (project/'source.json').write_text('{}');m.register('source','data','source.json');scope=m.source_scope()
            p=P.recipe(R,project,refs);D=M.owner_design(p['design_set'],dict(verdict='PASS',by='owner',time='2026-12-31T00:00:00Z'));S=P.bind_sheet(p,project,dict(path='design-set.json',sha256='1'*64),dict(path='model-sheet.json',sha256='2'*64))
            (project/'unsigned.json').write_bytes(W.canon(S));m.register('unsigned',M.SHEET,'unsigned.json',parents=['source']);a=CM.signed(SH.approval_facts(S),people['owner'],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            m.record('unsigned',M.OWNER_S,'PASS',[dict(rule='owner-proof',verdict='PASS',observed='fixture owner exact sheet scope',sheet_approval=a)],rule_version=M.OWNER_S_RULE,by=people['owner'])
            v=signed(m,m.d['artifacts']['unsigned'],M.OWNER_S,M.OWNER_S_RULE,'owner');self.assertEqual(M.detached(S,D,v,trust,m.ledger()),a);self.assertEqual(m.source_scope(),scope)
            m.record('unsigned',M.OWNER_S,'PASS',[dict(rule='owner-proof',verdict='PASS',observed='fixture unrelated reviewer signature',sheet_approval=a)],rule_version=M.OWNER_S_RULE,by=people['reviewer'])
            with self.assertRaises(ValueError):signed(m,m.d['artifacts']['unsigned'],M.OWNER_S,M.OWNER_S_RULE,'owner')

    def test_exact_mode_declarations(self):
        for mode in M.MODES:self.assertEqual(M.declaration(mode,'one')['path'],M.NAMES[M.FINAL if mode==M.FINAL_MODE else mode])
        with self.assertRaises(ValueError):M.declaration('arbitrary','one')
if __name__=='__main__':unittest.main()
