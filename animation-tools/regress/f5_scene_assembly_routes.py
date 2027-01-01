"""Actual trusted ordinary runner chapter scene assembly, signed local fixture.
No render, model, source fetch, or real trust changes.
"""
import copy,json,tempfile,unittest,sys,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from f5_chapter_intent import fixture,envelopes
from series import catalog as CAT,reader_bridge as RB
from studio import chapter_project_entry as E,signer as SG,run as RUN
from plan import chapter_scene_record as SR,chapter_scene_assembly as CS
from manifest import Manifest
import manifest as MF
import gateset as GS
import keys
T='2026-12-31T00:00:00Z'
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve()
        self.trust,self.people=keys.make(self.home/'keys',{'owner':'owner','reviewer':'reviewer'})
        self.project_home=self.home/'source';self.project_home.mkdir()
    def entry(self,name,who,verb,places,props,*,chapter_pipeline=False):
        h=self.project_home/name;h.mkdir();q,m,r,scope=fixture(h,name,who,verb,places,props,raw_source=True)
        doc=b'isolated signed synthetic chapter grant';cat=CAT.new(name);CAT.permit(cat,'grant','owner',T,RB.sha(doc));loc=CAT.from_manifest(cat,m,'fixture',T,'grant',b'isolated fixture scope')
        sig=CAT.permission_facts(cat,cat['permissions'][0]);own=self.people['owner'];sig.update(signer=own.principal,key_id=own.id,event=uuid.uuid4().hex,time=T);sig=dict(sig,sig=own.sign(SG.canon(sig)))
        def ref(n,v):
            p=h/n;raw=v if type(v) is bytes else RB.canon(v);p.write_bytes(raw);return dict(path=str(p),sha256=RB.sha(raw))
        src=dict(catalog=ref('catalog.json',cat),manifest=ref('manifest.json',m),registry=ref('registry.json',r),scope=ref('scope.json',scope),locator_map=ref('locators.json',loc),permission_records={'grant':dict(document=ref('permission.txt',doc),signature=ref('sig.json',sig))},at=T)
        package,_,_=E.chapter(src,RB.Files([h]),self.trust,T);q=package['request'];f,reg=envelopes(q,who,verb,places,props)
        spec=dict(format=E.FORMAT,name=name,mode='chapter',source=src,seconds='natural',factory=dict(fps=[24,48,60],**({'chapter_scene_pipeline':True} if chapter_pipeline else {})),reader_pair=dict(first=ref('first.json',f[0]),second=ref('second.json',f[1]),register=ref('register.json',reg)))
        raw=RB.canon(spec);report=E.entry(raw,RB.sha(raw),h,trust=self.trust,checked_at=T);return h,report
    def run_entry(self,h,r):
        # Test-only existing manifest trust injection; registry is not a caller
        # project field and never inside the output directory. No keys enrolled.
        out=h/'run'
        with patch.object(MF.SG,'TRUST',Path(self.trust)):
            rep,code=RUN.run(r['project']['path'],out,quiet=True)
        return out,rep
    def test_actual_factory_two_chapters(self):
        for args in [('cedar','Mira','walks',['hall','yard'],['cup','crate']),('elm','Niko','runs',['orchard','station','orchard'],['basket','lamp','bench'])]:
            h,r=self.entry(*args);self.assertIsNone(r['candidate_plan']);out,rep=self.run_entry(h,r)
            states={x['stage']:x for x in rep['stages']};self.assertTrue(rep['release']['blocked'])
            for k in ('chapter-source','source-normalization','reading-normalization',SR.SOURCE,SR.KIND):
                self.assertIn(states[k]['state'],('RAN','CURRENT'),states[k])
            m=Manifest(out/'manifest.json',project=args[0],trust=self.trust)
            self.assertTrue(m.d['artifacts'][SR.SOURCE]['draft']);self.assertTrue(m.d['artifacts'][SR.KIND]['draft']);self.assertNotIn('plan',m.d['artifacts'])
            F=SR.assembly_gate(GS.Ctx(ROOT,{},m.file(SR.KIND),m=m,id=SR.KIND));self.assertEqual([x['verdict'] for x in F],['PASS','NEEDS REVIEW'],F)
            expected=json.loads(Path(r['outputs']['chapter-scene-assembly.json']['path']).read_bytes());self.assertEqual(json.loads(m.file(SR.KIND).read_bytes()),expected)
    def test_bad_or_guard_only_scene_source(self):
        h,r=self.entry('ash','Tari','walks',['room','garden'],['box','pail']);out,rep=self.run_entry(h,r)
        m=Manifest(out/'manifest.json',project='ash',trust=self.trust);real=m.d['artifacts'][SR.KIND];p=m.file(SR.KIND);bad=json.loads(p.read_bytes());bad['edits'][0]['physical_transfer']={'invented':True};f=out/'bad.json';f.write_bytes(SR.canon(bad));par=[x['id'] for x in real['parents']]
        m.register('bad',SR.KIND,f.name,parents=par,draft=True);self.assertEqual(SR.assembly_gate(GS.Ctx(ROOT,{},f,m=m,id='bad'))[0]['verdict'],'FAIL')
        g=out/'guard.json';g.write_bytes(p.read_bytes());m.register('guard',SR.KIND,g.name,parents=[i for i in par if i!=SR.SOURCE],guard_parents=[SR.SOURCE],draft=True)
        self.assertEqual(SR.assembly_gate(GS.Ctx(ROOT,{},g,m=m,id='guard'))[0]['verdict'],'FAIL')
        # Revoked signed exact source scope must invalidate same immutable
        # registered record independently, even if byte pins remain unchanged.
        (Path(self.trust)/'revoked').write_text(Path(str(self.people['owner'].key)+'.pub').read_text())
        self.assertEqual(SR.assembly_gate(GS.Ctx(ROOT,{},p,m=m,id=SR.KIND))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
