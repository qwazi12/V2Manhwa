"""Pure metadata two source stories, ordinary/optical film declarations and
disposable human signers. No actual film/media, decode or real enrollment.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import semantic_on_record as SEM,gateset as GS,policy as PL,keys,signer as SG
from film import semantic_manual_review as MR,mux_coordinator as MC,optical_master as OM
from manifest import Manifest
from f_semantic_on_record import case
# Existing fixture prepends regress/; keep actual studio.run instead of
# accidentally importing the legacy regression script of the same name.
sys.path.insert(0,str(R/'studio'))
from grey3d.motion3_clock import MotionClock

class Tests(unittest.TestCase):
    def setup(self,root,k,*,inert_container=False):
        rate=24 if k==0 else 48;p,s,q,M,_=case(k,rate);P=root/'project';P.mkdir();trust,people=keys.make(root/'test',{'source':'owner','producer':'owner','reviewer':'reviewer'});m=Manifest(P/'manifest.json','inert semantic fixtures',trust=trust)
        for i,kind,data in [('plan','plan-2',p),('shots','shot-plan',s),('render','renderrequest',q),('motion','motion',M)]:
            path=P/(i+'.json');path.write_text(__import__('json').dumps(data));m.register(i,kind,path.name)
        m.source('inert original source metadata',True,people['source'])
        m.record('render','render','PASS',[dict(rule='inert-owner-test',verdict='PASS',observed='metadata control only')],PL.POLICY['gates']['renderrequest']['render'],by=people['producer'])
        if k==0:out=dict(id='film',kind='film',path=MC.path_for('master',rate),fps=rate);run=['{py}',MC.COMMAND,'master']
        else:out=dict(id='film',kind='film',path=f'optical-masters/{rate}/master.mov',fps=rate);run=['{py}','film/optical_master.py',OM.MASTER]
        st=dict(id='master',run=run,makes=[out],inputs=['plan','shots','render','motion']);project=dict(name=m.project,fps=[rate],stages=[st])
        # Inert text, not a video or audio stream. No actual renderer/codec.
        f=P/('inert-film.mov' if inert_container else 'inert-film.txt')
        if inert_container:f.write_bytes(b'\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  '+b'inert transaction fixture only, not playable')
        else:f.write_text('synthetic final metadata only')
        m.register('film','film',f.name,parents=['plan','shots','render','motion'])
        import studio.lineage as LN
        with m._tx():m.d['artifacts']['film']['note']='inert fixture key '+LN.key_of(st,m.d['artifacts']['film'])
        a=m.d['artifacts']['film'];rv=PL.POLICY['gates']['film']['final-decoded'];route=GS.routed('film','final-decoded');C=MotionClock(M['hz'],M['samples_n']);N=len(C.full_export(rate));B=(int(C.duration*48000)+959)//960
        raw=[dict(rule=r,verdict='PASS',entity='film',unit=u,unit_id=str(rate),units=[[0,n-1]],missing_units=[],observed='inert exact decoder fixture',evidence=dict(kind='measured',checker='film/final_on_record.py')) for r,u,n in [('FIN-01','frames',N),('FIN-02','frames',N),('FIN-03','frames',N),('FIN-04','audio blocks',B)]]
        raw.append(dict(rule='FIN-06',verdict='PASS',entity='film',unit='source policy',units=['plan','shots','render','motion'],missing_units=[],observed='inert fixture source metadata',evidence=dict(kind='measured',checker='film/final_on_record.py')))
        E=GS.shaped(raw,dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1]);m.record('film','final-decoded','PASS',E,rv,tool='final-decoded@'+GS.ident(route[1]))
        return m,GS.Ctx(P,project,f,m=m,id='film'),people,E
    def answers(self,q):
        return [dict(id=x['id'],scope_sha256=x['scope_sha256'],frames=x['frames'],frame_ids_sha256=x['frame_ids_sha256'],rate=x['rate'],examined=True,verdict='PASS',observed='Disposable human metadata fixture; not an actual visual examination.',defects=[]) for x in q['units']]
    def test_two_actual_source_scopes_signed_consumption(self):
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t:
                m,c,people,E=self.setup(Path(t),k)
                import studio.lineage as LN
                with patch.object(LN,'proven',return_value=True):
                    for family in ('sequence','shot'):
                        q=MR.manual_request(c,family);rows=self.answers(q)
                        self.assertTrue(rows);self.assertEqual({x['principal'] for x in q['excluded_owners']},{'source','producer'})
                        # No same-process decoder witness => no generic waiver.
                        self.assertTrue(all(f['verdict']!='PASS' for f in SEM.gate(c,family,MR.RULE[family])))
                        before=m.path.read_bytes()
                        for fault in ('owner','producer','owner-key-alias','owner-normalized-alias','missing','foreign-rate','foreign-frame','foreign-hash','unexamined','unknown-unit','stale-request'):
                            r=copy.deepcopy(rows);q0=copy.deepcopy(q);person=people['reviewer']
                            if fault in ('owner','producer'):person=people['source' if fault=='owner' else 'producer']
                            if fault=='owner-key-alias':
                                lines=(m.trust/'allowed_signers').read_text().splitlines();(m.trust/'allowed_signers').write_text('\n'.join(lines+[lines[1].replace('producer','alias',1)])+'\n');roles=__import__('json').loads((m.trust/'roles.json').read_text());roles['alias']='reviewer';(m.trust/'roles.json').write_text(__import__('json').dumps(roles));person=SG.Signer(people['producer'].key,'alias')
                            if fault=='owner-normalized-alias':
                                # A different enrolled signing key cannot
                                # create a second principal via case alias.
                                lines=(m.trust/'allowed_signers').read_text().splitlines();(m.trust/'allowed_signers').write_text('\n'.join(lines+[lines[2].replace('reviewer','SOURCE',1)])+'\n');roles=__import__('json').loads((m.trust/'roles.json').read_text());roles['SOURCE']='reviewer';(m.trust/'roles.json').write_text(__import__('json').dumps(roles));person=SG.Signer(people['reviewer'].key,'SOURCE')
                            if fault=='missing':r.pop()
                            if fault=='foreign-rate':r[0]['rate']='60'
                            if fault=='foreign-frame':r[0]['frames'][1]+=1
                            if fault=='foreign-hash':r[0]['frame_ids_sha256']='f'*64
                            if fault=='unexamined':r[0]['examined']=False
                            if fault=='unknown-unit':r[0]['id']='foreign'
                            if fault=='stale-request':q0['decoded_witness_sha256']='f'*64
                            with self.subTest(fault=fault),self.assertRaises(ValueError):MR.submit(c,family,q0,r,person)
                            self.assertEqual(m.path.read_bytes(),before)
                        receipt=MR.submit(c,family,q,rows,people['reviewer']);self.assertFalse(receipt['machine_gate_approved']);self.assertFalse(receipt['release'])
                        with patch.object(GS,'witness_rows',return_value=E):
                            F=SEM.gate(c,family,MR.RULE[family]);got=[x for x in F if x['verdict']=='PASS'];self.assertEqual(len(got),len(rows),F[:2]);self.assertTrue(all(x['evidence']['kind']=='reviewed' and x['human_review']['review_event']==receipt['review_event'] for x in got))
                            if family=='shot':self.assertTrue(any(x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='declared' for x in F)) # no manufactured per-part geometry
                        # A stale persisted witness cannot promote any review.
                        bad=copy.deepcopy(E);bad[0]['units'][0][1]-=1
                        with patch.object(GS,'witness_rows',return_value=bad):self.assertFalse(any(x['verdict']=='PASS' for x in SEM.gate(c,family,MR.RULE[family])))
    def test_signed_defect_and_uncertainty_remain_nonpass(self):
        import studio.lineage as LN
        with tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
            m,c,people,E=self.setup(Path(t),0)
            F,live=SEM.scope_rows(c,'sequence','SEM-SEQ',recorded=True);q=MR.request(c,'sequence',F,live);rows=self.answers(q)
            rows[0]['verdict']='FAIL';rows[0]['defects']=[dict(frame=rows[0]['frames'][0],observed='inert planted visible semantic defect')]
            rows[1]['verdict']='NEEDS REVIEW'
            MR.submit(c,'sequence',q,rows,people['reviewer'])
            with self.assertRaises(ValueError):MR.submit(c,'sequence',q,self.answers(q),people['reviewer'])
            # Even generic manually appended PASS cannot erase an actual
            # signed defect on exactly unchanged current film.
            m.record('film',MR.GATES['sequence'],'PASS',MR.validate_observations(q,self.answers(q)),MR.RULES,by=people['reviewer'])
            with patch.object(GS,'witness_rows',return_value=E):
                F=SEM.sequence(c);self.assertTrue(any(x['verdict']=='FAIL' for x in F));self.assertTrue(any(x['verdict']=='NEEDS REVIEW' for x in F))
if __name__=='__main__':unittest.main(verbosity=2)
